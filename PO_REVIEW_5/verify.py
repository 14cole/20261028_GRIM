"""Offline checks. Use Python with NumPy and pandas, plus Bash. No solver imports."""
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
R1, R2, R3, R4, R5, R6, R7, R8 = [HERE / f'R{n}' for n in range(1, 9)]
PREV = HERE.parent / 'PO_REVIEW_4'
if not __debug__:
    raise RuntimeError('Run without -O so that assertions are enabled.')


def load(path, key='amp'):
    with np.load(path, allow_pickle=False) as z:
        return z[key]


def db(x):
    assert np.isfinite(x).all() and (np.abs(x) > 0).all()
    return 10 * np.log10(4 * np.pi * np.abs(x) ** 2)


def equal(a, b):
    np.testing.assert_allclose(np.ravel(a), np.ravel(b), rtol=0, atol=1e-8)


def files():
    for path in HERE.rglob('*.md'):
        for ref in re.findall(r'\]\(([^)#]+)', path.read_text()):
            if not ref.startswith(('https://', 'http://')):
                assert (path.parent / ref).exists(), (path, ref)
    for path in HERE.rglob('*.py'):
        compile(path.read_bytes(), str(path), 'exec')
    for path in HERE.rglob('*.sh'):
        subprocess.run(['bash', '-n', path], check=True)
    archives = list(HERE.rglob('*.npz'))
    for path in archives:
        with zipfile.ZipFile(path) as z:
            assert z.testzip() is None, path
    for directory in (R3, R5):
        subprocess.run([sys.executable, '-B', directory / 'check.py'], check=True)
    print('Checked local report links, script syntax and archive integrity.', len(archives), 'NPZ files.')


def steps():
    levels = pd.read_csv(R4 / 'levels.csv')
    changes = pd.read_csv(R4 / 'changes.csv')
    assert len(levels) == 1584 and len(changes) == 864
    for (case, offset, bounce), rows in levels.groupby(['case', 'offset_um', 'bounce']):
        ref = []
        for grid in (1, 2 if case == 'E' or offset >= 0 else 3):
            path = (PREV / 'R3' / f'{case}_{grid}_{offset}.npz' if case != 'E' and offset >= 0
                    else R4 / f'whole_{case}_{offset}_{grid}.npz')
            ref.extend(db(load(path)[:, :, 0, :2]))
        equal(rows.ref_dBsm, ref[2])
        equal(rows.spread_dB, np.ptp(ref, axis=0))
        for method in ('old', 'submitted', 'probe', 'union'):
            equal(rows[method], db(load(R4 / f'{method}.npz', f'{case}_{offset}_{bounce}')))
            equal(rows[method + '_error'], rows[method] - rows.ref_dBsm)
    keys = ['case', 'offset_um', 'bounce', 'az_deg', 'el_deg', 'pol']
    indexed = levels.set_index(keys, verify_integrity=True)
    before = indexed.loc[pd.MultiIndex.from_frame(changes[keys])]
    after = indexed.loc[pd.MultiIndex.from_frame(changes[keys].assign(offset_um=changes.offset_um + 1))]
    for col in ('ref_dBsm', 'submitted', 'probe', 'old', 'union'):
        equal(changes['ref_change_dB' if col == 'ref_dBsm' else col],
              after[col].to_numpy() - before[col].to_numpy())
    for mode, expected in [('auto', (173, 173)), ('one', (188, 191))]:
        a = levels[levels.bounce == mode]
        b = changes[changes.bounce == mode]
        assert a.screened.sum() == 663
        assert tuple(int((abs(a[a.screened][m + '_error']) > 3).sum()) for m in ('submitted', 'probe')) == expected
        for m in ('submitted', 'probe'):
            assert (abs(b[m] - b.ref_change_dB) > 3).sum() == 10
    print('R4 checked 1,584 levels and 864 paired changes.')


