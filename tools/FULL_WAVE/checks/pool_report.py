"""Per-stage medians and field costs of the cyclic BLAS trials."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median
import csv
import numpy as np

from .rocket_report import read
from .compete_report import restore
from .rim_cases import THETA
from .metrics import score

ROOT = Path('results')


def block(d):
    return d['key']+'-'+d['tag']


def store(file,rows):
    with file.open('w',encoding='ascii',newline='') as out:
        w = csv.writer(out,lineterminator='\n')
        w.writerow(['label','theta']+[f'{c}_{q}_m' for c in ['VV','HH','VH','HV'] for q in ['real','imag']])
        for d in rows:
            x = np.load(d['save'],allow_pickle=False)
            assert x.shape==(len(THETA),4)
            for a,r in zip(THETA,x):
                w.writerow([block(d),a,*np.ascontiguousarray(r).view(float)])


def audit(file,rows):
    controls = restore()
    data = {}
    with file.open(encoding='ascii') as fp:
        reader = csv.reader(fp)
        next(reader)
        for key,t,*fields in reader:
            runs = data.setdefault(key,[])
            assert THETA[len(runs)]==float(t)
            runs.append([float(v) for v in fields])
    assert len(rows)==len(data)
    for d in rows:
        field = np.array(data[block(d)]).view(complex)
        z = controls[d['key'],'standard']
        assert field.shape==z.shape==(len(THETA),4)
        d['all_channels'] = float(abs(z-field).max()/abs(z).max())
        for tag,notes in (('reference',d),('standard',d['control'])):
            z = controls[d['key'],tag]
            q = score(field[:,:2],z[:,:2])
            for k in ('weak_over_3dB','over_3dB','worst_dB','weak_worst_dB','relative_complex_peak','pct_1dB'):
                np.testing.assert_allclose(notes[k],q[k],rtol=1.e-10,atol=1.e-12)


def write(files,collect):
    available = [r for f in files for r in read(f)]
    rows = [r for r in available if r['case']=='rotation']
    host, = {(r['cpu'],r['threads'],r['system']) for r in rows}
    csvpath = ROOT/'pool_fields.csv'
    if collect:
        store(csvpath,rows)
    audit(csvpath,rows)
    out = ['# Worker pools in the rotational solve','',
           f'{host[2].capitalize()} x64 on {host[0]}, four-core quota, {host[1]} BLAS and native threads. '
           'Each test starts a new process with the same 80-sided models and GHOST controls as '
           '[the independent comparison](COMPETE.md). Wall and CPU cover meshing and the solver. '
           'MiB is peak process RSS. Use 145 directions, both polarizations and the −40 dB joint '
           'co-polar reference floor. Weak samples have separate counts and maxima. '
           '[Computed complex fields](pool_fields.csv).','',
           '## Same mesh','',
           'The first two products of interest are the full residual on each Fourier mode and the '
           'interior continuation on that mode. Mixed uses NumPy for both, shared the same BLAS as '
           'SciPy LU. Independent NumPy and SciPy installations may load separate BLAS thread pools. '
           'These calls can compete for cores even in serial Python code. The trial changes only '
           'these products, keeping the complex double matrices and factorizations.','',
           'Report medians over both invocation orders. Factorization, substitution, residual '
           'and receive evaluation are elapsed stage times. The receive time includes the probe '
           'projection. Compare all four complex channels with the original standard mesh in COMPETE.','',
           '| Case | Method | Runs | Factor s | Solve s | Residual s | Receive s | Wall s | CPU s | Max MiB | Max ΔF / peak |',
           '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    group = {}
    for d in rows:
        if d['minimum'] is None:
            group.setdefault((d['key'],d['method']),[]).append(d)
    for (key,method),a in group.items():
        stages = ' | '.join(f"{median(r['details']['times'][k] for r in a):.3f}"
                            for k in ('factor','solve','residual','far_field'))
        out.append(f"| {key} | {method} | {len(a)} | {stages} | {median(r['wall_s'] for r in a):.3f} | "
                   f"{median(r['cpu_s'] for r in a):.3f} | {max(r['peak_MiB'] for r in a):.1f} | "
                   f"{max(r['all_channels'] for r in a):.3g} |")
    out += ['','Median wall time relative to shared products','']
    for key in sorted({k for k,method in group}):
        pair = [group.get((key,method)) for method in ('mixed','shared')]
        if all(pair):
            a,b = [median(r['wall_s'] for r in rows) for rows in pair]
            out.append(f"* {key} with mixed products took {a/b:.2f}× as long.")
    out += ['','## All trials including alternate mesh targets','',
            'Labels starting with min change only the area-based minimum in standard mode with '
            'shared products. The true number of currents depends on the frequency, number '
            'of rings and the surface law. Lowering the requested minimum can trigger the '
            'coarse mesh warning. The residual column is the largest relative modal solve '
            'residual. Cross is maximum cross-polar magnitude in meters.','',
            '| Label | Currents | Wall s | CPU s | MiB | Residual | Within 1 dB | >3 | Worst dB | Weak >3 | Weak dB | ΔF / peak | Cross m |',
            '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in rows:
        d = r['details']
        out.append(f"| {block(r)} | {d['dof']:,} | {r['wall_s']:.3f} | {r['cpu_s']:.3f} | "
                   f"{r['peak_MiB']:.1f} | {d['relative_residual']:.2g} | {r['pct_1dB']:.2f}% | "
                   f"{r['over_3dB']} | {r['worst_dB']:.4g} | {r['weak_over_3dB']} | "
                   f"{r['weak_worst_dB']:.4g} | {r['relative_complex_peak']:.4g} | {r['cross_m']:.3g} |")
    out += ['','## Alerts and refusals','']
    for r in available:
        if r['case']=='refused':
            out.append(f"* {block(r)} stopped after {r['seconds']:.2f} s at {r['peak_MiB']:.1f} MiB. {r['reason']}")
        elif r['details']['alerts']:
            out.append(f"* {block(r)} — "+' / '.join(r['details']['alerts']))
    out += ['','## Reproduce','',
            'Use the original controls from COMPETE. The restore command reads the archived arrays. '
            'Run in tools/FULL_WAVE with Bash. The last command only needs the committed data.','',
            '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4','python -m checks.restore_rings']
    for f in files:
        out.append('(')
        for r in read(f):
            arg = f" --minimum {r['minimum']}" if r['minimum'] is not None else ''
            out.append(f"  python -m checks.cyclic_pool {r['key']} {r['method']} {r['tag']}{arg} || exit")
        out.append(') >'+f)
    cmd = 'python -m checks.pool_report '+' '.join(files)
    out += [cmd+' --collect',cmd,'~~~','']
    (ROOT/'POOL.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='*',default=['results/pool.jsonl'])
    p.add_argument('--collect',action='store_true')
    write(**vars(p.parse_args()))
