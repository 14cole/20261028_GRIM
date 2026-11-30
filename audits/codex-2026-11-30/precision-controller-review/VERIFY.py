"""Verify the seven extracted GHOST precision implementation studies without running a solver."""
import argparse
from collections import Counter
from itertools import combinations
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import zipfile

import numpy as np


STUDIES = ('coated', 'controller', 'crosscheck', 'curved', 'gap', 'guard', 'repair')
POLS = ('TE', 'TM')
ANGLES = np.arange(0, 360, 2)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inspect_array(array, label):
    require(not array.dtype.hasobject, f'Object array requires pickle: {label}')
    if np.issubdtype(array.dtype, np.number):
        require(np.isfinite(array).all(), f'Nonfinite numerical data in {label}')


def inventory(root):
    counts = Counter()
    for study in STUDIES:
        files = sorted(p for p in (root / study).rglob('*') if p.suffix.lower() in {'.npz', '.grim', '.npy'})
        require(files, f'Missing extracted numerical evidence for {study}')
        for path in files:
            ext = path.suffix.lower()
            counts[ext] += 1
            if ext == '.npy':
                inspect_array(np.load(path, allow_pickle=False), path)
                counts['arrays'] += 1
                continue
            require(zipfile.is_zipfile(path), f'Unsupported container format in {path}')
            with zipfile.ZipFile(path) as z:
                members = z.namelist()
                bad = z.testzip()
                require(bad is None, f'ZIP CRC failure in {path}::{bad}')
                require(len(set(members)) == len(members), f'Duplicate member names in {path}')
                require(all(m.endswith('.npy') for m in members), f'Unexpected non-NPY member in {path}')
            with np.load(path, allow_pickle=False) as z:
                require(len(z.files) == len(members), f'Array/member count mismatch in {path}')
                for name in z.files:
                    try:
                        value = z[name]
                    except ValueError as exc:
                        raise ValueError(f'Cannot decode {path}::{name} with pickle disabled') from exc
                    inspect_array(value, f'{path}::{name}')
                    counts['arrays'] += 1
    return dict(counts)


def compare_json(actual, saved, label):
    if isinstance(saved, dict):
        require(isinstance(actual, dict) and actual.keys() == saved.keys(), f'JSON keys changed in {label}')
        for key in saved:
            compare_json(actual[key], saved[key], f'{label}.{key}')
    elif isinstance(saved, list):
        require(isinstance(actual, list) and len(actual) == len(saved), f'JSON length changed in {label}')
        for i, (value, ref) in enumerate(zip(actual, saved)):
            compare_json(value, ref, f'{label}[{i}]')
    elif isinstance(saved, float):
        require(math.isclose(actual, saved, rel_tol=1e-11, abs_tol=1e-15), f'Numerical summary changed in {label}')
    else:
        require(actual == saved, f'Summary changed in {label}')


def run_saved_checks(root):
    checks = [('gap/verify_witness.py', 'witness.json'),
              ('crosscheck/verify_replay.py', 'independent_replay.json'),
              ('crosscheck/rescore.py', 'rescore.json'),
              ('coated/score.py', 'summary.json'),
              ('repair/review.py', 'summary.json')]
    env = dict(os.environ, PYTHONOPTIMIZE='', PYTHONDONTWRITEBYTECODE='1', OPENBLAS_NUM_THREADS='1')
    for name, output in checks:
        script = root / name
        run = subprocess.run([sys.executable, str(script)], cwd=script.parent, env=env,
                             capture_output=True, text=True)
        require(run.returncode == 0, f'{name} failed. {run.stderr}')
        compare_json(json.loads(run.stdout), json.loads((script.parent / output).read_text()), name)
    script = root / 'curved/verify.py'
    subprocess.run([sys.executable, str(script)], cwd=script.parent, env=env, stdout=subprocess.DEVNULL, check=True)
    return [f'{name} matched {output}' for name, output in checks] + ['curved/verify.py passed']


def fields(path):
    with np.load(path, allow_pickle=False) as z:
        np.testing.assert_array_equal(z['angles'], ANGLES, err_msg=str(path))
        data = np.stack([z[p] for p in POLS])
    require(data.shape == (2, len(ANGLES)) and np.iscomplexobj(data), f'Expected 180 complex TE/TM samples: {path}')
    return data


def reference_closure(root):
    # All pairwise distances use a common per-channel primary-reference peak.
    # The pairwise diameter is a broader test than the three comparisons in
    # the original curved-paper envelope (cross-code and last steps per code).
    coated = json.loads((root / 'coated/summary.json').read_text())['references']
    curved = json.loads((root / 'curved/aggregated.json').read_text())
    results = {}
    for shape in ('circle', 'pear', 'smooth', 'core', 'minus', 'plus', 'outer7'):
        if shape in coated:
            parent = root / 'coated/references'
            record = coated[shape]
            files = sorted(parent.glob(f'{shape}-*.npz'))
            require(len(files) == 4 and sum('-nys-' in f.name for f in files) == 2 and
                    sum('-gal-' in f.name for f in files) == 2, f'Expected two refinements per code: {shape}')
            primary = fields(parent / (record['primary'] + '.npz'))
            expected = [record['uncertainty'][p] for p in POLS]
        else:
            parent = root / 'curved/references'
            if shape == 'smooth':
                stems = ['oracle-smooth-6-1-36-m1', 'oracle-smooth-6-0-32-m1',
                         'reference-smooth-n4-t0-g1-m1', 'reference-smooth-n2-t0-g1-m1']
            else:
                stems = [f'oracle-{shape}-7-2-42-m1', f'oracle-{shape}-7-1-38-m1',
                         f'reference-{shape}-n12-t0-g1-m1', f'reference-{shape}-n8-t0-g1-m1']
            files = [parent / (stem + '.npz') for stem in stems]
            primary = fields(files[0]); expected = [curved[shape+' references']['empirical_envelope'][p] for p in POLS]
        scale = np.max(abs(primary), axis=1)
        require(np.all(scale > 0), f'Zero reference peak: {shape}')
        samples = [fields(f) for f in files]

        def distance(i, j):
            return np.max(np.abs(samples[i] - samples[j]), axis=1) / scale

        diameter = np.max([distance(i, j) for i, j in combinations(range(4), 2)], axis=0)
        original_check = diameter if shape in coated else np.max([distance(0, 2), distance(0, 1), distance(2, 3)], axis=0)
        np.testing.assert_allclose(original_check, expected, rtol=1e-11, atol=1e-15, err_msg=shape)
        require(np.max(diameter) <= .2e-4, f'Four-way reference spread exceeds 0.2 of the strict target: {shape}')
        results[shape] = dict(zip(POLS, map(float, diameter)))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', type=Path, default=Path(__file__).resolve().parent)
    root = parser.parse_args().root.resolve()
    print(json.dumps(dict(integrity=inventory(root), archive_checks=run_saved_checks(root),
                          four_reference_diameters=reference_closure(root)), indent=2))


if __name__ == '__main__':
    main()