def exterior(held):
    root = R8 if held else R2
    rows = pd.read_csv(root / 'levels.csv')
    tab = rows if held else pd.read_csv(R6 / 'levels.csv')
    if not held:
        sheets = pd.read_csv(R7 / 'levels.csv')
        primary = pd.read_csv(R1 / 'levels.csv')
        assert len(primary) == len(rows) == len(sheets) == len(tab)
        for y in (primary, sheets, tab):
            equal(y.ref_dBsm, rows.ref_dBsm)
        assert primary.over3.sum() == 8 and primary.screened8.sum() == 2378
        assert sheets.screened.sum() == 2378
        assert (abs(sheets.sheet_dB) > 3).sum() == 362
        assert sheets[sheets.screened].miss.sum() == 281
        assert sheets[sheets.screened].all_pairs_over3.sum() == 254
    for (key, f), x in rows.groupby(['shape', 'GHz']):
        def source(n, suf):
            return (R8 / f'ref_{n}_{f}{suf}.npz' if held else R1 / f'ref_{key}_{n}_{f}{suf}.npz')
        v = np.concatenate([db(load(source(n, s))) for n, s in [(4,''), (3,''), (3,'_flip'), (4,'_flip')]])
        assert v.shape == (8, 72, 3, 2)
        equal(x.ref_dBsm, v[0])
        equal(x.depth_dB, v[0].max(axis=0) - v[0])
        equal(x.range_dB, np.ptp(v[:6], axis=0))
        equal(x.range8_dB, np.ptp(v, axis=0))
        assert (x.screened == (x.range_dB <= .5)).all()
        case = R8 / f'mix_4_{f}.npz' if held else R2 / f'band_{key}_4_{f}_1_32_1.npz'
        zero = case if held else R2 / f'band_{key}_4_{f}_1_16_1_control.npz'
        np.testing.assert_array_equal(load(case, 'root_xyz'), load(source(4, ''), 'root_xyz'))
        assert load(case, 'mode')[-1] == 32 and load(zero, 'constraint') < 1e-10
        mixed = db(load(case)[-1])
        equal(x.coupled_dBsm, mixed)
        equal(x.coupled_dB, mixed - v[0])
        equal(x.error8_dB, abs(mixed - v).max(axis=0))
        equal(x.blocked_dB, db(load(zero, 'root_zero')) - v[0])
        for name in ('po', 'option'):
            y = db(load((R8 if held else R6) / f'{key}_4_{name}.npz')[:, :, (f-3)//2])
            equal(tab.loc[x.index, name + '_dB'], y - v[0])
            equal(tab.loc[x.index, name + '_dBsm'], y)
        if not held:
            q = np.stack([db(load(PREV / 'R2' / f'direct_{key}_{n}_{f}{s}.npz'))
                          for n, s in [(4,''), (4,'_flip'), (3,''), (3,'_flip')]])
            equal(sheets.loc[x.index, 'sheet_dB'], q[0] - v[0])
            equal(sheets.loc[x.index, 'sheet_range_dB'], np.ptp(q, axis=0))
            equal(sheets.loc[x.index, 'all_pairs_over3'], abs(q[:, None] - v[None, :6]).min(axis=(0, 1)) > 3)
    sel = rows[rows.screened]
    counts = (len(rows), len(sel), (sel.error8_dB <= .5).sum(), (abs(rows.blocked_dB) > 3).sum(),
              (abs(sel.blocked_dB) > 3).sum(), (abs(tab[tab.screened].po_dB) > 3).sum(),
              (abs(tab[tab.screened].option_dB) > 3).sum())
    assert counts == ((864,729,708,264,192,216,170) if held else (2592,2380,2346,846,686,734,767))
    assert abs(sel.coupled_dB).max() < .5 and abs(rows.coupled_dB).max() < 3
    print(root.name, len(sel), 'screened. Largest absolute coupled difference, dB', abs(sel.coupled_dB).max())


if __name__ == '__main__':
    files()
    steps()
    exterior(False)
    exterior(True)
    for label in ('amp', 'root'):
        a = load(R2 / 'audit.npz', label)
        b = load(R2 / 'audit.npz', 'schur_' + label)
        assert np.linalg.norm(a - b) / np.linalg.norm(b) < 1e-9
    print('Round 5 saved evidence passed.')
