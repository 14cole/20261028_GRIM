"""Resolve the large disagreement at one folded-sheet bistatic look."""
from argparse import ArgumentParser
import csv
import json

import numpy as np

from .bem_report import read,restore,ROOT,SHAPE,POLS,MODES,scan
from .bem_shapes import AZ,EL,GHZ,shape
from .fold_grid import area,surface
from .metrics import score


BEM = 'bem 16/rim/6'
PUBLIC = 'fine'
OTHER = 'fw 24/rim/1'


def source():
    old = read()
    samples = restore(old)
    labels = ['bem-2-6','bem-3-6','standard','fine']
    data = {j:old['fold',j] for j in labels}
    values = {j:samples['fold',j] for j in labels}
    commands = []
    for method in ('bem','fw'):
        path = ROOT/f'fold_{method}.jsonl'
        rows = [json.loads(line) for line in path.open(encoding='utf8')]
        commands.append(f"nice -n 19 python -m checks.fold_grid {method} "+
                        ' '.join(r['job'] for r in rows)+f" >{path}")
        for r in rows:
            name = method+' '+r['job']
            assert r['case']=='fold_grid' and r['program']==method and name not in data
            assert r['ghz']==GHZ and r['threads']==1
            assert r['job']==f"{r['n']}/{r['law']}/{r['order']}"
            if method=='bem':
                assert r['bempp']=='0.4.2' and r['far_error']<1.e-8
            n = r['n']
            assert 6*n*n==r['faces'] and 9*n*n-4*n==r['unknowns']
            t = surface(n,r['law'])
            metrics = area(t)
            for key,y in metrics.items():
                np.testing.assert_allclose(r[key],y,rtol=1.e-12,atol=1.e-16)
            np.testing.assert_allclose(metrics['area_m2'],area(shape('fold'))['area_m2'],rtol=1.e-13)
            data[name] = r
            x = values[name] = np.ascontiguousarray(r['values'],float).view(complex)
            assert x.shape==SHAPE and np.isfinite(x).all()
            np.testing.assert_allclose(x[0,0],x[1,0],rtol=5.e-10,atol=1.e-13)
    assert len({(r['cpu'],r['system']) for r in data.values()})==1
    # The new construction has a different order, including cyclic
    # vertex permutations. Check actual oriented triangles. Integration
    # error on the transformed singular quadrature can depend on the
    # order. Measure this effect separately.
    def oriented(t):
        rounded = np.rint(t*1.e12).astype(np.int64)
        def canonical(q):
            tri = list(map(tuple,q))
            return min(tri[i:]+tri[:i] for i in range(3))
        return sorted(canonical(q) for q in rounded)
    assert oriented(surface(8,'uniform'))==oriented(shape('fold',3))
    repeat = score(values['bem 8/uniform/4'],samples['fold','bem-3-4'])
    np.testing.assert_allclose(values['fw 8/uniform/1'],samples['fold','fw-3-high'],
                               rtol=5.e-9,atol=1.e-13)
    return data,values,commands,repeat


def heading(item):
    return (f"| {item} | Band | ≤1 dB | >3 dB | Worst dB | Weak | Weak >3 | Weak dB | ΔF |",
            '|:---|---:|---:|---:|---:|---:|---:|---:|---:|')


def line(name,x,y):
    s = score(x,y)
    return (f"| {name} | {s['above_floor']} | {s['pct_1dB']:.3f}% | {s['over_3dB']} | "
            f"{s['worst_dB']:.5g} | {s['looks']-s['above_floor']} | {s['weak_over_3dB']} | "
            f"{s['weak_worst_dB']:.5g} | {s['relative_complex_peak']:.4g} |")


def save(values):
    with (ROOT/'fold_changes.csv').open('w',encoding='utf8',newline='') as out:
        w = csv.writer(out,lineterminator='\n')
        w.writerow(['test','control','cut','az_deg','el_deg','pol','signed_dB','weak',
                    'phase_deg','abs_error_m','test_real_m','test_imag_m','ref_real_m','ref_imag_m'])
        for ref in (BEM,OTHER):
            for name,data in values.items():
                if name==ref:
                    continue
                for cut,(x,y) in enumerate(zip(data,values[ref])):
                    scale = abs(y).max()
                    delta = 20*np.log10(np.maximum(abs(x),scale*1.e-15)/np.maximum(abs(y),scale*1.e-15))
                    phase = np.angle(x*y.conj(),deg=True)
                    for i,j in np.argwhere(abs(delta)>1.):
                        a,b = x[i,j],y[i,j]
                        w.writerow([name,ref,*scan(cut,i),POLS[j],delta[i,j],int(abs(b)<.01*scale),
                                    phase[i,j],abs(a-b),a.real,a.imag,b.real,b.imag])


