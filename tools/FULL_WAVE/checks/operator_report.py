"""Compare dense sweep strategies and report the errors against the series separately."""
from argparse import ArgumentParser
import csv
from pathlib import Path
import numpy as np

from .band_models import series
from .operator_trials import METHODS
from .rocket_report import read
from .spectrum import errors,physical,bodies


ROOT = Path('results')
DATA = ROOT/'operator_tests.jsonl'
MISSES = ROOT/'operator_misses.csv'


def source(r):
    cmd = f"python -m checks.operator_trials {r['name']} {r['method']}"
    for key in ('minimum','nodes','count','nfreq','threads','threshold'):
        cmd += f" --{key} {r[key]}"
    return cmd


def rescore(w,group,r):
    _,az,el,_ = physical(r['name'],r['count'])
    f = np.linspace(*r['limits'],r['nfreq'])
    value = np.load(r['path'],allow_pickle=False)
    controls = {'fresh':np.load(group['fresh']['path'],allow_pickle=False)}
    if r['exact'] is not None:
        y = (series(r['name'],f) if r['name']=='wall' else
             np.array([bodies.ball_field(.1,g) for g in f]))
        controls['series'] = np.broadcast_to(y[:,None]*np.array([1.,1.,0.,0.]),value.shape)
    for key,target in controls.items():
        raw = r if key=='fresh' else r['exact']
        e = errors(value,target,f,az,el)
        for k in ('main','zero','weak','peak_relative','worst_dB','weak_worst_dB','above_3dB','weak_over_3dB'):
            np.testing.assert_allclose(e[k],raw[k],atol=1.e-10,rtol=1.e-10)
        scale = abs(target).max(axis=(0,1,3),keepdims=True)
        a,b = abs(value)/scale,abs(target)/scale
        delta = 20.*np.log10(np.maximum(a,1.e-15)/np.maximum(b,1.e-15))
        for i,j,k,p in np.argwhere((abs(delta)>1.) & (b>=1.e-12)):
            ix = i,j,k,p
            w.writerow([r['name'],r['method'],key,f[k],az[i],el[j],('VV','HH','VH','HV')[p],
                        delta[ix],int(b[ix]<.01),abs(value[ix]-target[ix])])


