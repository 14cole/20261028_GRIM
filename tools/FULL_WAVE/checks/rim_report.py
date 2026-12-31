"""Audit all polar angles of the noncyclic rim experiments."""
from argparse import ArgumentParser
import csv
from pathlib import Path
from .rocket_report import read


def write(files,plate):
    data = [r for f in files for r in read(f)]
    cases = [r for r in data if r['case']=='rims']
    controls = [r for r in data if r['case']=='rim_ref']
    paths = [r for r in data if r['case']=='refused']
    assert len(set((r['name'],r['method']) for r in data))==len(data)
    assert all(r['cpu']==data[0]['cpu'] for r in data)
    assert all(r['threads']==1 for r in controls)
    assert all(r['threads']==r['options']['threads']==4 for r in cases)
    assert all(r['name'] in [c['name'] for c in controls] for r in cases)
    with open('results/rim_misses.csv','w',newline='',encoding='ascii') as out:
        w = csv.writer(out,lineterminator='\n')
        w.writerow(['shape','held_out','GHz','method','theta_deg','channel','delta_dB','weak','abs_error_m'])
        for r in controls+cases:
            assert len([d for d in r['misses'] if not d['weak']])==(
                   r['above_floor']-round(r['pct_1dB']*r['above_floor']/100))
            for weak,label in [(True,'weak_over_3dB'),(False,'over_3dB')]:
                assert sum(d['weak']==weak and abs(d['signed_dB'])>3 for d in r['misses'])==r[label]
            for d in r['misses']:
                w.writerow([r['name'],int(r['held']),r['ghz'],r['method'],d['theta'],d['channel'],
                            d['signed_dB'],int(d['weak']),d['delta_m']])
    c = controls[0]
    lines = ['# General triangular mesh near thin rims','',
             f"Linux x64, {c['cpu']}, four-core quota. One native and BLAS thread for each "
             'GHOST reference, four for each FULL_WAVE run. Each case is a new process. '
             'Wall time includes remeshing and all field samples. Reference times include '
             'both orders and the initial GHOST import. MiB is peak RSS. Some runs '
             'overlap lower-priority accuracy checks. Use the timings only as a guide.','',
             f"Input bodies have {c['sides']} sides. The independent meridian controls use the "
             'continuous profiles in [rim_cases.py](../checks/rim_cases.py). Angles run from '
             '0° to 180° in 1.25° steps from the positive axis. Each VV and HH is one '
             'sample. Compare magnitudes down to 40 dB below the reference peak, then '
             'report the remaining values separately. ΔF / peak keeps phase. See [every '
             'difference above 1 dB](rim_misses.csv), including reference changes.','',
             'Both base and refine force a general dense 3-D mesh on the faceted input. '
             'Refine adds the same thin rim sizing rule as the [rocket study](FINS.md). '
             'Ring enables automatic rotational meshing and Fourier reduction. The reference '
             'row shows the change from '
             f"{c['panels']//2} to {c['panels']} GHOST panels per wavelength. The fine "
             'GHOST result is the common control.','']
    for held in (False,True):
        if not any(r['held']==held for r in data):
            continue
        lines += ['## '+('Held out' if held else 'Development cases'),'',
                  '| Body | GHz | Mesh | Currents | Rims | Wall s | MiB | Band | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | ΔF / peak |',
                  '|:---|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for r in data:
            if r['held']!=held or r['case']=='refused':
                continue
            d = r.get('details',{})
            n = f"{d['dof']:,}" if d else '–'
            rim = d.get('fin_refinement',{}).get('lines','–')
            lines.append(f"| {r['name']} | {r['ghz']:g} | {r['method']} | {n} | {rim} | {r['seconds']:.2f} "
                         f"| {r['peak_MiB']:.1f} | {r['above_floor']} | {r['pct_1dB']:.2f}% | {r['over_3dB']} | "
                         f"{r['worst_dB']:.4g} | {r['looks']-r['above_floor']} | {r['weak_over_3dB']} | "
                         f"{r['weak_worst_dB']:.4g} | {r['relative_complex_peak']:.4g} |")
        lines.append('')
    if paths:
        lines.extend(['## Refusals',''])
        lines.extend(f"* {r['name']} {r['method']} after {r['seconds']:.2f} s, "
                     f"{r['peak_MiB']:.1f} MiB. {r['reason']}" for r in paths)
        lines.append('')
    lines.extend(['## Per-run diagnostics','',
                 'The cross channels vanish for the continuous profile. Cross is the largest '
                 'leakage in meters. Interior is the maximum sampled field inside the PEC '
                 'relative to the incident field.','',
                 '| Body | Method | Worst in band | Cross m | Interior | Alerts |',
                 '|:---|:---|:---|---:|---:|:---|'])
    for r in cases:
        d = r['details']
        probe = d.get('interior',{}).get('max_field')
        interior = '–' if probe is None else f'{probe:.5g}'
        lines.append(f"| {r['name']} | {r['method']} | {r['worst_theta']:g}° {r['channel']} | "
                     f"{r['leakage_m']:.4g} | {interior} | {' / '.join(d['alerts']) or '–'} |")
    if plate:
        lines.extend(['','## Rectangular metal plate','',
                 'Use [Austin IIB](AUSTIN.md), with the same thread count and CPU as above. '
                 'Compare magnitudes with the published computation and measurements separately. '
                 'The table repeats timings for the two controls of the same job.','',
                 '| GHz | Mesh | Control | Currents | Wall s | MiB | Band | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB |',
                 '|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
        for r in read(plate):
            assert r['name']=='IIB' and r['threads']==4 and r['cpu']==c['cpu']
            method = 'refine' if r['options']['fin_refine'] else 'base'
            for control,s in r['scores'].items():
                lines.append(f"| {r['ghz']:g} | {method} | {control} | {r['details']['dof']:,} | {r['seconds']:.2f} | "
                             f"{r['peak_MiB']:.1f} | {s['above_floor']} | {s['pct_1dB']:.2f}% | {s['over_3dB']} | "
                             f"{s['worst_dB']:.4g} | {s['looks']-s['above_floor']} | {s['weak_over_3dB']} | "
                             f"{s['weak_worst_dB']:.4g} |")
    lines.extend(['','## Reproduce from tools/FULL_WAVE','',
                 'The checkout supplies GHOST. For the rectangular plate use the '
                 '[Austin data preparation](AUSTIN.md).','',
                 '~~~bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4'])
    for file in files:
        rows = read(file)
        names = list(dict.fromkeys(r['name'] for r in rows))
        methods = list(dict.fromkeys(r['method'] for r in rows if r['method']!='reference'))
        lines.append("for name in "+' '.join(names)+"; do")
        if any(r['method']=='reference' for r in rows):
            lines.append('  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.rim_cases "$name" reference || exit')
        if methods:
            lines.append('  for m in '+' '.join(methods)+'; do python -m checks.rim_cases "$name" "$m" || exit; done')
        lines.append('done >'+file)
    if plate:
        lines.extend(['for value in false true; do',
                      '  python -m checks.austin IIB --options \'{"fin_refine":\'"$value"\'}\' || exit','done >'+plate])
    lines.extend(['python -m checks.rim_report '+' '.join(files)+(' --plate '+plate if plate else ''),'~~~',''])
    Path('results/RIMS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    p.add_argument('--plate')
    write(**vars(p.parse_args()))
