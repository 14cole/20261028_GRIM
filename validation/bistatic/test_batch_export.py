"""Standalone archive compatibility, rollback, and optional end-to-end export timing.

PYTHONPATH=<tree>/tools/GHOST python verify_incidence_export.py [--baseline-grim <old>/tools/GHOST/ghost_backend/io/grim.py] [--bench]
"""
import argparse
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch
import zipfile

import numpy as np

from ghost_backend.io import grim
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_bistatic_rcs_2d_survey


def run_solver(n_inc, n_obs):
    location = Path(grim.__file__).resolve().parents[1]
    fixture = location / 'geometry/geometries/material_examples/type2_pec.geo'
    geom, folder = load_geometry_snapshot(str(fixture), {})
    with compact_samples():
        result = solve_bistatic_rcs_2d_survey(
            geometry_snapshot=geom, geometry_units='meters', material_base_dir=folder,
            frequencies_ghz=[1.0], incidence_angles_deg=np.linspace(-170., 170., n_inc).tolist(),
            observation_angles_deg=np.linspace(-180., 180., n_obs).tolist())
    result.setdefault('metadata', {})['fixture_caption'] = 'μ — 山 🌊'
    return result


def independent_files(entries, *, format_version=None):
    return [grim._save_grim_npz(payload, path, format_version=format_version)
            for payload, path in entries]


def export(folder, result, fmt=2, raw=True, reference=None):
    dest = str(folder / 'sweep.grim')
    kwargs = dict(format_version=fmt, preserve_raw_complex_amplitude=raw,
                  source_path='literal.geo', history='Frequency export')
    if reference == 'individual':
        with patch.object(grim, '_save_grim_npz_batch', independent_files):
            return grim.export_result_to_grim(result, dest, **kwargs)
    return (reference or grim).export_result_to_grim(result, dest, **kwargs)


def same_files(control, actual, channels, n_inc, n_obs):
    assert len(control) == len(actual) == n_inc
    for left, right in zip(control, actual):
        assert Path(left).name == Path(right).name
        with zipfile.ZipFile(left) as a, zipfile.ZipFile(right) as b:
            assert len(a.namelist()) == len(b.namelist()) == len(set(b.namelist()))
            assert set(a.namelist()) == set(b.namelist())
            for name in a.namelist():
                # Includes NPY header, dtype, order, shape and complete array payload.
                assert a.read(name) == b.read(name), (Path(left).name, name)
        with np.load(right, allow_pickle=False) as archives:
            meta = archives['solver_metadata_json']
            assert meta.dtype.kind == 'U' and meta.shape == ()
            parsed = json.loads(meta.item())
            assert parsed['metadata']['fixture_caption'] == 'μ — 山 🌊'
            rows = parsed['sample_diagnostics']
            assert len(rows) == channels * n_inc * n_obs
            assert len({row['theta_inc_deg'] for row in rows}) == n_inc
            assert 'linear_residual' in rows[0]


def rollback(folder, expected, result):
    old = {p.name: p.read_bytes() for p in folder.iterdir()}
    assert len(old) == len(expected)
    fault = Path(expected[1])
    native_replace = grim.os.replace
    hit = []
    def replace(src, target):
        if not hit and str(src).endswith('.stage.grim') and Path(target).resolve() == fault.resolve():
            hit.append(target)
            raise OSError('simulated final rename failure')
        return native_replace(src, target)
    try:
        with patch.object(grim.os, 'replace', replace):
            export(folder, result, fmt=2, raw=False)
    except OSError as exc:
        assert str(exc) == 'simulated final rename failure'
    else:
        raise AssertionError('expected failed batch')
    assert hit and {p.name: p.read_bytes() for p in folder.iterdir()} == old


def check(reference):
    n_inc, n_obs = 4, 16
    dual = run_solver(n_inc, n_obs)
    single = {k: v for k, v in dual.items()
              if k not in ('polarizations', 'polarization_mapping', 'co_solved_samples')}
    single.update(samples=dual['co_solved_samples']['HH'], polarization_export='HH', polarization='TM')
    with TemporaryDirectory() as d:
        root = Path(d)
        for channels, result in [(2, dual), (1, single)]:
            for fmt in [1, 2]:
                for raw in [True, False]:
                    left = export(root / 'reference', result, fmt, raw, reference)
                    native_save = grim.np.savez_compressed
                    writes = []
                    def counted(*args, **kw):
                        if 'solver_metadata_json' in kw:
                            writes.append(len(kw))
                        return native_save(*args, **kw)
                    with patch.object(grim.np, 'savez_compressed', counted):
                        right = export(root / 'candidate', result, fmt, raw)
                    assert writes == [1], writes
                    same_files(left, right, channels, n_inc, n_obs)
        rollback(root / 'candidate', right, single)
        holders = []
        def capture(entries, **kw):
            holders.extend(entries)
            return []
        with patch.object(grim, '_save_grim_npz_batch', capture):
            export(root / 'unshared', dual)
        for i, (payload, filename) in enumerate(holders):
            payload['solver_metadata_json'] = json.dumps({'index': i})
        files = grim._save_grim_npz_batch(holders)
        for i, path in enumerate(files):
            with np.load(path) as z:
                assert json.loads(z['solver_metadata_json'].item()) == {'index': i}
        one = run_solver(1, n_obs)
        same_files(export(root / 'reference', one, reference=reference),
                   export(root / 'candidate', one), 2, 1, n_obs)


def bench(reference):
    result = run_solver(32, 512)
    records = []
    for i, which in enumerate(['reference', 'candidate', 'candidate', 'reference']):
        with TemporaryDirectory() as d:
            start = perf_counter()
            paths = export(Path(d), result, reference=reference if which == 'reference' else None)
            elapsed = perf_counter()-start
            records.append(dict(run=i, writer=which, seconds=round(elapsed, 4),
                                files=len(paths), total_bytes=sum(Path(p).stat().st_size for p in paths)))
    return records


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--baseline-grim', type=Path)
    p.add_argument('--bench', action='store_true')
    a = p.parse_args()
    reference = 'individual'
    if a.baseline_grim:
        spec = importlib.util.spec_from_file_location('original_grim', a.baseline_grim)
        reference = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reference)
    check(reference)
    print('PASS v1/v2, both/single polarization, with/without amplitude, single and mixed metadata, and rollback.')
    if a.bench:
        print(json.dumps(bench(reference)), flush=True)
