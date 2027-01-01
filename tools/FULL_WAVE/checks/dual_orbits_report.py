"""Verify all four symmetry averages, then the public three-frame implementation."""
from argparse import ArgumentParser
import csv

import numpy as np

from .dual_orbits import GROUPS, TRIALS
from .dual_series_report import label
from .krylov_report import ROOT, read, field, compare
from .radial_report import references


def assess(x,y):
    assert x.shape==y.shape==(168,4) and np.isfinite(x).all()
    v = compare(x,y,False)
    weak = f"{v['weak_worst_dB']:.5g}" if v['looks']>v['above_floor'] else '–'
    return v,f"{v['worst_dB']:.5g}/{weak}"


def group(path):
    rows = read(ROOT/path)
    assert [(r['kind'],r['ka'],r['minimum']) for r in rows]==TRIALS
    for r in rows:
        assert r['system']=='linux' and r['cpu']==rows[0]['cpu'] and r['threads']==1
    return rows


def misses(writer,r,method,score):
    for m in score['misses']:
        writer.writerow([r['kind'],r['ka'],r['minimum'],method,m['az'],m['el'],m['channel'],
                         int(m['weak']),m['dB'],m['delta_m']])


def report(public):
    data = group('dual_orbits.jsonl')
    control = read(ROOT/'dual_series.jsonl')
    direct = {(r['kind'],r['ka'],r['minimum']):r for r in control}
    ref = references()
    host = data[0]
    text = [
        '# Rotation tests on low-frequency material regions','',
        'For an icosahedral input, confirm all signed coordinate cycles used here '
        'map the complete triangle set to itself. The input has one label and '
        'uniform material in each layer. The working panels need not be identical '
        'after a rotation. Illuminate at every rotated direction and evaluate the '
        'corresponding receive bases using a single pair of surface currents per '
        'excitation. Restore the incident and receive phases of the original origin. '
        'Average complex amplitudes, including the transparent companion when used.','',
        'One is the ordinary solve on the working grid. Three cycles the Cartesian '
        'axes without sign changes. Twelve adds even sign changes, and 24 also '
        'includes inversion. Each column gives worst dB through 40 dB below peak '
        'and then weaker returns. A dash denotes no weaker finite samples. '
        'Use the [higher precision series](RADIAL_PRECISION.md) with a 1e−12 '
        'amplitude threshold relative to peak. Include every channel at 168 '
        'bistatic receive directions. The row labels give material, k₀a, and the '
        'custom mesh minimum. [Misses over 1 dB](orbit_misses.csv) include each '
        'of these calculations.','',
        f"Linux x64, {host['cpu']}, one BLAS and native worker on a shared "
        f"four-core quota, NumPy {host['numpy']}, SciPy {host['scipy']}. "
        'Wall and CPU seconds include all rotations, factorization and solution. '
        'RSS is the peak of a fresh process per row. Compare all variants within '
        'a row to control for changes of mesh and numerical integration.','',
        '| case | currents | 1 | 3 | 12 | 24 | wall s | CPU s | MiB |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    with (ROOT/'orbit_misses.csv').open('w',newline='',encoding='utf-8') as stream:
        writer = csv.writer(stream,lineterminator='\n')
        writer.writerow(('material','ka','minimum','frames','az_deg','el_deg','channel',
                         'weak','signed_dB','error_m'))
        for i,(key,r) in enumerate(zip(TRIALS,data)):
            assert r['index']==i and r['case']=='dual_orbits'
            assert [s['order'] for s in r['records']]==list(GROUPS)
            y = ref[key[:2]]
            scores = []
            for record in r['records']:
                x = field(record)
                v,txt = assess(x,y)
                for k,value in record['score'].items():
                    np.testing.assert_allclose(v[k],value,rtol=1.e-8,atol=2.e-9)
                scores.append(txt)
                misses(writer,r,record['order'],v)
            if key in direct:
                err = abs(field(r['records'][0])-field(direct[key])).max()/abs(y).max()
                assert err<2.e-8
            text.append(f"| {label(r)} | {r['detail']['dof']} | "+" | ".join(scores)+
                        f" | {r['wall']:.2f} | {r['cpu_s']:.2f} | {r['peak_MiB']:.1f} |")
        text += [
            '', 'Three frames remove most of the main-return error attributable '
            'to axis choice in this study. More frames lower leakage in deep '
            'minima but cannot rescue the weak-contrast example at k₀a = 0.02. '
            'Even the larger projected space misses main samples for the coarsest '
            'double layer. Retain the three-frame test and a warning when the '
            'projection changes a return substantially. Verify a new object '
            'with finer panels and consider a volume comparison for low contrast.','']
        if public:
            installed = group('dual_projected.jsonl')
            text += [
                '## Public solver check','',
                'Use three frames only if the full oriented, labeled input has '
                'this exact proper rotation and the remeshed interfaces lose it. '
                'The run includes power and interior checks. Count changes above '
                'the local complex-field thresholds. Give leakage at numerical '
                'zeros, maximum complex error and discrepancy from the corresponding '
                'pilot relative to reference peak. Roundoff in different solve '
                'batches can affect very deep ratios.','',
                '| case | frames | main/weak dB | changed main/weak | leakage | error | vs pilot | wall s | CPU s | MiB |',
                '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
            for i,r in enumerate(installed):
                x,y = field(r),ref[TRIALS[i][:2]]
                d = r['detail']
                cycle = d.get('axis_cycle',{})
                count = cycle.get('frames',1)
                assert d['algorithm']=='loop_tree' and count in (1,3)
                pilot = data[i]['records'][GROUPS.index(count)]
                u = abs(x-field(pilot)).max()/abs(y).max()
                assert u<2.e-8
                v,txt = assess(x,y)
                misses(writer,r,'public',v)
                changes = f"{cycle['main_changed']}/{cycle['weak_changed']}" if cycle else '–'
                text.append(f"| {label(r)} | {count} | {txt} | {changes} | "
                            f"{v['max_leakage_m']/v['peak_m']:.4g} | {v['all_complex_peak']:.4g} | "
                            f"{u:.4g} | {r['wall']:.2f} | {r['cpu_s']:.2f} | {r['peak_MiB']:.1f} |")
    text += ['','## Repeat from the tool directory','',
             'For the unprojected values in `dual_series.jsonl` use the legacy experiment '
             'in `checks.dual_series_report`. The report also needs the saved high precision '
             'coefficients.','',
             '```bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
             'for i in {0..10}; do',
             '  nice -n 19 python -m checks.dual_orbits "$i" || exit',
             'done >results/dual_orbits.jsonl']
    if public:
        runs = [f'"{name} {x:g} {n}"' for name,x,n in TRIALS]
        text += ['for c in '+' '.join(runs)+'; do',
                 '  nice -n 19 python -m checks.dual_series $c || exit',
                 'done >results/dual_projected.jsonl']
    text += ['python -m checks.dual_orbits_report'+(' --public' if public else ''),'```','']
    (ROOT/'DUAL_ORBITS.md').write_text('\n'.join(text),encoding='utf-8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--public',action='store_true')
    report(**vars(p.parse_args()))
