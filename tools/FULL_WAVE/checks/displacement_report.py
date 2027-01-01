"""Bidirectional geometry errors and field sensitivity. All stored lengths are meters."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import numpy as np

from .displacement_trial import CASES, LEVELS
from .large_pec import load
from .metrics import score
from .rocket_report import read

ROOT = Path('results')
PLAN = ROOT/'geometry_plans.jsonl'
SHEET = ROOT/'displacement.jsonl'
CSV = 'displacement_fields.csv'


def geometry(rows, initial):
    first = rows[0]
    assert all((r['cpu'], r['system'], r['threads']) ==
               (first['cpu'], 'linux', first['threads']) for r in rows)
    n = first['threads']
    head = [f"Linux x64 on {first['cpu']}, {n} BLAS and kernel "
            + ('worker at low priority sharing the host with a four-core sweep. '
               if initial else 'workers on a four-core quota. ')
            + 'Fresh process for every case. MiB gives peak process RSS. Total wall time '
            'covers advance planning alone for plans and includes the solver and '
            'field save for actual sweeps. Audit is the cost in seconds of the '
            'bidirectional test alone, included in total. Center is the previous '
            'one-way displacement check on new centroids. In → mesh and mesh → in '
            'include both surface and rim tests. Report all three in one-way phase '
            'radians in air. Site indicates the source location of the larger distance.', '',
            '| Shape | Profile | GHz | Currents | Plan | Wall s | MiB | Audit s | Center | In → mesh | Mesh → in | Site | Old alarm | New alarm |',
            '|:---|:---|---:|---:|:---|---:|---:|---:|---:|---:|---:|:---|:---|:---|']
    for row in rows:
        e = row['extended']
        u, v = e['input_to_mesh'], e['mesh_to_input']
        k = row['k']
        worse = u if u['max_m'] >= v['max_m'] else v
        assert np.isclose(worse['max_m']*k, e['max_rad'])
        delta = np.linalg.norm(np.subtract(worse['source_m'], worse['closest_m']))
        assert np.isclose(worse['max_m'], delta)
        old = row['center_rad'] > .08
        new = e['max_rad'] > .08 or bool(e['unmatched_rims'])
        assert old == row['old'] and new == bool(row['geometry_alerts'])
        assert set(row['geometry_alerts']).issubset(row['alerts'])
        head.append(f"| {row['name']} | {row['mode']} | {row['ghz']:g} | {row['dof']:,} | "
                    f"{'yes' if row['case']=='geometry plan' else 'no'} | "
                    f"{row['seconds']:.2f} | {row['peak_MiB']:.1f} | {row['audit_s']:.4f} | "
                    f"{row['center_rad']:.5g} | {k*u['max_m']:.5g} | {k*v['max_m']:.5g} | "
                    f"{worse['kind']} | {'yes' if old else 'no'} | {'yes' if new else 'no'} |")
    return head + ['']


def fields(rows, store):
    records = {r['name']+'-'+r['mode']: r for r in rows if r['name'] != 'rocket'}
    assert len(records) == len(CASES)*len(LEVELS)
    if store:
        with (ROOT/CSV).open('w', newline='', encoding='ascii') as f:
            w = csv.writer(f, lineterminator='\n')
            w.writerow(['run', 'az_deg', 'el_deg'] +
                       [f'{p}_{q}_m' for p in ('VV','HH','VH','HV') for q in ('real','imag')])
            for name, r in records.items():
                a = np.ascontiguousarray(np.load(r['save']))
                assert a.shape == (360, 4) and a.dtype == complex
                for j, data in enumerate(a):
                    w.writerow([name, .7+3*(j//3), (9,31,67)[j%3], *data.view(float)])
    data = {k: [] for k in records}
    with (ROOT/CSV).open(encoding='ascii') as f:
        reader = csv.reader(f)
        next(reader)
        for k, az, el, *values in reader:
            j = len(data[k])
            assert float(az) == .7+3*(j//3) and int(el) == (9,31,67)[j%3]
            data[k].append(list(map(float, values)))
    x = {k: np.asarray(v).view(complex) for k, v in data.items()}
    assert all(v.shape == (360,4) and np.isfinite(v).all() for v in x.values())
    text = ['## Field sensitivity', '',
            'Check [all four amplitudes](displacement_fields.csv) at three elevations '
            'and 120 azimuths per sheet at 2 GHz. For the rocket plans, use the '
            '[current survey, default and tight field grids](CURRENT.md) and both '
            'co-polar channels only. The comparisons use fine for each sheet and '
            'tight for the rocket. Separate samples through and below −40 dB from '
            'the reference peak. ΔF is the largest complex discrepancy as a fraction '
            'of peak. A changed geometry is one possible source of these differences. '
            'Basis and quadrature errors also change. There is no exact field control.', '',
            '| Shape | Profile | GHz | Alarm | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF |',
            '|:---|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for row in rows:
        label = row['mode']
        name = row['name']
        if label in ('fine','tight'):
            continue
        g = row['ghz']
        if name == 'rocket':
            y, ref = [load(f'{item}-{g:g}', 'current_fields.csv')[:, :2]
                      for item in (label, 'tight')]
        else:
            y, ref = x[name+'-'+label], x[name+'-fine']
        s = score(y, ref)
        text.append(f"| {name} | {label} | {g:g} | {'yes' if row['geometry_alerts'] else 'no'} | "
                    f"{s['above_floor']} | {s['pct_1dB']:.2f}% | {s['over_3dB']} | {s['worst_dB']:.4g} | "
                    f"{s['looks']-s['above_floor']} | {s['weak_over_3dB']} | {s['weak_worst_dB']:.4g} | "
                    f"{s['relative_complex_peak']:.4g} |")
    return text + ['']


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument('--full', action='store_true')
    p.add_argument('--collect', action='store_true')
    a = p.parse_args()
    plans = read(PLAN)
    assert {r['name'] for r in plans} == set(CASES)
    text = ['# Geometry changes between input and solution mesh', '',
        'Four open sheets measure 240 by 150 mm with 8,000 original triangles, '
        'at 2 GHz. The sheet impedance is 65 + 4j Ω. The seam separates it from '
        'a region with 210 − 18j Ω. Bump is a shallow Gaussian cap. Beads has '
        'ridges and a depression. Crease is a low triangular ridge. See the '
        '[exact geometry script](../checks/displacement_trial.py). '
        'The light profile intentionally lowers the survey minimum to 125. '
        'These plans carry an additional coarse-resolution warning.', '',
        'The 0.08-radian criterion is unchanged. A sliding seam can keep every '
        'new triangle center on the original sheet. New tests project vertices, '
        'centers and edge midpoints in both directions. Repeat on rim segments '
        'within each named boundary, including material seams. This check cannot '
        'bound the unsampled distance or the field error. It sees the specified '
        'triangulation, including any facets in a curved shape.', '',
        '## Initial plans', '', *geometry(plans, True)]
    if a.full:
        rows = read(SHEET)
        assert len(rows) == 25
        text += ['## Production meshes', '', *geometry(rows, False), *fields(rows, a.collect)]
    text += ['## Repeat from tools/FULL_WAVE', '',
             'For a report using only archived data, run the last command without `--collect`.', '',
             '~~~bash', """for s in bump beads crease seam; do
 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 nice -n 19 python -m checks.displacement_trial "$s" light --threads 1 --plan || exit
done""" + ' >'+str(PLAN)]
    if a.full:
        text += ['export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
                 """(
for s in bump beads crease seam; do
 for mode in light survey standard fine; do
  python -m checks.displacement_trial "$s" "$mode" || exit
 done
done
for g in 1.5 3 4; do
 for mode in coarse default tight; do
  python -m checks.displacement_trial rocket "$mode" --plan --ghz "$g" || exit
 done
done
)""" + ' >'+str(SHEET)]
    text += ['python -m checks.displacement_report'+(' --full --collect' if a.full else ''), '~~~', '']
    (ROOT/'GEOMETRY.md').write_text('\n'.join(text), encoding='utf8')


if __name__ == '__main__':
    main()