def write(collect):
    rows = read(DATA)
    cpu,nthreads,system = next(iter({(r['cpu'],r['threads'],r['system']) for r in rows}))
    assert all((r['cpu'],r['threads'],r['system'])==(cpu,nthreads,system) for r in rows)
    bodies = list(dict.fromkeys(r['name'] for r in rows))
    assert all(r['threshold']==2.e-7 and r['case']=='operators' for r in rows)
    title = ['# Dense sweeps with reused operators and factors','',
        f'Linux x64 on {cpu}, {nthreads} native and BLAS workers per case. Each case runs '
        'in a new process. Brief low-priority geometry and tip checks and report generation '
        'shared the host during parts of the sweep. Time covers geometry preparation '
        'inside `solve`, remeshing, '
        'assembly, factors, field synthesis and runtime checks. MiB is process peak '
        'resident memory through scoring. The same mesh at the band’s upper end, the '
        'same survey quadrature and the same angular settings apply across methods. '
        'The frequency order can differ. No result here measures operator reuse on '
        'a changing mesh.','',
        'Varying is a translated PEC box with one displaced corner. Bistatic is the '
        'rotated cuboid illuminated from a fixed direction. Film uses two of its '
        'facets as a resistive sheet in a bistatic cut. Wide is a PEC sphere '
        'and wall has a scalar surface impedance. See the [model builder](../checks/spectrum.py) '
        'and [material data](../checks/band_models.py).','',
        '## Strategies','',
        '* **Fresh** builds a complete matrix and a new LU at every frequency.',
        '* **Matrix** stores six directly assembled operators near Chebyshev extrema. '
        'Interpolate fZ and divide by f. Independently reintegrate up to 18 complete '
        'rows per sector at every prediction. Reassemble if any row’s relative norm '
        'error exceeds 2e−7. Also apply these rows to every solved basis column. Scale '
        'the observed defect by the square root of the sector to sample size ratio '
        'and the reciprocal norm of the right-hand side. Rebuild when it exceeds 1e−6.',
        '* **Nearby** retains the last LU of each sector. Iterate x ← x + LU⁻¹(b − Zx) '
        'up to six times with an early stop on slow convergence. Require a full '
        'relative residual below 5e−9 or build another LU.',
        '* **Combined** applies nearby to the matrix method.',
        '* **Fields** uses the public field schedule with tolerance 2e−4. '
        'Independent frequencies and a lower-order interpolation check must pass.',
        '* **Joint** uses the field schedule and the eleven initial operators for '
        'matrix interpolation on later direct frequencies. It still integrates the '
        'sampled rows, but these field checks share an approximation with training. '
        'This is a limitation of joint.','',
        '## Same-mesh fields','',
        'Compare every polarization and angle to fresh. Through means within 40 dB of '
        'the largest reference amplitude per frequency. Weak excludes numerical zeros '
        'below 10⁻¹² times peak, for which the table gives maximum test magnitude in '
        'meters. ΔF includes phase. The [exception list](operator_misses.csv) includes '
        'all discrepancies above 1 dB outside numerical zeros. Speed divides fresh time '
        'by measured time, regardless of error.','',
        '| Model | Method | Currents | Frequencies solved | s | MiB | Speed | Through | ≤1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | Leak m | ΔF / peak |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    groups = {k:{r['method']:r for r in rows if r['name']==k} for k in bodies}
    if collect:
        with MISSES.open('w',newline='',encoding='ascii') as f:
            w = csv.writer(f,lineterminator='\n')
            w.writerow(['model','method','control','GHz','azimuth','elevation','channel','signed_dB','weak','error_m'])
            for r in rows:
                rescore(w,groups[r['name']],r)
    with MISSES.open(encoding='ascii') as f:
        records = list(csv.DictReader(f))
    budgets,rejections,timings,analytic,warnings = [],[],[],[],[]
    for name,group in groups.items():
        assert set(group)==set(METHODS)
        assert len({(q['dof'],q['nfreq'],q['count'],tuple(q['limits'])) for q in group.values()})==1
        reference = group['fresh']
        for method,r in group.items():
            def check(e,origin):
                for weak,col in ((0,'above_3dB'),(1,'weak_over_3dB')):
                    assert sum(v['model']==name and v['method']==method and v['control']==origin and
                            int(v['weak'])==weak and abs(float(v['signed_dB']))>3. for v in records)==e[col]
            check(r,'fresh')
            title.append(f"| {name} | {method} | {r['dof']:,} | {r['solved']}/{r['nfreq']} | "
                f"{r['elapsed']:.3f} | {r['peak_MiB']:.1f} | {reference['elapsed']/r['elapsed']:.2f}× | "
                f"{r['main']:,} | {r['pct_1dB']:.2f}% | {r['above_3dB']} | {r['worst_dB']:.4g} | "
                f"{r['weak']:,} | {r['weak_over_3dB']} | {r['weak_worst_dB']:.4g} | "
                f"{r['leak_m']:.3g} | {r['peak_relative']:.4g} |")
            if r['exact'] is not None:
                e = r['exact']
                check(e,'series')
                analytic.append(f"| {name} | {method} | {e['main']:,} | {e['pct_1dB']:.2f}% | "
                    f"{e['above_3dB']} | {e['worst_dB']:.5g} | {e['weak']:,} | {e['weak_over_3dB']} | "
                    f"{e['weak_worst_dB']:.5g} | {e['leak_m']:.3g} | {e['peak_relative']:.4g} |")
            t,rlog = r['profile'],r['checks']
            if rlog['stored']:
                rejections.append(f"| {name} | {method} | {rlog['stored']/1.e6:.2f} | "
                    f"{rlog['predicted']} | {rlog['rows']} | {rlog['matrix_reject']} | "
                    f"{rlog['current_reject']} | {rlog['max_row']:.3g} | {rlog['max_defect']:.3g} | "
                    f"{rlog['applications']} | {rlog['accepted']} | {rlog['rebuilds']} |")
            timings.append(f"| {name} | {method} | "+' | '.join(f"{t.get(k,0.):.3f}" for k in (
                'assembly','reduction','frequency_combination','frequency_check','factor','solve','reuse'))+
                f" | {r['residual']:.3g} |")
            for alert in r['alerts']:
                msg = f'* {name} — {alert}'
                if msg not in warnings:
                    warnings.append(msg)
        def passed(r,control):
            e = r[control] if control else r
            return e['peak_relative']<=1.e-4 and max(e['worst_dB'],e['weak_worst_dB'])<=.1
        passed_set = [r for r in group.values() if passed(r,None)]
        fast = min(passed_set,key=lambda r:r['elapsed'])
        compact = min(passed_set,key=lambda r:r['peak_MiB'])
        lo,hi = reference['limits']
        budgets.append(f"| {name} | {lo:g}–{hi:g} | {reference['count']} | {len(passed_set)} | "
                       f"{fast['method']} | {fast['elapsed']:.3f} | {compact['method']} | {compact['peak_MiB']:.1f} |")
    title += ['','## At comparable accuracy','',
        'Require no change over 0.1 dB outside numerical zeros, including weak samples, '
        'and maximum complex change over peak at most 1e−4, both against fresh.','',
        '| Model | GHz | Looks | Pass | Fastest | s | Lowest RSS | MiB |',
        '|:---|:---|---:|---:|:---|---:|:---|---:|',*budgets,
        '','## Against the sphere series','',
        'This comparison includes discretization error. The two cross channels should '
        'vanish. A good algebraic check does not bound this physical error.','',
        '| Model | Method | Through | Within 1 dB | >3 | Worst dB | Weak | Weak >3 | Weak dB | Cross m | ΔF / peak |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*analytic,
        '','## Work and rejections','',
        'Storage is the extra operator and anchor allocation, in decimal MB. '
        'Rows counts distinct physical rows reintegrated, summed over all predictions. '
        'Row and defect peaks include rejections. LU applications counts correction '
        'steps. Accept and rebuild count attempts, one per incident basis and sector, '
        'excluding the initial LU.','',
        '| Model | Method | MB | Predicted | Rows | Row rejects | Defect rejects | Row peak | Defect peak | LU applications | Accept | Rebuild |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*rejections,
        '','## Timers and maximum linear residual','',
        'Times in seconds. Reuse includes unsuccessful iterations. Sample checks include '
        'reintegrating rows and applying them to computed columns. The residual column '
        'checks the matrix actually used for the solve.','',
        '| Model | Method | Assembly | Reduction | Combination | Checks | Factor | Solve | Reuse | Residual |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|',*timings,
        '','## Alerts','',*(warnings or ['None.']),
        '','## Reproduce in tools/FULL_WAVE','',
        'Run fresh first for every model. Generate tables from the retained records '
        'by omitting `--collect` from the last command.','',
        '~~~bash',f'export OPENBLAS_NUM_THREADS={nthreads} OMP_NUM_THREADS={nthreads} MKL_NUM_THREADS={nthreads}',
        '(',*['  '+source(r)+' || exit' for r in rows],') >'+str(DATA),
        'python -m checks.operator_report --collect','~~~','']
    (ROOT/'OPERATOR.md').write_text('\n'.join(title),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--collect',action='store_true')
    write(p.parse_args().collect)
