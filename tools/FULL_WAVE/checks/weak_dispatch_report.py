"""Check the entire polarization grid and re-integrate the prism references."""
import csv

import numpy as np

from fullwave.files import CHANNELS
from .born_report import evaluate,directions
from .ellipsoid_report import counts,label
from .weak_dispatch import TRIALS,control,BODIES,SIZES,SCALE
from .weak_box_report import upper
from .krylov_report import ROOT,read,field,compare


def references(text):
    table = {}
    text += [
        '## Unseen prisms','',
        'Use the [displacement integral](WEAK_BOXES.md) and its absolute '
        f'Neumann remainder with material increment {SCALE:g} (1−0.2j). '
        'D here is the diagonal. Compare quadrature orders 18 and 26. '
        'Show the maximum change in dB over all nonzero samples. The '
        'allowance in the solver table bounds the omitted terms in '
        'exact arithmetic and excludes roundoff and quadrature errors. '
        'These three cases were chosen after installing the selection rule.','',
        '| prism | widths, m | rotation x, y, z in degrees | property | kD | reference change, dB |',
        '|---|---|---|---|---:|---:|']
    for name in TRIALS:
        y,b = table[name] = control(name)
        assert y.shape==(168,4)
        if name in BODIES:
            z,_ = control(name,18)
            change = abs(20*np.log10(abs(z)/abs(y))).max()
            w,r,key = BODIES[name]
            text.append(f'| {name} | {w} | {r} | {key} | {SIZES[name]:g} | {change:.5g} |')
    return table


def line(row,truth,sink):
    mode,name = row['mode'],row['kind']
    assert TRIALS[row['index']]==name and row['threads']==1
    d = row['detail']
    x = field(row)
    assert x.shape==(168,4) and np.isfinite(x).all()
    y,bound = truth[name]
    s = compare(x,y,False)
    if mode=='surface':
        assert 'automatic_weak_volume' not in d and 'air_reference' in d
        state = d['air_reference']
    else:
        assert d['method']=='volume' and d['automatic_weak_volume']
        state = d['static_mean']
        assert state['applied'] and ('coarser' in d)==(mode!='survey')
        if 'coarser' in d:
            assert state['reused']
    e,m = field(row,'eps')[0],field(row,'mu')[0]
    dark,selected,db,bad,active = evaluate(e,m,x,y)
    assert state['first_order_nulls']==dark
    assert s['over_3dB']+s['weak_over_3dB']==int(bad.sum())
    az,el,_ = directions(False)
    for i,j in np.argwhere(selected | ~active | (abs(db)>1.)):
        sink.writerow((name,mode,az[i//len(el)],el[i%len(el)],CHANNELS[j],
                       int(selected[i,j]),int(active[i,j]),abs(x[i,j]),abs(y[i,j]),
                       abs(x[i,j]-y[i,j]),db[i,j] if active[i,j] else ''))
    adjusted = '–' if bound is None else f'{upper(x,y,bound):.5g}'
    return (f"| {name} | {mode} | {d['dof']} | {row['wall']:.4f} | "
            f"{row['cpu_s']:.4f} | {row['peak_MiB']:.1f} | {s['pct_1dB']:.2f} | "
            f"{label(s)} | {counts(s)} | {s['max_leakage_m']:.4g} | "
            f"{s['all_complex_peak']:.4g} | {adjusted} | {len(d['alerts'])} |")


def run():
    rows = read(ROOT/'weak_dispatch.jsonl')
    host = rows[0]
    order = [(k,m) for m in ('standard','survey','fine') for k in TRIALS]
    assert [(r['kind'],r['mode']) for r in rows]==order+[('sphere','surface')]
    text = [
        '# Automatic weak bistatic scattering','',
        'For small electrical sizes and one weak constant scalar medium in air, '
        'automatic bistatic jobs can use [volume polarization](MEAN_FIELDS.md) '
        'with a surface integral for the mean static response. The corrected '
        'transmission surface solve remains accessible with `air_reference=true`. '
        'This test includes that override for a sphere with otherwise automatic settings. '
        'See [explicit surface grids](BORN_NULLS.md) for the other controls.','',
        'The [weak sphere](DUAL_ORBITS.md) has k₀a = 0.02. The same radial '
        'series evaluated at 2e−8 gives the static row. Both are compared on '
        'the three-times-subdivided icosahedron. Six [tilted bodies](BORN_NULLS.md) '
        'use the analytic static response of the smooth ellipsoid. This comparison '
        'includes faceting error. The final group uses an independent finite-frequency '
        'reference on the same polyhedral geometry.','']
    truth = references(text)
    text += [
        '','## All polarizations','',
        f"Linux x64, {host['cpu']}, NumPy {host['numpy']}, SciPy {host['scipy']}. "
        'One native and BLAS worker sharing a four-core quota with a higher-priority '
        'task. Fresh process per row. Time from the solve request to the returned '
        'field includes passive power checks. Peak process RSS includes Python. '
        'Unknowns refer to the last grid. Standard and fine use two grids. '
        'The survey grid is single and carries a warning.','',
        'Score all four channels at each of 168 receive directions. Separate the '
        'samples down through −40 dB and the weaker returns. Report the percentage '
        'within 1 dB in the first group. Track the largest absolute computed field '
        'in meters at numerical zeros (reference at most 1e−12 of peak), excluded '
        'from the dB columns. ΔF uses every sample and the reference peak. '
        'The allowance column gives the worst dB difference after expanding '
        'the interval by the series remainder. Count alerts on the returned grid. '
        'See [individual samples](weak_dispatch.csv) for first-order cancellations '
        'above the numerical floor in the result, reference zeros and discrepancies '
        'above 1 dB. The JSON lines retain the complete fields.','',
        '| case | mode | unknowns | wall s | CPU s | MiB | main % in 1 dB | max dB main/weak | '
        '>3 dB main/weak | leak m | ΔF | with allowance dB | alerts |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    with (ROOT/'weak_dispatch.csv').open('w',newline='',encoding='utf-8') as f:
        sink = csv.writer(f,lineterminator='\n')
        sink.writerow(('case','mode','azimuth','elevation','channel','first_order_null',
                       'above_numerical_floor','field_m','reference_m','error_m','signed_dB'))
        for r in rows:
            assert r['system']=='linux' and r['cpu']==host['cpu']
            text.append(line(r,truth,sink))
    text += ['','## Repeat from the tool directory','',
             'Keep the high-precision coefficients in `results/radial_precision.jsonl`.','',
             '```bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
             '(','for q in standard survey fine; do','  for i in {0..10}; do',
             '    nice -n 19 python -m checks.weak_dispatch "$i" "$q" || exit',
             '  done','done','nice -n 19 python -m checks.weak_dispatch 0 surface || exit',
             ') >results/weak_dispatch.jsonl','nice -n 19 python -m checks.weak_dispatch_report','```','']
    (ROOT/'WEAK_DISPATCH.md').write_text('\n'.join(text),encoding='utf-8')


if __name__=='__main__':
    run()
