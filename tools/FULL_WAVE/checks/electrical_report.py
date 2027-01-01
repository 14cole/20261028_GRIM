"""Audit size, measured cost and all four channels of the volume grid study."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import numpy as np

from fullwave.files import CHANNELS
from fullwave.refinement import compare_samples,MAIN,WEAK
from .electrical_cells import CATALOG,VALIDATION,result
from .rocket_report import read
from .tensor_cases import directions,compare

ROOT = Path('results')


def values(r,key):
    return np.ascontiguousarray(r[key],float).view(complex)


def audit(r,misses):
    az,el,_ = directions(False)
    ref,x,a,b = [values(r,k) for k in ('truth','field','fine','coarse')]
    assert ref.shape==(len(az)*len(el),4)
    s = result(x,ref,a,b)
    for k in s.keys()-{'misses'}:
        np.testing.assert_allclose(s[k],r['score'][k],rtol=1.e-11,atol=1.e-14)
    d = r['details']
    assert r['series_change_m']<1e-11
    scale = d.get('extrapolation_scale',0.)
    np.testing.assert_allclose(a+scale*(a-b),x,atol=1.e-13)
    relative = compare_samples(a,b)
    flags = relative.relative>np.where(relative.main,MAIN,WEAK)
    truth = compare_samples(x,ref,reference=True)
    ok = abs(ref)>truth.peak*1.e-12
    for i,j in np.argwhere(ok & (abs(truth.db)>1.)):
        misses.writerow([r['name'],r['ppw'],az[i//len(el)],el[i%len(el)],CHANNELS[j],
                         int(truth.main[i,j]),int(flags[i,j]),truth.db[i,j],
                         abs(x[i,j]-ref[i,j]),relative.db[i,j],relative.relative[i,j]])
    return s,compare(a,ref,False),compare(b,ref,False)


def main():
    p = ArgumentParser()
    p.add_argument('--finer',action='store_true')
    p.add_argument('--release',action='store_true')
    args = p.parse_args()
    rows = read(ROOT/'electrical_cells.jsonl')
    assert [(r['name'],r['ppw']) for r in rows]==[(key,n) for n in [0,12,16,20] for key in CATALOG]
    materials = CATALOG
    if args.finer or args.release:
        extra = read(ROOT/'electrical_finer.jsonl')
        assert len(extra)==5 and {r['name'] for r in extra}==set(CATALOG)
        assert all(r['ppw']==24 for r in extra)
        rows.extend(extra)
    if args.release:
        materials = CATALOG|VALIDATION
        extra = read(ROOT/'electrical_release.jsonl')
        assert [r['name'] for r in extra]==list(materials)
        assert all(r['ppw']=='release' for r in extra)
        rows.extend(extra)
    first = rows[0]
    az,el,tx = directions(False)
    text = ['# Volume resolution in internal wavelengths','',
            'Use the same translated sphere triangulation for all jobs. The spheres '
            'have exact complex fields from the [radial series](TENSORS.md) for the '
            'smooth shape. Use three materials from the [cell testing trials](PULSE.md) '
            'and add an absorbing medium and a medium with both electric and magnetic '
            'contrast. Represent isotropic permittivities as diagonal tensors to force '
            'the volume method. Resolve the shape and material response together.','',
            '| Medium | k₀a | εᵣ | μᵣ | Index magnitude |',
            '|:---|---:|:---|:---|---:|']
    for name,(ka,e,m) in materials.items():
        text.append(f'| {name} | {ka:g} | {e} | {m} | {abs(e*m)**.5:.5g} |')
    if args.release:
        text += ['','Release uses automatic settings, the packaged single-octant FFT '
                 'and the target chosen on the first five media. The last five '
                 'materials were reserved for this comparison.']
    text += ['',
             f"Incident azimuth and elevation {tx[0]:g}° and {tx[1]:g}°, {len(az)} "
             f"receive azimuths by {len(el)} elevations and all four channels. "
             f"The maximum series change between orders 18 and 28 was "
             f"{max(r['series_change_m'] for r in rows):.3g} m. Report the actual "
             'resolution of the coarser grid in cells per internal wavelength. '
             'Zero for the request means a minimum of 16 cells across the diameter '
             'and 12 per external wavelength. The other trials increase the count '
             'if needed to meet the internal request as well. Multiply by 1.6 '
             'and round up for the second grid. Extrapolate linearly in cell width '
             'subject to the public correction check.','',
             f"Linux x64 on {first['cpu']}. Four-core quota shared with other CPU "
             'jobs. One worker, one BLAS thread. Wall and CPU seconds cover both '
             'direct solves and the extrapolation, with checks for lossless energy '
             'or passivity. Peak RSS includes interpreter and series evaluation. The '
             'fixed-count trials use the full-spectrum convolution at 1d99f87. '
             'Historical memory forecasts in raw diagnostics may differ from the '
             'measured full operator storage. Use the measured peak RSS here.','',
             '## Per-run costs and field errors','',
             'Within 1 dB and worst use reference amplitudes down to 40 dB below '
             'peak. Weak includes smaller finite returns. Count errors over 3 dB '
             'in each group. Exclude theoretical zeros below 1e−12 of peak and '
             'show the largest absolute leakage there. The last column includes '
             'all complex samples, normalized to the series peak.','',
             '| Medium | Request | Actual | Grids | Wall s | CPU s | MiB | Within 1 dB % | Worst dB | >3 | Weak dB | >3 weak | Null m | ΔF |',
             '|:---|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    compare_table = []
    refs = {}
    with (ROOT/'electrical_misses.csv').open('w',encoding='utf8',newline='') as file:
        tab = csv.writer(file,lineterminator='\n')
        tab.writerow(['name','request','az_deg','el_deg','channel','main','flag','signed_dB',
                      'absolute_m','direct_change_dB','relative_direct_change'])
        for r in rows:
            assert r['threads']==1 and r['system']=='linux' and r['cpu']==first['cpu']
            name,n = r['name'],r['ppw']
            assert r['case']=='resolution',(name,n,r.get('reason'))
            ref = values(r,'truth')
            np.testing.assert_allclose(ref,refs.setdefault(name,ref),atol=1.e-14)
            s,f,c = audit(r,tab)
            d = r['details']
            pair = f"{d['coarser']['shape'][0]} → {d['shape'][0]}"
            text.append(f"| {name} | {n} | {r['actual_ppw']:.2f} | {pair} | {r['wall']:.2f} | "
                        f"{r['cpu_s']:.2f} | {r['peak_MiB']:.1f} | {s['pct_1dB']:.3f} | "
                        f"{s['worst_dB']:.5g} | {s['over_3dB']} | {s['weak_worst_dB']:.5g} | "
                        f"{s['weak_over_3dB']} | {s['max_leakage_m']:.4g} | {s['all_complex_peak']:.4g} |")
            def err(v):
                return f"{v['worst_dB']:.4g} / {v['weak_worst_dB']:.4g}"
            compare_table.append(f"| {name} | {n} | {err(c)} | {err(f)} | {err(s)} | "
                                 f"{s['flags']} | {s['quiet']} | {s['quiet_weak']} | "
                                 f"{d['relative_residual']:.3g} |")
    text += ['','## Direct fields, extrapolation and the local warning','',
             'Each pair is maximum absolute error in dB through the floor and in '
             'the weaker group. Use zero when there are no finite weak returns. '
             'Count samples where direct complex change divided by the stronger '
             'direct amplitude exceeds the equivalent of 1 dB in band or 3 dB '
             f"below it, including nulls. There are {4*len(az)*len(el)} samples per run. "
             'Quiet counts finite errors over 3 dB in the returned field that did '
             'not trigger that per-sample condition. The residual is for the finer '
             'direct solve. See [all finite errors over 1 dB](electrical_misses.csv).','',
             '| Medium | Request | Coarse | Fine | Returned | Flags | Quiet | Quiet weak | Residual |',
             '|:---|---:|:---|:---|:---|---:|---:|---:|---:|',*compare_table,'',
             '## Reproduce from tools/FULL_WAVE','',
             '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
             'for ppw in 0 12 16 20; do','  for name in '+' '.join(CATALOG)+'; do',
             '    nice -n 19 python -m checks.electrical_cells "$name" "$ppw" || exit',
             '  done','done >results/electrical_cells.jsonl']
    if args.finer or args.release:
        text += ['for name in dense magnetic electric mixed loss; do',
                 '  nice -n 19 python -m checks.electrical_cells "$name" 24 || exit',
                 'done >results/electrical_finer.jsonl']
    if args.release:
        text += ['for name in '+' '.join(materials)+'; do',
                 '  nice -n 19 python -m checks.electrical_cells "$name" --release || exit',
                 'done >results/electrical_release.jsonl']
    text += ['python -m checks.electrical_report'+(' --release' if args.release else ' --finer' if args.finer else ''),'~~~','']
    (ROOT/'ELECTRICAL.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
