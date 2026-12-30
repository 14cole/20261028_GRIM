"""Offline Round 6 checks. Does not load app modules or run solver code."""
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
R = {i: ROOT / f'R{i}' for i in range(1, 11)}
if not __debug__:
    raise RuntimeError('Run without -O to enable assertions.')


def load(path, key='amp'):
    with np.load(path, allow_pickle=False) as data:
        return data[key]


def db(x):
    assert np.isfinite(x).all() and np.all(abs(x) > 0)
    return 10 * np.log10(4 * np.pi * abs(x) ** 2)


def equal(a, b):
    np.testing.assert_allclose(np.ravel(a), np.ravel(b), atol=1.e-8, rtol=0)


def files():
    for file in ROOT.rglob('*.md'):
        for link in re.findall(r'\]\(([^)#]+)', file.read_text(encoding='utf-8')):
            if not link.startswith(('https://', 'http://')):
                assert (file.parent / link).exists(), (file, link)
    for file in ROOT.rglob('*.py'):
        compile(file.read_bytes(), str(file), 'exec')
    for file in ROOT.rglob('*.sh'):
        subprocess.run(['bash', '-n', file], check=True)
    archives = list(ROOT.rglob('*.npz'))
    for path in archives:
        with ZipFile(path) as z:
            assert z.testzip() is None, path
    print('Local links, scripts and CRCs verified for', len(archives), 'NPZ files.', flush=True)
    for i in (1, 2, 3, 4, 10):
        subprocess.run([sys.executable, '-B', R[i] / 'check.py'], check=True)


def match(d, r, fields):
    assert len(d) == 432
    equal(d.ref_dBsm, r[0])
    equal(d.range_dB, np.ptp(r, axis=0))
    equal(d.screened, np.ptp(r, axis=0) <= .5)
    equal(d.depth_dB, r[0].max(axis=0) - r[0])
    for name, field in fields.items():
        equal(d[name + '_dBsm'], db(field))
        equal(d[name + '_dB'], db(field) - r[0])


def roots():
    p = R[5]
    rows = pd.read_csv(p / 'levels.csv')
    for (key, f), d in rows.groupby(['shape', 'GHz']):
        ref = np.concatenate([db(load(p / f'ref_{key}_{n}_{f}{tag}.npz'))
                              for n, tag in [(4, ''), (3, ''), (3, '_flip')]])
        path = p / f'band_{key}_4_{f}_1_32_1_control.npz'
        equal(load(path, 'root_xyz'), load(p / f'ref_{key}_4_{f}.npz', 'root_xyz'))
        assert load(path, 'constraint') < 1e-10
        fields = {'coupled': load(path)[-1], 'order16': load(path)[1],
                  'blocked': load(path, 'root_zero'),
                  'coarse': load(p / f'band_{key}_3_{f}_1_32_1_control.npz')[-1]}
        for name in ('po', 'option'):
            fields[name] = load(p / f'{key}_4_{name}.npz')[:, :, int(f == 5)]
        match(d, ref, fields)
        equal(d.coupled_worst_dB, abs(db(fields['coupled']) - ref).max(0))
    s = rows[rows.screened]
    assert len(s) == 1091 and abs(s.coupled_dB).max() < .5
    assert (s.coupled_worst_dB <= .5).sum() == 1075
    assert [(abs(s[m + '_dB']) > 3).sum() for m in ('po', 'option', 'blocked')] == [399, 215, 340]
    sectors = pd.read_csv(R[6] / 'levels.csv')
    for (n, f), d in sectors.groupby(['n', 'GHz']):
        cap = 16 if n == 2 else 32
        full = p / f'band_quad_{n}_{f}_1_{cap}_1_control.npz'
        split = R[6] / f'sector_{n}_{f}_{cap}.npz'
        equal(d.full_dBsm, db(load(full)[-1]))
        equal(d.sector_dBsm, db(load(split)[-1]))
        equal(d.delta_dB, d.sector_dBsm - d.full_dBsm)
        for key in ('amp', 'root'):
            x, y = load(full, key), load(split, key)
            assert np.linalg.norm(x - y) < 1.e-10 * np.linalg.norm(x)
    print('R5 and R6 verified whole, mixed and cyclic fields and cyclic root flux.')


