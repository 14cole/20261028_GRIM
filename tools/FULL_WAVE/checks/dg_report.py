"""Independent check of Galerkin seam fluxes, conditioning and all field errors."""
from argparse import ArgumentParser
from pathlib import Path
import csv
import numpy as np

from .dg_cases import AZ,THETA,assess
from .rocket_report import read


ROOT = Path('results')
DATA = ROOT/'dg_disk.jsonl'
MISSES = ROOT/'dg_misses.csv'
METRICS = ROOT/'dg_details.csv'


def label(r):
    if r['case']=='ghost':
        return r['name']+'-G24'
    suffix = f"-{r['penalty']:g}" if r['seam'] else ''
    return f"{r['name']}-{r['method']}-{r['n']}{suffix}"


def errors(r):
    if r['case']=='ghost':
        with np.load(r['path'],allow_pickle=False) as f:
            return f['old'],f['field'],[0.],THETA
    with np.load(f"scratch/dg-{r['name']}-ref.npz",allow_pickle=False) as f:
        ref = np.tile(f['field'],(len(AZ),1))
    return np.load(r['path'],allow_pickle=False),ref,np.repeat(AZ,len(THETA)),np.tile(THETA,len(AZ))


def report(rows):
    with MISSES.open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['run','az_deg','theta_deg','channel','weaker','signed_dB','absolute_error_m'])
        for r in rows:
            x,y,az,theta = errors(r)
            e = assess(x,y)
            for k in ('zero_m','zeros','worst_dB','weak_worst_dB','relative_complex_peak','over_3dB'):
                np.testing.assert_allclose(e[k],r[k],atol=1.e-11)
            peak = abs(y).max()
            ratio = 20*np.log10(np.maximum(abs(x[:,:2])/peak,1.e-15)/np.maximum(abs(y)/peak,1.e-15))
            mask = (abs(y)>peak*1.e-12)&(abs(ratio)>1.)
            for i,j in np.argwhere(mask):
                w.writerow([label(r),az[i] if len(az)>1 else az[0],theta[i],('VV','HH')[j],
                            int(abs(y[i,j])<peak*.01),ratio[i,j],abs(x[i,j]-y[i,j])])


def wall(r):
    return r.get('wall_s',r['seconds'])


def metrics(rows):
    columns = ['condition_1','residual','relative_jump','integrated_charge','corrected_charge','triangles',
               'dof','seam','mesh_s','fill_s','solve_s','wall_s','peak_MiB','cross_m','reciprocity_m',
               'zeros','zero_m','above_floor','pct_1dB','over_3dB','worst_dB','weak_over_3dB','weak_worst_dB',
               'relative_complex_peak']
    with METRICS.open('w',encoding='ascii',newline='') as fp:
        w = csv.writer(fp,lineterminator='\n')
        w.writerow(['run']+columns)
        for r in rows:
            w.writerow([label(r),*[wall(r) if k=='wall_s' else r.get(k,'') for k in columns]])