def main():
    data,values,commands,repeat = source()
    save(values)
    old = 'bem-3-6'
    a = score(values[PUBLIC][1],values[old][1])
    flat = int(a['index'])
    ray,pol = divmod(flat,4)
    _,az,el = scan(1,ray)
    text = ['# A folded PEC sheet and a bistatic minimum','',
            f'At {GHZ:g} GHz the fine public sweep differed from the '
            f'[Bempp-cl control](BEMPP.md) by {a["worst_dB"]:.5g} dB at {az}° azimuth, {el}° '
            f'elevation, {POLS[pol]}. The transmitter is fixed at {AZ[0]:g}°, {EL[0]:g}°. '
            'Compare a sequence of independent meshes on exactly the same three parallelograms '
            'before assigning this change to either program.','',
            'Use n divisions in both directions of each parallelogram. The names are '
            'program, n, spacing and quadrature. The uniform mesh with n = 8 repeats '
            'the three red splits of the original experiment, to roundoff and a permutation. '
            'For rim spacing move points toward the four free boundaries. Map a normalized '
            'distance u from a free edge to 0.18u + 0.82u². In the transverse direction use '
            'half the width on either side. Along the strip use the length of the end panel '
            'on each end and leave the middle panel uniform. Retain every crease. '
            'Aspect is maximum longest side divided by altitude.','',
            'Bempp-cl uses regular degree 4 or 6 and singular order one greater. '
            'The separate FULL_WAVE calculation here uses the high quadrature option '
            'on these fixed triangles. Every solve uses the electric equation in double '
            'precision, without impedance, on a zero-thickness sheet. The original '
             'standard and fine public calculations use the automatic meshes.','',
             'Check the oriented triangle sets of the two uniform n = 8 constructions '
             'on a picometer grid. Even with matching sets, the order, coordinates at '
             'roundoff and number of workers differ. At degree four the two Bempp '
             f'calculations changed by {repeat["relative_complex_peak"]:.5g} of peak '
             f'in the complex field, {repeat["worst_dB"]:.5g} dB worst through the '
             f'floor and {repeat["weak_worst_dB"]:.5g} dB below it across both cuts.','',
            '## Follow the original direction','',
            'Show the signed change relative to each of the two finest graded calculations '
            'at the direction named above. The complex phase is referenced to the mesh origin. '
            'The two programs share a current space. Neither provides an exact field.','',
            '| Job | Currents | Aspect | Real mm | Imaginary mm | Magnitude mm | Phase ° | vs Bempp dB | vs FULL_WAVE dB |',
            '|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for key,r in data.items():
        x = values[key][1,ray,pol]
        aspect = f"{r['aspect']:.2f}" if 'aspect' in r else '–'
        db = [20*np.log10(abs(x/values[j][1,ray,pol])) for j in (BEM,OTHER)]
        text.append(f"| {key} | {r['unknowns']:,} | {aspect} | {x.real*1000:.6g} | "
                    f"{x.imag*1000:.6g} | {abs(x)*1000:.6g} | {np.angle(x,deg=True):.5g} | "
                    f"{db[0]:.5g} | {db[1]:.5g} |")
    text += ['','## All channels','',
             'Use each cut’s reference peak across all four channels. Band reaches −40 dB '
             'from peak. Report the largest absolute dB change there and in weaker returns. '
             'ΔF is maximum complex difference divided by that peak. '
             'See [every change over 1 dB](fold_changes.csv) against each finer calculation. '
             'The JSON lines include all new complex values.']
    for ref in (BEM,OTHER):
        for cut,mode in enumerate(MODES):
            text += ['',f'### {mode} against {ref}','',*heading('Job')]
            for key,x in values.items():
                if key!=ref:
                    text.append(line(key,x[cut],values[ref][cut]))
    text += ['','## Independent integrations on the same graded triangles','',
             'For each job here use the same n and spacing in both programs. '
             'Combine both cuts for this additional check against Bempp-cl.','',
             *heading('Bempp job')]
    for name,r in data.items():
        if r.get('program')=='bem':
            ref = f"fw {r['n']}/{r['law']}/1"
            text.append(line(name,values[ref],values[name]))
    text += ['','## Cost and internal tests','',
             f"Linux x64 on {data[BEM]['cpu']}, four-core quota. One worker per program, "
             'one low-priority process per program alongside other work. Peak RSS is '
             'cumulative within a process. Times include building the fixed mesh, integration, '
             'solution and the two complete cuts. Early calls include compilation. '
             'Reciprocity and direct bistatic radiation discrepancies are relative to '
             'the corresponding peak. See [the initial trials](BEMPP.md) for their timings.','',
             '| Job | Wall s | CPU s | MiB | Residual | Reciprocity | Direct |',
             '|:---|---:|---:|---:|---:|---:|---:|']
    for key,r in data.items():
        if 'job' in r:
            far = f"{r['far_error']:.5g}" if 'far_error' in r else '–'
            text.append(f"| {key} | {r['seconds']:.3f} | {r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | "
                        f"{r['residual']:.5g} | {r['reciprocity']:.5g} | {far} |")
    text += ['','## Repeat from tools/FULL_WAVE','',
             'The report alone uses the archived records and fields in [BEMPP](BEMPP.md). '
             'For fresh integrations follow the optional install in that report.','',
             '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
             'export PYTHONPATH=scratch/bemlib NUMBA_CACHE_DIR="$PWD/scratch/bemcache" NUMBA_NUM_THREADS=1',
             commands[0],'unset PYTHONPATH NUMBA_CACHE_DIR NUMBA_NUM_THREADS',commands[1],
             'python -m checks.fold_grid_report','~~~','']
    (ROOT/'FOLD_GRID.md').write_text('\n'.join(text),encoding='utf8')


def smoke(path):
    samples = restore(read())
    for line in path.open(encoding='utf8'):
        row = json.loads(line)
        if row['law']=='uniform' and row['program']=='fw':
            label = {4:'fw-2-high',8:'fw-3-high'}[row['n']]
            z = np.asarray(row['values'],float).view(complex)
            d = float(abs(z-samples['fold',label]).max())
            print(row['job'],'max difference in meters',d)
            np.testing.assert_allclose(z,samples['fold',label],rtol=5.e-9,atol=1.e-13)


if __name__=='__main__':
    from pathlib import Path
    p = ArgumentParser()
    p.add_argument('--smoke',type=Path)
    a = p.parse_args()
    if a.smoke:
        smoke(a.smoke)
    else:
        main()
