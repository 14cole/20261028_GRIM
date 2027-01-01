"""Recheck the edge-element experiment and production tensor solver against common controls."""
from argparse import ArgumentParser
import csv
from pathlib import Path

import numpy as np

from .rocket_report import read
from .tensor_cases import compare,directions


ROOT = Path('results')
FEM = ROOT/'fem.jsonl'
FFT = ROOT/'fem_volume.jsonl'
MISSES = ROOT/'fem_misses.csv'


def label(row):
    return f"{row['name']}-{row['mapping']}-"+('M' if row['mono'] else 'B')


def tag(row,name):
    if row['case']=='tensor':
        return 'FFT-'+row['method']
    return f"L{row['level']}{'V' if row['rescale'] else ''}-{name}"


def solutions(r):
    if r['case']=='fem':
        yield from r['errors'].items()
    elif r['case']=='tensor':
        yield 'test',r


def key(r):
    return (label(r),r['ka'],r['rescale'] if 'rescale' in r else None)


def check(rows):
    references = {}
    with MISSES.open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['case','trial','ka','az_deg','el_deg','channel','weak','signed_dB','abs_error_m'])
        for r in rows:
            if r['case']=='refused':
                continue
            with np.load(r['path'],allow_pickle=False) as a:
                ref = a['reference']
                az,el,_ = directions(r['mono'])
                np.testing.assert_array_equal(a['az'],az)
                np.testing.assert_array_equal(a['el'],el)
                prior = references.setdefault((r['name'],r['ka'],r['mono']),ref)
                np.testing.assert_allclose(ref,prior,atol=2.e-13,rtol=2.e-12)
                for name,score in solutions(r):
                    x = a[name]
                    new = compare(x,ref,r['mono'])
                    for k in new:
                        if k!='misses':
                            np.testing.assert_allclose(new[k],score[k],atol=1.e-10)
                    for pt in new.get('misses',[]):
                        w.writerow([label(r),tag(r,name),r['ka'],pt['az'],pt['el'],pt['channel'],
                                    int(pt['weak']),pt['dB'],pt['delta_m']])


def commands(solver,rows):
    grouped = {}
    for r in rows:
        grouped.setdefault(key(r),[]).append(r)
    for group in grouped.values():
        r = group[0]
        s = f"python -m checks.{solver} {r['name']} {r['mapping']} --ka {r['ka']:g}"
        if r['mono']:
            s += ' --mono'
        s += f" --threads {r['threads']}"
        if 'rescale' in r:
            if r['rescale']:
                s += ' --rescale'
            s += ' --levels '+' '.join(str(x['level']) for x in group)
        else:
            s += f" --tag {r['tag']} --subdivision {r['subdivision']} --methods "
            s += ' '.join(x['method'] for x in group)
        yield '  '+s+' || exit'