def write(collect):
    rows = read(DATA)
    assert len({label(r) for r in rows})==len(rows)
    cpu, = {r['cpu'] for r in rows}
    groups = {}
    for r in rows:
        assert r['system']=='linux' and r['ghz']==1.7
        if r['case']=='disk':
            assert r['other']==r['n']+1
            groups.setdefault((r['name'],r['method'],r['n']),[]).append(r)
    if collect:
        report(rows)
    metrics(rows)
    with MISSES.open(encoding='ascii') as f:
        miss = list(csv.DictReader(f))
    lines = ['# Two nonmatching halves of a circular sheet','',
        f"Linux x64 on {cpu}, four-core quota. GHOST uses one thread. "
        f"The 3-D process uses {next(r['threads'] for r in rows if r['case']=='disk')} native "
        'and BLAS workers. Some runs shared the host with brief, low-priority '
        'comparator meshing and report generation. Consider a 96 mm radius disk in '
        'the xy plane at 1.7 GHz. '
        'The electric surface resistance is zero for PEC and the sheet impedance is '
        '85 + 15j ohms for sheet. Use 91 polar angles from the positive z axis, 0° '
        'to 90° inclusive. Compare each co-polar return at azimuths 0°, 31° and 90° '
        'to GHOST 48. Independently compare GHOST 24 against GHOST 48. '
        'The round-body control is independent of the 3-D discretization.','',
        'Generate separate graded radial meshes with n and n+1 subdivisions. '
        'They cover the same straight seam with different intervals. Only conform '
        'splits them at the union of the endpoints and uses ordinary shared fluxes. '
        'Slit suppresses current through the seam. Broken adds two outward trace '
        'spaces with a real jump penalty. Central also lifts the mean numerical flux '
        'into both scalar-potential divergences. The last number after n in a '
        'nonmatching label is the dimensionless penalty in the impedance-normalized '
        'matrix. See the [trial functions and integrals](../checks/discontinuous.py).','',
        '## Common accuracy','',
        'Band requires at least 99% of samples through −40 dB from the joint control '
        'peak within 1 dB and all of them within 3 dB. All also limits weaker samples '
        'to 3 dB, excluding control magnitudes at or below 10⁻¹² times peak. '
        'The third threshold requires only the 3 dB limit through the floor. '
        'Search every sampled level and penalty. A dash means none passed.','',
        '| Law | Closure | Band | All | 3 dB |',
        '|:---|:---|:---|:---|:---|']
    for law in dict.fromkeys(r['name'] for r in rows):
        for method in ('conform','slit','broken','central'):
            selection = [r for r in rows if r['name']==law and r.get('method')==method]
            def show(a,b):
                passed = [r for r in selection if r['pct_1dB']>=a and not r['over_3dB']
                          and (not b or not r['weak_over_3dB'])]
                if not passed:
                    return '–'
                trial = min(passed,key=wall)
                return f"{label(trial)} ({wall(trial):.3f} s, {trial['peak_MiB']:.1f} MiB)"
            lines.append(f"| {law} | {method} | {show(99,False)} | {show(99,True)} | {show(0,False)} |")
    lines += ['','## All runs','',
        'Use one process per mesh and closure. Assemble once per group of penalties. '
        'Time is mesh plus shared assembly plus the individual solve including condition '
        'estimation and far field. GHOST time includes both resolutions. MiB is process '
        'peak resident memory through that row and may include earlier penalties. '
        'ΔF is maximum complex co-polar difference divided by peak. Zero m gives '
        'maximum absolute co-polar leakage at the excluded zeros. The cross channels '
        'vanish by symmetry of the physical disk. See [all differences over 1 dB](dg_misses.csv) '
        'outside zeros and [per-stage metrics](dg_details.csv).','',
        '| Run | Currents | s | MiB | Through | ≤1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | ΔF / peak | Zero m | Cross m |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    jumps = []
    for r in rows:
        hits = [m for m in miss if m['run']==label(r) and abs(float(m['signed_dB']))>3.]
        assert len(hits)==r['over_3dB']+r['weak_over_3dB']
        cross = f"{r['cross_m']:.3g}" if 'cross_m' in r else '–'
        lines.append(f"| {label(r)} | {r.get('dof','–')} | {wall(r):.3f} | {r['peak_MiB']:.1f} | "
            f"{r['above_floor']} | {r['pct_1dB']:.2f}% | {r['over_3dB']} | {r['worst_dB']:.4g} | "
            f"{r['looks']-r['above_floor']} | {r['weak_over_3dB']} | {r['weak_worst_dB']:.4g} | "
            f"{r['relative_complex_peak']:.4g} | {r['zero_m']:.3g} | {cross} |")
        if r.get('seam'):
            charge = r['corrected_charge'] if r['method']=='central' else r['integrated_charge']
            jumps.append(f"| {label(r)} | {r['seam']} | {r['relative_jump']:.4g} | {charge:.4g} | "
                         f"{r['condition_1']:.4g} | {r['residual']:.4g} | {r['reciprocity_m']:.3g} |")
    lines += ['','## Seam diagnostics','',
        'Use the L² norm of the outward jump over the combined norm of the two '
        'traces, summing squared norms over all excitations. Charge is the norm '
        'of global integrated divergence divided by the norm of the individual '
        'element integrals before lifting. For central use the lifted divergence '
        'in the numerator. Report an estimate of the matrix 1-norm condition '
        'number, the maximum relative residual for active columns and absolute '
        'cross-channel reciprocity error. A physically insulating slit and an '
        'exact common refinement have no broken degrees of freedom.','',
        '| Run | Seam unknowns | Jump | Charge | Condition | Residual | Reciprocity m |',
        '|:---|---:|---:|---:|---:|---:|---:|',*jumps,
        '','## Repeat in tools/FULL_WAVE','',
        'Run in the GRIM checkout. Omit `--collect` to use retained error records.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4','(']
    for law in dict.fromkeys(r['name'] for r in rows):
        lines.append(f"  OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 python -m checks.dg_cases {law} ghost --threads 1 || exit")
        for (kind,method,n),data in groups.items():
            if law==kind:
                penalty = ' '.join(str(r['penalty']) for r in data)
                lines.append(f"  python -m checks.dg_cases {law} {method} --n {n} --penalties {penalty} || exit")
    lines += [') >'+str(DATA),'python -m checks.dg_report --collect','~~~','']
    (ROOT/'DG.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    write(p.parse_args().collect)
