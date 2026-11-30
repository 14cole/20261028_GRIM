"""Check the unpacked evidence and reconstruct four strict-policy decisions from raw fields."""
import argparse
from collections import Counter
import json
from pathlib import Path
import zipfile

import numpy as np


POLS = ('TE', 'TM')
ANGLES = np.arange(0, 360, 2)
STUDIES = ('analytic', 'certification', 'claude-crosscheck', 'encoding', 'four-layer', 'interfaces', 'p1-study', 'sheet')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integrity(root):
    counts = Counter()
    for name in STUDIES:
        files = sorted(p for p in (root/name).rglob('*') if p.suffix.lower() in {'.grim', '.npz', '.npy'})
        require(files, f'Missing extracted array evidence for {name}')
        for path in files:
            counts[path.suffix.lower()] += 1
            if path.suffix.lower() == '.npy':
                data = np.load(path, allow_pickle=False)
                require(not data.dtype.hasobject, f'Object array: {path}')
                if np.issubdtype(data.dtype, np.number):
                    require(np.isfinite(data).all(), f'Nonfinite standalone array: {path}')
                continue
            require(zipfile.is_zipfile(path), f'Expected NumPy ZIP container: {path}')
            with zipfile.ZipFile(path) as archive:
                bad = archive.testzip()
                require(bad is None, f'CRC failure in {path}: {bad}')
                members = archive.namelist()
                require(len(set(members)) == len(members), f'Duplicate ZIP members in {path}')
                require(all(m.endswith('.npy') for m in members), f'Non-array ZIP member in {path}')
            with np.load(path, allow_pickle=False) as arrays:
                require(len(arrays.files) == len(members), f'Member count disagrees in {path}')
                for key in arrays.files:
                    try:
                        value = arrays[key]
                    except ValueError as exc:
                        raise ValueError(f'Unsupported NumPy member {path}::{key}: {exc}') from exc
                    counts['array members'] += 1
                    if np.issubdtype(value.dtype, np.number):
                        require(np.isfinite(value).all(), f'Nonfinite numbers in {path}::{key}')
    return dict(sorted(counts.items()))


def read_fields(path, prefix=''):
    with np.load(path, allow_pickle=False) as z:
        if path.suffix == '.grim':
            np.testing.assert_array_equal(z['azimuths'], ANGLES)
            np.testing.assert_array_equal(z['polarizations'], ['VV', 'HH'])
            field = z['rcs_complex']
            require(field.shape == (180, 1, 1, 2), f'Unexpected native field shape in {path}')
            pair = [field[:, 0, 0, i] for i in range(2)]
        else:
            np.testing.assert_array_equal(z['angles'], ANGLES)
            pair = [z[prefix + pol] for pol in POLS]
        for values in pair:
            require(values.shape == (180,) and np.iscomplexobj(values), f'Complex angle shape in {path}')
        return np.stack(pair)


def maxabs(x):
    return np.max(np.abs(x), axis=1)


def relative(result, reference):
    peak = maxabs(reference)
    require(np.all(peak > 0), 'Zero reference channel peak')
    return maxabs(result-reference)/peak


def policy_ok(policy, t):
    for k, v in dict(fine_factor=1.5, complex_max_limit=t, complex_rms_limit=t/2,
                     rms_limit_db=20*t, max_abs_limit_db=100*t,
                     phase_rms_limit_deg=200*t, phase_max_limit_deg=1000*t).items():
        np.testing.assert_allclose(policy[k], v, rtol=1e-12, atol=0, err_msg=k)


def results(label, base, fine, published, reference, alternate, recorded, target, expected_pol, expected_error):
    np.testing.assert_array_equal(fine, published)
    delta = maxabs(fine-base)/np.maximum(maxabs(fine), maxabs(base))
    errors = relative(published, reference)
    drift = np.max([relative(x, reference) for x in alternate], axis=0)
    np.testing.assert_allclose(delta.max(), recorded, rtol=1e-10, atol=1e-15)
    require(delta.max() <= target, f'Field change exceeds requested limit on {label}')
    ix = POLS.index(expected_pol)
    require(errors[ix] - drift[ix] > target, f'Reference margin no longer resolves {label}')
    np.testing.assert_allclose(errors[ix], expected_error, rtol=5e-4, atol=0)
    return dict(case=label, target=target, channel_order=list(POLS), measured_pair=delta.tolist(),
                error_vs_reference=errors.tolist(), reference_drift=drift.tolist())


def main_cases(root):
    cases = []
    base = root/'p1-study'; job = base/'results/kite-n33-0.0001-main-six'; t = 1e-4
    row = json.loads((job/'record.json').read_text())
    policy_ok(row['policy'], t)
    require(row['public_status']=='accepted' and len(row['gates']) == 2 and all(g['passed'] for g in row['gates']), 'Kite did not pass both channels')
    main = read_fields(base/'references/w35_4.2_p3_deeper.grim')
    other = [read_fields(base/f'references/w35_4.2_p3_{name}.grim') for name in ('ref160', 'ref96')]
    cases.append(results('35 degree PEC kite N=33', read_fields(job/'phase0.npz'), read_fields(job/'phase1.npz'),
                         read_fields(job/'published.npz'), main, other, max(g['complex_max_normalized'] for g in row['gates']), t, 'TE', 1.1757232e-4))

    base = root/'interfaces'; job = base/'results/gap-3-1e-3-1.5-six-w18'; t = 1e-3
    row = json.loads((job/'record.json').read_text())
    policy_ok(row['policy'], t)
    require(row['accepted'] and row['meta']['mesh_convergence']['passed'], 'Gap did not certify')
    cart = job/'fields.npz'; main = read_fields(base/'references/gap-3-s80-P3.npz')
    other = [read_fields(base/f'references/gap-3-{k}.npz') for k in ('s80-P2','s48-P3')]
    published = read_fields(job/'output.grim'); np.testing.assert_array_equal(read_fields(cart), published)
    cases.append(results('240 micrometre PEC gap, 18 PPW', read_fields(cart,'0_base_'), read_fields(cart,'0_fine_'),
                         published, main, other, row['meta']['mesh_convergence']['complex_max_normalized'], t, 'TE', .00335625073))

    base = root/'analytic'
    for n, folder, label, t, expected_error in [(30,'bracket','1e-3',1e-3,.00104738392),(64,'supplement','1e-4',1e-4,.000116469486)]:
        name = f'dielectric{n}_{label}_w6_coupled'
        row = json.loads((base/folder/(name+'.json')).read_text())
        policy_ok(row['policy'], t)
        require(row['certified'] and row['gate']['passed'], f'{n}-facet cylinder did not certify')
        data = base/folder/(name+'.npz'); main = read_fields(base/f'references/n{n}_p6_d2_q44.npz','dielectric_')
        other = [read_fields(base/f'references/n{n}_p5_d1_q36.npz','dielectric_')]
        cases.append(results(f'{n}-facet dielectric cylinder, 6 PPW',read_fields(data,'level0_'),read_fields(data,'level1_'),
                             read_fields(data), main, other, row['gate']['complex_max_normalized'], t, 'TM', expected_error))
    return cases


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', nargs='?', default=Path(__file__).resolve().parent, type=Path,
                        help='Audit directory containing all eight unpacked studies')
    root = parser.parse_args().root
    print(json.dumps(dict(integrity=integrity(root), independently_recomputed=main_cases(root)), indent=2))