def write(collect):
    first,second = read(FEM),read(FFT)
    rows = first+second
    cpu, = {r['cpu'] for r in rows}
    assert all(r['system']=='linux' and r['threads']==4 for r in rows)
    if collect:
        check(rows)
    counts = {}
    with MISSES.open(encoding='ascii') as f:
        for row in csv.DictReader(f):
            k = row['case'],row['trial']
            n = counts.setdefault(k,[0,0,0])
            n[0] += not int(row['weak'])
            n[1+int(row['weak'])] += (abs(float(row['signed_dB']))>3.)
    lines = ['# Tetrahedral fields with an exterior boundary integral','',
        f'Linux x64 on {cpu}. Four-core quota with four native and BLAS workers. '
        'Brief lower-priority unit tests, a small assembly experiment and report '
        'generation shared the host during parts of the benchmarks. '
        'Compare the [tetrahedral driver](../checks/edge_fem.py) and the released FFT '
        'volume solver on the [same spatial tensor laws](TENSORS.md), spherical '
        'radius 0.1 m and center (0.037, −0.083, 0.024) m. Integrate a separate pair '
        'of radial equations to order 22 in the virtual sphere. The coordinate maps '
        'are the identity on its boundary. Each approach discretizes its own geometry '
        'so these differences include geometry errors.','',
        '**B** is a fixed transmitter at azimuth 23° and elevation 17°, 168 receivers '
        'and all four channels at ka = 1.32. **M** is a four-direction monostatic '
        'test at ka = 1.71. The contrast profile changes mapping and size between '
        'them. Smooth air has spatially varying tensors in physical coordinates but '
        'zero external scattering. Unmapped air is uniform.','',
        'Level L starts with projected icosahedral refinements and the corresponding '
        'tetrahedral volume. Suffix V rescales that polyhedron to the exact spherical '
        'volume. Trace excites and reads surface currents using total fields. '
        'Volume reads the same solution with a polarization integral. Scattered uses '
        'the material contrast as the source and reads boundary currents. Polarization '
        'uses the contrast source and the induced volume polarization. Suffix R '
        'adds one third of the difference from the preceding level, a test of '
        'second-order extrapolation. FFT grid labels indicate requested cells across '
        'the diameter, or a public accuracy setting.','',
        'Each timed FEM run includes mesh generation, local and surface matrices, '
        'interior condensation, factors, solves for both sources, the residual on '
        'all original unknowns and all four field recoveries. A single recovery '
        'could cost less. Charge both levels for R. The FFT time covers the public '
        'call including its own extrapolation where applicable. MiB is process peak '
        'RSS including the common control and preceding levels in each process. '
        'Exclude reference computation time, disks for test output and error '
        'scoring from the solver timings.','',
        '## Fastest measured at shared thresholds','',
        'Band requires every nonzero channel through 40 dB below the joint control '
        'peak within 3 dB and at least 99% within 1 dB. All adds a 3 dB limit for '
        'weaker channels. The third column tests a maximum complex error over peak '
        'of 1%. A dash means no qualifying calculation. These are retrospective '
        'comparisons across all tested variants.','',
        '| Problem | Solver | Band | All | Complex |',
        '|:---|:---|:---|:---|:---|']
    wall = {(key(r),r['level']):r['wall_s'] for r in first}
    def cost(r,name):
        return r['wall_s']+(wall[key(r),r['level']-1] if name.endswith('_R') else 0.)
    for topic in dict.fromkeys(label(r) for r in rows if r['name']!='air'):
        for solver,data in [('FEM',first),('FFT',second)]:
            def best(condition):
                choices = [(cost(r,name),tag(r,name),r['peak_MiB']) for r in data
                           if label(r)==topic for name,s in solutions(r) if condition(s)]
                if not choices:
                    return '–'
                t,variant,peak = min(choices)
                return f'{variant} ({t:.3f} s, {peak:.1f} MiB)'
            def band(s):
                return not s['over_3dB'] and s['pct_1dB']>=99.
            all_ok = best(lambda s:band(s) and not s['weak_over_3dB'])
            small = best(lambda s:s['all_complex_peak']<=.01)
            lines.append(f"| {topic} | {solver} | {best(band)} | {all_ok} | {small} |")
    lines += ['','## Finite-element sizes and profile','',
        'The dense factor acts on twice the number of boundary edges. DOF counts '
        'all tetrahedral edges plus one exterior electric current per boundary '
        'edge. Fill is the nonzero count from the sparse interior LU. The last '
        'column is the norm of the full residual relative to the incident surface '
        'excitation, maximized over all right-hand sides. Times are seconds.','',
        '| Problem | Level | Tets | DOF | Boundary | Fill | Local | Exterior | Condense | Dense LU and waves | Solve and check | Volume fields | Total | MiB | Residual |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in first:
        d = r['details']
        times = ' | '.join(f"{d[k+'_s']:.3f}" for k in ('interior','boundary','condense','factor','solve','volume_fields'))
        lines.append(f"| {label(r)} | {tag(r,'').rstrip('-')} | {d['tets']:,} | {d['dof']:,} | {d['boundary']:,} | "
                     f"{d['fill']:,} | {times} | {r['wall_s']:.3f} | {r['peak_MiB']:.1f} | {d['residual']:.4g} |")
    lines += ['','## Error by field recovery','',
        'Each co-polar and cross-polar sample counts independently. Magnitudes '
        'at or below 10⁻¹² of peak count as zeros, with absolute leakage in meters. '
        'ΔF is the maximum complex error divided by peak including zeros. '
        'For transparent controls the full field goes in the leakage column. '
        'See [all errors above 1 dB](fem_misses.csv) outside numerical zeros.','',
        '| Problem | Method | DOF | s | MiB | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | Zeros | Leakage m | ΔF / peak |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    remarks = []
    for r in rows:
        if r['case']=='refused':
            remarks.append(f"* {label(r)} FFT-{r['method']} refused after {r['seconds']:.3f} s, "
                           f"{r['peak_MiB']:.1f} MiB. {r['reason']}")
            continue
        if r['case']=='tensor':
            remarks.extend([f"* {label(r)} FFT-{r['method']} — {s}" for s in r['details']['alerts']])
        for name,s in solutions(r):
            if 'peak_m' in s:
                assert counts.get((label(r),tag(r,name)),[0,0,0])==[
                    s['above_floor']-round(s['pct_1dB']*s['above_floor']/100.),s['over_3dB'],s['weak_over_3dB']]
                summary = (f"{s['above_floor']} | {s['pct_1dB']:.2f}% | {s['over_3dB']} | "
                           f"{s['worst_dB']:.4g} | {s['looks']-s['above_floor']} | "
                           f"{s['weak_over_3dB']} | {s['weak_worst_dB']:.4g}")
                relative = f"{s['all_complex_peak']:.4g}"
            else:
                summary,relative = '– | – | – | – | – | – | –','–'
            lines.append(f"| {label(r)} | {tag(r,name)} | {r['details']['dof']:,} | "
                         f"{cost(r,name):.3f} | {r['peak_MiB']:.1f} | {summary} | {s['zeros']} | "
                         f"{s['max_leakage_m']:.4g} | {relative} |")
    lines += ['','## FFT alerts and refusals','',*(remarks or ['None.']),
              '','## Reproduce in tools/FULL_WAVE','',
              'Retain the scratch grids until the first report pass. Omit `--collect` '
              'to rebuild using the archived metrics and exception records.','',
              '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
              '(',*commands('fem_cases',first),') >'+str(FEM),
              '(',*commands('tensor_cases',second),') >'+str(FFT),
              'python -m checks.fem_report --collect','~~~','']
    (ROOT/'FEM.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    write(p.parse_args().collect)