def full_size():
    p = R[7]
    rows = pd.read_csv(p / 'levels.csv')
    for j, (f, d) in enumerate(rows.groupby('GHz')):
        cap = 40 if f == 10 else 24
        def field(n, extra='', k=-1):
            return load(p / f'full_{n}_{f}_{cap}{extra}.npz')[k]
        r = db(np.stack([field(4), field(3), field(2), field(4, k=-2)]))
        fields = {name: load(p / f'{name}_3.npz')[:, :, j] for name in ('po', 'option')}
        fields.update(grid2=field(2), grid3=field(3), gridtail=field(4, k=-2),
                      grid3_flip=field(3, '_flip'), grid5=field(5), double=field(4, '_double'))
        match(d, r, fields)
        levels = [*r, db(fields['grid3_flip']), db(fields['grid5'])]
        equal(d.range6_dB, np.ptp(levels, axis=0))
        levels.append(db(fields['double']))
        if f == 10:
            levels.append(db(field(3, '_double')))
            equal(d.double3_dBsm, levels[-1])
        equal(d.range_all_dB, np.ptp(levels, axis=0))
        equal(d.screen_all, np.ptp(levels, axis=0) <= .5)
        print('R7', f, 'GHz, all controls within 0.5 dB', d.screen_all.sum(), 'of', len(d))


def family(finer):
    p = R[8]
    dest = p / 'refined' if finer else p
    records = pd.read_csv(dest / 'levels.csv')
    pairs = pd.read_csv(dest / 'pairs.csv.gz')
    cases = {}
    for j in range(4 if finer else -3, 8):
        main = p / f'variant_{j}.npz'
        extra = p / f'fine_{j}.npz'
        data = ([load(extra, 'amp4'), load(main, 'amp3'), load(extra, 'amp3')] if finer else
                [load(main, key) for key in ('amp3', 'amp2', 'amp2_flip')])
        x = np.concatenate(data + [load(main, k)[None] for k in ('po', 'option')])
        d = records[records['shape'] == f'tip {j:+d} mm']
        match(d, db(x[:6]), dict(po=x[6], option=x[7]))
        cases[j] = 4 * np.pi * abs(x) ** 2
    assert len(pairs) == (10368 if finer else 95040)
    for width, subset in pairs.groupby('width_deg'):
        count = int(width // 5)
        def smooth(power):
            windows = np.stack([np.roll(power, -i, axis=1) for i in range(count + 1)])
            integral = ((windows[1:] + windows[:-1]) / 2).mean(0) if count else power
            return 10 * np.log10(integral)
        levels = {j: smooth(x) for j, x in cases.items()}
        changes = np.stack([levels[b] - levels[a] for a, b in combinations(levels, 2)])
        for key, k in [('change_dB', 0), ('po_dB', 6), ('option_dB', 7)]:
            equal(subset[key], changes[:, k])
        equal(subset.min_change_dB, changes[:, :6].min(1))
        equal(subset.max_change_dB, changes[:, :6].max(1))
        equal(subset.same_sign, (subset.min_change_dB > 0) | (subset.max_change_dB < 0))
    if finer:
        w = pairs[(pairs.width_deg == 0) & pairs.same_sign & (pairs.max_range <= .5)]
        assert len(w) == 1460 and (w.change_dB * w.po_dB > 0).sum() == 961
        assert (w.change_dB * w.option_dB > 0).sum() == 872
    print('R8 verified', len(pairs), 'pairwise comparisons in', dest.name)


def measured():
    p = R[9]
    data = pd.read_csv(p / 'levels.csv')
    archive = p / 'IIIA.zip'
    assert sha256(archive.read_bytes()).hexdigest() == '56515af537d976373fcebe41116cc0a1b713caca69f8bb69b147a97eb36b081c'
    assert (p / 'AUSTIN_LICENSE.txt').read_bytes() == (ROOT.parent / 'PO_REVIEW_2/R5/AUSTIN_LICENSE.txt').read_bytes()
    with ZipFile(archive) as z:
        assert z.testzip() is None
        for j, f in enumerate(load(p / 'po.npz', 'frequency')):
            part = data[data.GHz == f]
            model = 2 if f == 5.15 else 1
            idx = 1 if f == 3.5 else (3 if f == 7 else 2)
            for k, pol in enumerate(('V', 'H')):
                d = part[part.pol == pol * 2]
                x = np.loadtxt(z.open(f'meas.m{model}_rcs.III.A.s1.fx{idx}.{pol}.txt'))
                equal(d.raw_GHz, x[:, 0] / 1.e9)
                equal(d.az_deg, x[:, 2])
                equal(d.measured_dBsm, x[:, 3])
                equal(d.po_dB, db(load(p / 'po.npz')[:, j, k]) - x[:, 3])
                if idx == 2:
                    ref = np.concatenate([db(load(p / f'whole_{n}_{f}.npz')) for n in (3, 2)])
                    equal(d.efie_dB, ref[0, :, k] - x[:, 3])
                    equal(d.cfie_dB, ref[1, :, k] - x[:, 3])
                    equal(d.solver_range_dB, np.ptp(ref[:, :, k], axis=0))
    assert (abs(data.po_dB) > 3).sum() == 2887
    print('R9 checked all 5,768 measurements against the archived Austin data.')


if __name__ == '__main__':
    files()
    roots()
    full_size()
    family(False)
    family(True)
    measured()
