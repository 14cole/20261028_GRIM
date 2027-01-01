"""Audit every return on a user-ordered overlap against a separate control."""
from pathlib import Path
import csv

import numpy as np

from fullwave.files import CHANNELS
from .ordered_solids import AZ,EL,CASES,G,dimensions,solution
from .rocket_report import read
from .metrics import score


ROOT = Path('results')


def values(r):
    f = np.array(r['field']).view(complex)
    assert f.shape==(len(AZ)*len(EL),4) and np.isfinite(f).all()
    return f


def write():
    runs = read(ROOT/'ordered_solids.jsonl')
    fixed, = read(ROOT/'ordered_exact.jsonl')
    assert fixed['name']=='directional' and fixed['mode']=='standard' and fixed['case']=='ordered'
    legacy, = [r for r in runs if (r['name'],r['mode'])==('directional','standard')]
    assert legacy['case']=='refused'
    assert all(r['ghz']==G and r['threads']==1 and r['system']=='linux' for r in runs+[fixed])
    cpu, = {r['cpu'] for r in runs+[fixed]}
    ordered = {(r['name'],r['mode']):r for r in runs}
    ordered['directional','standard'] = fixed
    keys = ['split','metal','drilled','back','directional','sphere']
    assert len(runs)==len(ordered)==3*len(CASES)-1
    assert set(keys)==set(CASES)
    doc = ['# When different bulk materials overlap','',
        'At every point, retain the last named solid that contains it. Cut each '
        'intersection into shared faces. Check the occupied volume of each constituent '
        'by a separate rectangular cell count, or for the nested shells by differences '
        'of signed volumes of complete skins. Compare with [the input specification]'
        '(../checks/ordered_solids.py).','',
        '* Split places the absorbing resin over the right end of the magnetic host. '
        'Back reverses the order. Drilled cuts a square passage through both halves.',
        '* Metal passes a perfect conductor through a magnetic dielectric. The public '
        '[insert job](../examples/insert.json) specifies this case. Directional uses a '
        'dielectric with unequal principal values in place of the metal.',
        '* Sphere embeds a PEC core under two layers. Use the complex series for the '
        'smooth sphere and include the error of representing it with triangles. Report '
        'exact cross-channel zeros as leakage.','',
        'The rectangular controls enumerate all rectangular subvolumes from the original '
        'coordinates, then draw a single triangulated interface wherever neighboring '
        'subvolumes have different materials. They do not use the polygon cutting algorithm. '
        'Solve the control with a tighter double-precision surface setting, or a volume '
        'grid across the long side of the directional case. Both share the field solver. '
        'This is a mesh and geometry comparison, with no absolute accuracy guarantee.','',
        f'Linux x64 on {cpu}, one low-priority worker under a four-core quota with other simultaneous '
        f'jobs. Use {G:g} GHz at {len(AZ)} azimuths and {len(EL)} elevations in all four monostatic '
        'channels. Wall and CPU seconds cover one public solve. Peak MiB includes the interpreter. '
        'Report the maximum relative volume discrepancy with the geometric controls before '
        'remeshing. Residual is the final reported algebraic check. See the numerical differences '
        'below for field errors.','',
        '| Shape | Model | Currents | Wall s | CPU s | MiB | Volume | Residual | Alerts |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|']
    scores,refused = [],[]
    with (ROOT/'ordered_misses.csv').open('w',newline='',encoding='ascii') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow(['name','mode','az_deg','el_deg','channel','weak','signed_dB','abs_error_m','phase_deg'])
        for name in keys:
            expected = dimensions(name)
            if name=='sphere':
                y = np.full((len(AZ)*len(EL),2),solution())
            else:
                record = ordered[name,'control']
                y = values(record) if record['case']=='ordered' else None
            for mode in ('control','standard','fine'):
                if mode=='control' and name=='sphere':
                    continue
                r = ordered[name,mode]
                if r['case']=='refused':
                    refused.append(f"* {name} {mode} at {r['seconds']:.2f} s, {r['peak_MiB']:.1f} MiB. "
                                   f"{r['reason']}")
                    continue
                d = r['details']
                n = str(d['dof']) if 'coarser' not in d else f"{d['coarser']['dof']} + {d['dof']}"
                err = '—'
                if mode!='control':
                    v = d['solid_partition']['volume_m3']
                    assert set(v)==set(expected)
                    rel = max(abs(v[k]/volume-1.) for k,volume in expected.items())
                    assert rel<1.e-12
                    err = f'{rel:.3g}'
                doc.append(f"| {name} | {mode} | {n} | {r['wall']:.2f} | {r['cpu_s']:.2f} | "
                           f"{r['peak_MiB']:.1f} | {err} | {d['relative_residual']:.4g} | {len(d['alerts'])} |")
                if mode=='control':
                    continue
                if y is None:
                    scores.append(f"| {name} | {mode} | No control | — | — | — | — | — | — | — | — |")
                    continue
                z = values(r)
                leakage = '—'
                if name=='sphere':
                    leakage = f'{abs(z[:,2:]).max():.5g}'
                    z = z[:,:2]
                peak = abs(y).max()
                assert np.all(abs(y)>peak*1.e-12)
                metrics = score(z,y)
                db = 20*np.log10(np.maximum(abs(z)/peak,1.e-15)/(abs(y)/peak))
                for i,j in np.argwhere(abs(db)>1.):
                    w.writerow([name,mode,AZ[i//len(EL)],EL[i%len(EL)],CHANNELS[j],int(abs(y[i,j])<.01*peak),
                                db[i,j],abs(z[i,j]-y[i,j]),np.angle(z[i,j]*y[i,j].conjugate(),deg=True)])
                metrics.update(weak=y.size-metrics['above_floor'])
                scores.append((f'| {name} | {mode} | '+'{above_floor} | {pct_1dB:.4g}% | '
                               '{over_3dB} | {worst_dB:.5g} | {weak} | {weak_over_3dB} | '
                               '{weak_worst_dB:.5g} | {relative_complex_peak:.5g} | '+leakage+' |').format(**metrics))
    doc.extend(['','Through covers samples within 40 dB of the reference peak. Give every '
        'remaining nonzero sample in the weak group. [All discrepancies over 1 dB]'
        '(ordered_misses.csv) include the signed dB change and phase. The sphere has no '
        'nonzero weak channels. The control solves for the boxes provide no independent '
        'error estimates of their own.','',
        '| Shape | Mesh | Through | ≤1 | >3 | Worst dB | Weak | >3 | Weak dB | Max ΔF / peak | Leakage m |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|',*scores,
        '','## Original refusal','',
        f"The first standard directional solve stopped after {legacy['seconds']:.2f} s and "
        f"{legacy['cpu_s']:.2f} CPU s at {legacy['peak_MiB']:.1f} MiB. "
        f"“{legacy['reason']}” The old volume rule chose different transverse sample "
        'densities on the two sides of a shared interface. [Integrating the clipped volume]'
        '(CELL_FLUX.md) admitted the same geometry. The first file retains that refusal and '
        '[the repeat](ordered_exact.jsonl) provides the new standard result.'])
    if refused:
        doc.extend(['','## Other refusals','',*refused])
    doc.extend(['','## Repeat','',
        'For the original surface results use the dense solver settings at 2fe335d. '
        'The sampled directional failure is available through the test driver. '
        'Use the current clipping code for the remaining directional runs.','',
        '~~~sh','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'python -m unittest checks.test_solids checks.test_cells',
        'for mode in standard control fine; do','  for name in '+' '.join(keys)+'; do',
        '    if test "$name:$mode" = sphere:control; then continue; fi',
        '    arg=""','    if test "$name:$mode" = directional:standard; then arg=--sampled; fi',
        '    nice -n 19 python -m checks.ordered_solids "$name" "$mode" $arg || exit',
        '  done','done >results/ordered_solids.jsonl',
        'nice -n 19 python -m checks.ordered_solids directional standard >results/ordered_exact.jsonl',
        'python -m checks.ordered_report','~~~',''])
    (ROOT/'ORDERED_SOLIDS.md').write_text('\n'.join(doc),encoding='utf8')


if __name__=='__main__':
    write()
