"""Re-evaluate the shape factors and all low-frequency ellipsoid fields."""
from argparse import ArgumentParser
import csv

import numpy as np

from .electrical_cells import result
from .ellipsoid import KA, MEDIA, PILOT, RESERVED, STUDY, target, compare
from .krylov_report import ROOT, read, field
from .radial_report import references


ORDER = ['slant','blade','tilted','long','ferrite','round']
SCALE = ['gradient','area','closest']


def legend(groups):
    text = ['| body | semiaxes / a | x,y,z deg | εᵣ principal | μᵣ principal | N₁,N₂,N₃ | integral error |',
            '|---|---|---|---|---|---|---:|']
    for name in groups:
        ratio,angle,e,m = MEDIA[name]
        _,d = target(name)
        dep = ', '.join(f"{x:.6g}" for x in d['dep'])
        text.append(f"| {name} | {ratio} | {angle} | {e} | {m} | {dep} | {d['integral_error']:.3g} |")
    return text


def label(v):
    second = f"{v['weak_worst_dB']:.5g}" if v['looks']>v['above_floor'] else '–'
    return f"{v['worst_dB']:.5g}/{second}"


def counts(v):
    return f"{v['over_3dB']}/{v['weak_over_3dB']}"


def verify(r,target):
    assert r['case']=='ellipsoid' and r['ka']==KA and not r['mono']
    assert r['subdivision']==3 and r['threads']==1 and r['system']=='linux'
    x = field(r)
    assert x.shape==target.shape==(168,4) and np.isfinite(x).all()
    s = compare(x,target,False)
    for k,v in r['score'].items():
        np.testing.assert_allclose(s[k],v,rtol=1.e-9,atol=1.e-10)
    return s


def write_misses(writer,name,n,method,score):
    for m in score['misses']:
        writer.writerow([name,n,method,m['az'],m['el'],m['channel'],int(m['weak']),m['dB'],m['delta_m']])


def fit(a,b,p,q):
    """First order in nominal cell width. Use exactly the solver acceptance rule."""
    delta = p/(q-p)*(b-a)
    accepted = abs(delta).max()<=.5*abs(b).max()
    return (b+delta if accepted else b),accepted


