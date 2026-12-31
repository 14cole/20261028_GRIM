"""Tabulate weak-contrast numerical experiments and every exception."""
from argparse import ArgumentParser
from pathlib import Path
import csv
from .rocket_report import read
from .contrast import MATERIALS


def command(r):
    flux = r['case']=='contrast_flux'
    options = r if flux else r['options']
    args = ['python -m checks.contrast'+('_flux' if flux else ''),r['kind']]
    if not flux:
        args.extend([r['method'],'--quality',options['quality']])
    if r['mono']:
        args.append('--mono')
    if options['minimum'] is not None:
        args += ['--minimum',str(options['minimum'])]
    return ' '.join(args)+f" --threads {r['threads']} --material {r['material']} --scale {r['scale']:g} --ka {r['ka']:g}"


def write(files):
    data = [r for path in files for r in read(path)]
    assert len({r['cpu'] for r in data})==1
    lines = ['# Nearly transparent bodies','',
        f"Linux x64 on {data[0]['cpu']} under a four-core quota. Each row starts a fresh process. "
        'One-thread runs had lower priority alongside the Austin plate calculations. '
        'Compare CPU and wall time separately. Times exclude reference generation, scoring '
        'and archiving. Peak RSS includes those steps. All four complex channels use meters, '
        'with VV and HH first. Each run ID identifies its command below.','',
        '## Reference and grid','',
        'Ball uses an icosahedral refinement. Rings uses a surface of revolution represented '
        'by polygons. Both are centered at (0.037, −0.083, 0.024) m with a nominal radius of '
        '0.1 m. Include the shape error relative to the smooth sphere. Evaluate the analytic '
        '[electric and magnetic multipoles](../checks/tensor_reference.py) up to order 26 '
        'at the specified size and material. For box use a rotated solid measuring '
        '0.21 by 0.145 by 0.1 m at the same center. Joined and pair use two 0.1 m cubes '
        'with centers 0.1 m and 0.156 m apart respectively, before the same rotation. '
        'Only the left cube uses the named law. The right cube has e = −0.43 − 0.15j '
        'and m = 0.28 − 0.03j. Their control is the exact derivative of '
        'the field at zero contrast multiplied by the contrast, using the [Fourier transform '
        'of a cuboid](../checks/contrast.py). **The box comparison includes physical terms '
        'of second order and higher. It is only a limiting check.** Use the radius of '
        'the sphere as the length in ka for both.','',
        'Set εr = 1 + s e and μr = 1 + s m. Negative refers to the real increment in εr. '
        'The total real permittivity remains positive.','',
        '| Law | e | m |','|:---|:---|:---|']
    for name,(e,m) in MATERIALS.items():
        lines.append(f"| {name} | {e} | {m} |")
    lines.extend(['','M uses four monostatic directions at 11° elevation. B uses a transmitter '
        'at azimuth 23° and elevation 17° with the [168 receive directions](../checks/tensor_cases.py). '
        'Divide at 40 dB below each control peak. Report leakage in meters for mathematical '
        'zeros and reference amplitudes smaller than 1e−12 of peak. Complex error divided '
        'by peak includes those samples. The [exception list](contrast_misses.csv) gives '
        'signed magnitude changes over 1 dB, even below the floor.','',
        '## Timing and inputs','',
        'The flux experiment shares matrix setup and factors among five tests. Give wall '
        'and CPU time for the complete group. Its residual is the largest relative residual '
        'of the direct difference equation over its excitation columns. Individual field '
        'runs include the public mesh preparation, factors and observers. Record currents '
        'or volume unknowns and the requested minimum or default.','',
        '| ID | Shape | Cut | ka | Law | s | Method | Minimum | Unknowns | Threads | Wall s | CPU s | MiB |',
        '|---:|:---|:---|---:|:---|---:|:---|---:|---:|---:|---:|---:|---:|'])
    tests = []
    for i,r in enumerate(data,1):
        m = r.get('method','pilot')
        opts = r.get('options',r)
        size = r.get('dof',r.get('details',{}).get('dof',0))
        lines.append(f"| {i} | {r['kind']} | {'M' if r['mono'] else 'B'} | {r['ka']} | "
                     f"{r['material']} | {r['scale']:g} | {m} | {opts['minimum'] or 'default'} | "
                     f"{size:,} | {r['threads']} | {r.get('wall_s',r['seconds']):.3f} | "
                     f"{r.get('cpu_s',0.):.3f} | {r['peak_MiB']:.1f} |")
        if r['case']!='refused':
            tests.extend((i,k,v) for k,v in r.get('scores',{m:r}).items())
    lines.extend(['','## What was subtracted','',
        'Let A be the transmission matrix, A₀ the matrix on the same basis with air '
        'inside and outside, and b the incident tests. Total and raw use x = A⁻¹ b. '
        'Transparent and subtract use x − x₀ with x₀ = A₀⁻¹ b. Difference solves '
        'A Δx = (A₀ − A) x₀ directly. The exact exterior radiation of x₀ should be zero. '
        'The raw discrete solution can have an error nearly independent of the contrast. '
        'The difference of the numerical fields removes the shared error.','',
        'Flux uses incident edge integrals instead of x₀. Both applies that substitution '
        'to the adjoint receiving field too. [Pilot source](../checks/contrast_flux.py). '
        'The small pilot uses double precision, the original orientation and no symmetry '
        'reduction. The subtract prototype creates two full solves and forces the '
        'reference transmission equation even at zero contrast. Volume suffixes give '
        'the requested resolution across the longest span. Public calls use the delivered '
        'selection rules.','',
        '| ID | Method | Peak m | Main n | Within 1 dB | >3 | Worst dB | Weak n | Weak >3 | Weak worst dB | ΔF / peak | Zero leakage m |',
        '|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
    with Path('results/contrast_misses.csv').open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        keys = ['az','el','channel','weak','dB','delta_m']
        w.writerow(['id','method',*keys])
        for i,k,v in tests:
            lines.append(f"| {i} | {k} | {v['peak_m']:.4g} | {v['above_floor']} | {v['pct_1dB']:.3f}% | "
                         f"{v['over_3dB']} | {v['worst_dB']:.5g} | {v['looks']-v['above_floor']} | "
                         f"{v['weak_over_3dB']} | {v['weak_worst_dB']:.4g} | "
                         f"{v['all_complex_peak']:.4g} | {v['max_leakage_m']:.4g} |")
            assert sum(abs(q['dB'])>3 for q in v['misses'])==v['over_3dB']+v['weak_over_3dB']
            for q in v['misses']:
                w.writerow([i,k,*[q[x] for x in keys]])
    lines.extend(['','## Diagnostics','',
            '| Pilot | Relative edge interpolation error | Difference residual |','|---:|---:|---:|'])
    for i,r in enumerate(data,1):
        if r['case']=='contrast_flux':
            lines.append(f"| {i} | {r['flux_error']:.4g} | {r['residual']:.4g} |")
    lines.append('')
    current = [(i,r) for i,r in enumerate(data,1) if 'air_reference' in r.get('details',{})]
    if current:
        lines.extend(['### Corrected public solves','',
            'Divide the peak field to remove by the corrected peak. The residuals are '
            'independent matrix checks. Public flows use one mesh and two solves. '
            'The last joined, separated and two sphere examples in the holdout file '
            'were selected after fixing the method. Both volume and surface rows are '
            'included for those cases.','',
            '| ID | Material regions | Air peak / final peak | Reference residual | Physical residual |',
            '|---:|---:|---:|---:|---:|'])
        for i,r in current:
            d = r['details']['air_reference']
            lines.append(f"| {i} | {d['regions']} | {d['reference_over_peak']:.5g} | "
                         f"{d['reference_residual']:.4g} | {d['material_residual']:.4g} |")
        lines.append('')
    messages = {}
    for i,r in enumerate(data,1):
        for msg in ([r['reason']] if r['case']=='refused' else r.get('details',{}).get('alerts',[])):
            messages.setdefault(msg,[]).append(str(i))
    for msg,ids in messages.items():
        lines.append(f"* Runs {', '.join(ids)} — {msg}")
    lines.extend(['','## Repeat from tools/FULL_WAVE','',
        'Use the last command to regenerate the report and exception list from committed '
        'measurements. For an isolated timing comparison, schedule the jobs without '
        'other CPU load and use normal process priority.','',
        '~~~bash'])
    idx = 0
    for file in files:
        lines.append('(')
        threads = 0
        for r in read(file):
            idx += 1
            if threads!=r['threads']:
                threads = r['threads']
                lines.append(f'  export OPENBLAS_NUM_THREADS={threads} OMP_NUM_THREADS={threads} MKL_NUM_THREADS={threads}')
            lines.append('  '+command(r)+f' || exit  # {idx}')
        lines.append(') >'+file)
    lines += ['python -m checks.contrast_report '+' '.join(files),'~~~','']
    Path('results/CONTRAST.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    write(**vars(p.parse_args()))
