"""Audit measured anisotropic examples with a known scattering response."""
from argparse import ArgumentParser
import csv
from pathlib import Path
import shlex
from .rocket_report import read


def write(files):
    data = [r for f in files for r in read(f)]
    ok = [r for r in data if r['case']=='tensor']
    assert all(r['threads']==r['options']['threads']==1 and r['cpu']==ok[0]['cpu'] for r in data)
    with open('results/tensor_misses.csv','w',newline='',encoding='ascii') as stream:
        w = csv.writer(stream,lineterminator='\n')
        w.writerow(['set','profile','map','ka','mode','method','azimuth','elevation',
                    'channel','test_minus_exact_dB','weak','abs_error_m'])
        for r in ok:
            if not r.get('peak_m'):
                continue
            misses = r['misses']
            assert sum(not d['weak'] for d in misses)==r['above_floor']-round(r['pct_1dB']*r['above_floor']/100)
            for flag,attr in [(False,'over_3dB'),(True,'weak_over_3dB')]:
                assert sum(d['weak']==flag and abs(d['dB'])>3 for d in misses)==r[attr]
            for d in misses:
                w.writerow([r['tag'],r['name'],r['mapping'],r['ka'],'mono' if r['mono'] else 'bi',
                           r['method'],d['az'],d['el'],d['channel'],d['dB'],int(d['weak']),d['delta_m']])
    methods = sorted(set((r['name'],r['ka'],r['mono']) for r in ok))
    lines = ['# Variable anisotropic media with known exterior fields','',
          f"Linux x64 on {ok[0]['cpu']}, four-core quota. One native worker and BLAS thread. "
          'Wall and CPU seconds cover the entire 3-D call. Process peak in MiB includes '
          'the small reference and earlier runs in each process. Low-priority error '
          'checks shared the host with other jobs. Timings include their influence.','',
          'Both ε and μ are spatially varying, full symmetric Cartesian tensors in '
          'the mapped cases. Use [the material generators](../checks/tensor_reference.py) '
          'and [the scattering experiment](../checks/tensor_cases.py). The physical '
          'sphere of radius 0.1 m is translated by (0.037, −0.083, 0.024) m. The '
          'analytic sphere and the faceted input differ slightly. The test includes '
          'that shape error. All transformations preserve the mathematical exterior '
          'solution. See [the radial equations](../METHOD.md#independent-tensor-controls).','',
          'A bistatic run (B) sends from azimuth 23° and elevation 17° to the '
          'Cartesian product of 24 azimuths separated by 15° and 7 elevations. '
          'Monostatic (M) uses four directions at elevation 11°. Each of the four '
          'channels counts independently. Each reference peak is shared across '
          'all directions and channels in that run. The weak column is below '
          '−40 dB. Values below 1e−12 of peak count as mathematical zeros with '
          'absolute leakage in meters. See [all nonzero changes over 1 dB](tensor_misses.csv).','',
          '## Control stability','',
          'Change the radial truncation from 14 to 22 orders and integration tolerance '
          'from 1e−9 to 1e−12. For the constant medium compare the spherical Bessel '
          'solution at the lower order to the integrated radial states at the higher one. '
          'Air is prescribed as exactly zero. Times include both reference calls. '
          'RSS is the peak of their containing process.','',
          '| Virtual profile | ka | GHz | Mode | Peak m | Max change m | Reference s | MiB |',
          '|:---|---:|---:|:---|---:|---:|---:|---:|']
    for name,ka,mono in methods:
        r = next(r for r in ok if (r['name'],r['ka'],r['mono'])==(name,ka,mono))
        lines.append(f"| {name} | {ka:g} | {r['ghz']:.7g} | {'M' if mono else 'B'} | {r.get('peak_m',0.):.6g} | "
                     f"{r['reference_change_m']:.4g} | {r['reference_seconds']:.3f} | {r['peak_MiB']:.1f} |")
    lines.extend(['','## Volume solver','',
          'A numerical grid label is the requested number of cells across the diameter. '
          'Standard and fine use the automatic pair of grids. Both direct solves count '
          'in the time. Extrapolation is attempted after checking the change. '
          'ΔF / peak includes the phase of the translated solution. Residual is the '
          'largest relative linear residual on the returned grid before extrapolation.','',
          '| Profile | Map | ka | Mode | Grid | DOF | Wall s | CPU s | MiB | Band | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak worst dB | Zeros | Leak m | ΔF / peak | Residual |',
          '|:---|:---|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for r in ok:
        d = r['details']
        if 'peak_m' in r:
            error = (f"{r['above_floor']} | {r['pct_1dB']:.2f}% | {r['over_3dB']} | {r['worst_dB']:.4g} | "
                     f"{r['looks']-r['above_floor']} | {r['weak_over_3dB']} | {r['weak_worst_dB']:.4g}")
            complex_score = f"{r['all_complex_peak']:.4g}"
        else:
            error,complex_score = '– | – | – | – | – | – | –','–'
        lines.append(f"| {r['name']} | {r['mapping']} | {r['ka']:g} | {'M' if r['mono'] else 'B'} | "
                     f"{r['method']} | {d['dof']:,} | {r['wall_s']:.2f} | {r['cpu_s']:.2f} | {r['peak_MiB']:.1f} | "
                     f"{error} | {r['zeros']} | {r['max_leakage_m']:.3g} | {complex_score} | {d['relative_residual']:.3g} |")
    lines.extend(['','## Results by selection','',
        'The series trials use ka = 1.32. The check set changes size and mapping '
        'and includes monostatic examples. It was run after fixing the grids. '
        'Mathematical zeros do not have a decibel error. For the two mapped-air '
        'calculations only the absolute leakage is meaningful.','',
        '| Set and grid | Above floor | >1 dB | >3 dB | Worst dB | Weak | Weak >3 dB | Weak worst dB | Zero count | Worst leakage m |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for tag,method in dict.fromkeys((r['tag'],r['method']) for r in ok):
        selected = [r for r in ok if r['tag']==tag and r['method']==method]
        nz = [r for r in selected if r.get('peak_m')]
        bad = sum(not m['weak'] for r in nz for m in r['misses'])
        lines.append(f"| {tag} {method} | {sum(r['above_floor'] for r in nz):,} | {bad} | "
                     f"{sum(r['over_3dB'] for r in nz)} | {max((r['worst_dB'] for r in nz),default=0.):.4g} | "
                     f"{sum(r['looks']-r['above_floor'] for r in nz)} | {sum(r['weak_over_3dB'] for r in nz)} | "
                     f"{max((r['weak_worst_dB'] for r in nz),default=0.):.4g} | "
                     f"{sum(r['zeros'] for r in selected):,} | {max(r['max_leakage_m'] for r in selected):.4g} |")
    lines.extend(['','## Refusals and warnings','',
          'Every explicit single-grid run carries an experimental warning. '
          'For each automatic solve, and each refused case, the list below gives '
          'the individual outcome. Other alerts for the explicit grids remain in the raw records.',''])
    for r in data:
        method = r['method']
        label = f"{r['name']} {r['mapping']} ka={r['ka']:g} {'M' if r['mono'] else 'B'} {method}"
        if r['case']=='refused':
            lines.append(f"* {label} refused at {r['seconds']:.2f} s, {r['peak_MiB']:.1f} MiB. {r['reason']}")
        elif not method.isnumeric():
            d = r['details']
            note = 'Applied extrapolation' if 'extrapolation_scale' in d else 'Direct grid'
            lines.append(f"* {label} — {note}. {'. '.join(d['alerts']) or 'No alert'}")
    lines.extend(['','## Reproduce from tools/FULL_WAVE','',
                  '~~~bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
                  'python -m unittest checks.test_tensor_reference'])
    for f in files:
        lines.append('(')
        groups = {}
        for r in read(f):
            key = tuple(r[k] for k in ('name','mapping','ka','subdivision','tag','mono'))
            groups.setdefault(key,[]).append(r['method'])
        for (name,kind,ka,sub,tag,mono),methods in groups.items():
            cmd = ['python','-m','checks.tensor_cases',name,kind,'--ka',str(ka),'--subdivision',str(sub),
                   '--tag',tag,'--methods',*methods]+(['--mono'] if mono else [])
            lines.append('  nice -n 12 '+shlex.join(cmd)+' || exit')
        lines.append(') >'+f)
    lines.extend(['python -m checks.tensor_report '+' '.join(files),'~~~',''])
    Path('results/TENSORS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    write(**vars(p.parse_args()))