def run(scale):
    rows = read(ROOT/'ellipsoid_pilot.jsonl')
    expected = [(k,n,m) for n in (18,30) for k in STUDY for m in PILOT]
    if scale:
        rows += read(ROOT/'ellipsoid_scale.jsonl')
        expected += [(k,48,m) for k in ORDER for m in SCALE]
    assert [(r['kind'],r['n'],r['method']) for r in rows]==expected
    assert all(r['cpu']==rows[0]['cpu'] for r in rows)
    table = {key:field(r) for key,r in zip(expected,rows)}
    refs = {k:target(k) for k in STUDY}
    sphere = references()['solid',KA]
    err = abs(sphere-refs['round'][0]).max()/abs(sphere).max()
    assert err<1.e-13
    host = rows[0]
    text = [
        '# Tilted ellipsoids in the static limit','',
        'A translated triaxial body can couple both polarizations even at very '
        'low frequency. Rotate the dielectric and magnetic principal directions '
        'independently of one another and of the geometry. This removes the '
        'spherical symmetry of the [first comparison](INTERFACE.md).','',
        '## Independent limit','',
        'Let a, b, c be the three semiaxes, D = diag(a²,b²,c²) and Q the proper '
        'rotation of the body. The depolarization factors in the body frame are','',
        '```text',
        'nᵢ = abc/2 ∫₀^∞ ds / [(s + Dᵢᵢ) sqrt(det(sI+D))]',
        '   = abc/3 R_D(Dⱼⱼ, Dₖₖ, Dᵢᵢ),  {i,j,k} = {1,2,3}.',
        'N = Q diag(n) Qᵀ,     V = 4πabc/3.',
        'A(C) = V [I + (C−I)N]⁻¹ (C−I).',
        '```','',
        'Check the Carlson symmetric elliptic integral against scalar quadrature '
        'with s = t⁻² − 1 after normalizing all lengths by a. Check Σnᵢ = 1. '
        'The uniform interior field satisfies E = E₀ − N P and P = (C−I) E in '
        'relative units. Hence the dipole divided by incident amplitude is A. '
        'Apply the magnetic dual for μᵣ. For radar directions r and s at the '
        'transmitter and receiver, incident polarization p, receive polarization q, '
        'and center o, use the leading Rayleigh coefficient','',
        '```text',
        'Fqp = k₀² exp(j k₀(r+s)·o)/(4π) [qᵀ A(εᵣ) p − (q×s)ᵀ A(μᵣ) (p×r)].',
        '```','',
        f'Use k₀a = {KA:g}, a = 0.1 m, o = (0.037, −0.083, 0.024) m. '
        'The exact static solution gives the leading coefficient as k₀a approaches zero. '
        'It omits retardation across the body. For the first sphere the maximum '
        f'difference from the [full radial expansion](RADIAL_PRECISION.md) is {err:.4g} '
        'of peak at this size. Each input deforms an icosphere after three subdivisions. '
        'The comparison with the smooth ellipsoid therefore includes input faceting. '
        'Apply extrinsic x, y, z rotations in degrees. The εᵣ axes use (32, −23, 17) '
        'and μᵣ axes (−16, 31, 49) for triples. A single entry means isotropic.','']
    text += legend(STUDY)
    text += [
        '', '## Direct solves','',
        'Use one Cartesian grid, a fixed transmitter at 23° azimuth and 17° elevation, '
        '168 receiver positions, and all four channels. Main and weak sets are divided '
        '40 dB below peak. Exact numerical zeros at 1e−12 of peak or below are excluded '
        'from dB differences. A dash means no finite weak return. Give main first. '
        'ΔF is maximum complex error divided by peak. Depth uses 2V/S for surface '
        'area S divided by cell width. The [miss list](ellipsoid_misses.csv) has '
        'every signed error above 1 dB in magnitude.','',
        f"Linux x64 on {host['cpu']}, four-core quota. One native and BLAS thread in "
        f"a low-priority process sharing the processor. NumPy {host['numpy']}, "
        f"SciPy {host['scipy']}. Wall and CPU seconds include the complete solve. "
        'RSS is the high water mark for one shape and grid over all four methods at '
        '18 and 30 cells, or one process per method at 48. Only the [normal input]'
        '(INTERFACE.md) to the local mixture changes.','',
        '| body | grid | depth | normal | unknowns | wall s | CPU s | peak MiB | main % in 1 dB | worst dB | over 3 dB | ΔF |',
        '|---|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    with (ROOT/'ellipsoid_misses.csv').open('w',encoding='utf-8',newline='') as stream:
        sink = csv.writer(stream,lineterminator='\n')
        sink.writerow(('body','grid','normal','az_deg','el_deg','channel','weak','signed_dB','error_m'))
        for r in rows:
            name,n,method = r['kind'],r['n'],r['method']
            y,meta = refs[name]
            np.testing.assert_allclose(r['dep'],meta['dep'],atol=2.e-14,rtol=0.)
            v = verify(r,y)
            write_misses(sink,name,n,method,v)
            d = r['detail']
            depth = d['mean_thickness_cells']['body']
            text.append(f"| {name} | {n} | {depth:.3f} | {method} | {d['dof']} | {r['wall']:.3f} | "
                        f"{r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | {v['pct_1dB']:.2f} | "
                        f"{label(v)} | {counts(v)} | {v['all_complex_peak']:.4g} |")
        text += [
            '','## Recombine the same fields','',
            'Use the signed complex difference of the fine and coarse results. '
            'Extrapolate linearly in nominal cell width, with the production limit '
            'on correction size. If the maximum correction exceeds half the refined '
            'peak, retain the finer answer. These are offline calculations on the '
            'saved fields. Flags use the local complex difference divided by the '
            'larger computed magnitude, with the same 1 and 3 dB equivalent thresholds '
            'as [the volume comparison](ELECTRICAL.md). Count a miss as quiet if it '
            'exceeds 3 dB without that local flag. Count flags at all amplitudes.','',
            '| body | grids | normal | flags | fine worst dB | fine quiet | accepted | main % in 1 dB | projected worst dB | over 3 dB | projected quiet |',
            '|---|---|---|---:|---:|---:|---|---:|---:|---:|---:|']
        for p,q,methods in [(18,30,PILOT)]+([(30,48,SCALE)] if scale else []):
            for name in STUDY:
                y = refs[name][0]
                for m in methods:
                    a,b = table[name,p,m],table[name,q,m]
                    t,used = fit(a,b,p,q)
                    v = result(b,y,b,a)
                    w = result(t,y,b,a)
                    write_misses(sink,name,f'{p}+{q}',m,w)
                    text.append(f"| {name} | {p}+{q} | {m} | {v['flags']} | {label(v)} | "
                                f"{v['quiet']}/{v['quiet_weak']} | {used} | {w['pct_1dB']:.2f} | "
                                f"{label(w)} | {counts(w)} | {w['quiet']}/{w['quiet_weak']} |")

    text += [
        '', 'The thin blade is particularly sensitive. Even at the larger grid '
        'a good main-return error can coincide with a much larger error below '
        'the floor. This study tests a resolution rule. Keep the direct fields '
        'and local flags when extrapolating.','',
        '## Repeat from the tool directory','',
        'Prepare `scratch/base` and `scratch/section.so` with the '
        '[interface experiment](INTERFACE.md).','',
        '```bash',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'export PYTHONPATH="$PWD/scratch/base:$PWD"',
        'for n in 18 30; do',
        '  for k in '+' '.join(STUDY)+'; do',
        '    nice -n 19 python -P -m checks.ellipsoid "$k" "$n" all || exit',
        '  done','done >results/ellipsoid_pilot.jsonl']
    if scale:
        text += [
            'for k in '+' '.join(ORDER)+'; do',
            '  for m in '+' '.join(SCALE)+'; do',
            '    nice -n 19 python -P -m checks.ellipsoid "$k" 48 "$m" || exit',
            '  done','done >results/ellipsoid_scale.jsonl']
    text += ['python -m checks.ellipsoid_report'+(' --scale' if scale else ''),'```','']
    (ROOT/'ELLIPSOIDS.md').write_text('\n'.join(text),encoding='utf-8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--scale',action='store_true')
    run(**vars(p.parse_args()))
