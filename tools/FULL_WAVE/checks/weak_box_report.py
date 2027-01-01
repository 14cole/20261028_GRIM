"""Bound omitted terms separately from the volume solve's field error."""
from argparse import ArgumentParser
import csv

import numpy as np

from .box_dynamic import CASES,ORDERS,error_bound
from .box_sweep import SCALE,METHODS,SIZES,coefficients,response
from .weak_boxes import TRIALS,BODIES,MODES,KD,law,reference
from .ellipsoid_report import label,counts
from .krylov_report import ROOT,read,field,compare


def upper(x,y,bound):
    """Largest possible magnitude error after allowing for an absolute remainder."""
    b = abs(y)
    assert b.min()>bound
    p = np.maximum(abs(x),1.e-300)
    return max(abs(20.*np.log10(p/(b-bound))).max(),abs(20.*np.log10(p/(b+bound))).max())


def margin(y,bound):
    assert (abs(y)>bound).all()
    return float(-20*np.log10(1.-bound/abs(y).min()))


def assess(r,y,bound,sink):
    x = field(r)
    assert x.shape==y.shape==(168,4) and np.isfinite(x).all()
    s = compare(x,y,False)
    assert s['zeros']==0
    for k,v in r['score'].items():
        np.testing.assert_allclose(s[k],v,rtol=1.e-8,atol=1.e-9)
    method = r['method']
    size = r.get('kD',KD)
    for m in s['misses']:
        sink.writerow([r['kind'],size,r['n'],r['scale'],method,m['az'],m['el'],m['channel'],
                       int(m['weak']),m['dB'],m['delta_m'],bound])
    return s,upper(x,y,bound)


def dynamic(lines,sink,public):
    raw = read(ROOT/'box_dynamic.jsonl')
    assert [(r['index'],r['n']) for r in raw]==[(i,n) for i in range(len(CASES)) for n in ORDERS]
    lines += [
        '','## Finite-frequency second variation','',
        'Increase kD and keep s = 1e−6. Integrate the full second variation in '
        'the displacement box. Let u = x−y, C₀(u) = ∏ᵢ(1−|uᵢ|/wᵢ) and '
        'A = k(r+sᵣ)/2, B = k(sᵣ−r)/2 where r and sᵣ are the transmitter and '
        'receiver look directions. All vectors here are in the local box axes. '
        'Define T(u) = cos(B·u) ∏ᵢ sinc(Aᵢ(wᵢ−|uᵢ|)), with sinc(z) = sin(z)/z. '
        'The product is the exact integral over all box midpoints compatible '
        'with the displacement, divided by overlap volume. The sine term in '
        'the difference phase integrates to zero by central symmetry.','',
        '```text',
        'B₂ = −T(0) N + ∫ C₀(u) [ (T(u)−T(0)) H₀(u) + T(u)(Hₖ(u)−H₀(u)) ] du .',
        '```','',
        'The static subtraction includes the delta contribution. Split the '
        'difference box at the coordinate planes. Within each octant use the '
        'largest normalized displacement t, then two fractions of t. Include '
        'the t² Jacobian. Stretch each fraction toward zero using a hyperbolic '
        'sine of its width ratio. Repeat at four tensor Gauss orders. '
        'Report the change in second-order field divided by k²V|δ|²/(4π). '
        'The full first term is identical for every order. Use the highest '
        'order below. Add the last absolute field change to the analytic '
        'remainder as an allowance. Quadrature convergence is empirical.','',
        'One process per body and size, one worker. Give total time over '
        'all four orders and peak MiB. The dB margin uses the smallest '
        'individual reference magnitude on the entire cut.','',
        '| shape | kD | 8 to 12 | 12 to 18 | 18 to 26 | margin dB | wall s | CPU s | MiB |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    refs = {}
    for i,(kind,size) in enumerate(CASES):
        rows = raw[i*len(ORDERS):(i+1)*len(ORDERS)]
        for r in rows:
            assert r['threads']==1 and r['system']=='linux' and (r['kind'],r['kD'])==(kind,size)
        values = [coefficients(r) for r in rows]
        a,b,p = values[-1]
        for first,_,phase in values[:-1]:
            np.testing.assert_array_equal(a,first)
            np.testing.assert_array_equal(p,phase)
        delta = [abs(u[1]-v[1]).max() for u,v in zip(values,values[1:])]
        assert delta[-1]<1.e-10 and np.isfinite(b).all()
        y = response(a,b,p,SCALE)
        contrast = law(SCALE)-1.
        bound = error_bound(contrast,size,p)+delta[-1]*abs(contrast)**2*abs(p).max()
        refs[i] = y,bound
        lines.append(f"| {kind} | {size} | "+' | '.join(f'{v:.4g}' for v in delta)+
                     f" | {margin(y,bound):.4g} | {sum(r['wall'] for r in rows):.3f} | "
                     f"{sum(r['cpu_s'] for r in rows):.3f} | {max(r['peak_MiB'] for r in rows):.1f} |")
    records = read(ROOT/'box_sweep.jsonl')
    expected = [(n,i,m) for n in SIZES for i in range(len(CASES)) for m in METHODS]
    if public:
        records += read(ROOT/'box_sweep_public.jsonl')
        expected += [(n,i,'solver') for n in SIZES for i in range(len(CASES))]
    assert [(r['n'],r['index'],r['method']) for r in records]==expected
    lines += [
        '','The finite-frequency trials compare tight iteration on its own '
        'with the same iteration and the static correction. One process '
        'covers both methods at each grid size, with cumulative peak RSS.','',
        *HEADER]
    for r in records:
        assert (r['kind'],r['kD'])==CASES[r['index']] and r['scale']==SCALE
        lines.append(line(r,*refs[r['index']],sink))


HEADER = [
    '| shape | kD | s | grid | method | steps | residual | wall s | CPU s | peak MiB | main % in 1 dB | worst dB | over 3 dB | incl. remainder dB | ΔF |',
    '|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']


def line(r,y,bound,sink):
    assert r['system']=='linux' and r['threads']==1
    s,u = assess(r,y,bound,sink)
    d = r['detail']
    return (f"| {r['kind']} | {r.get('kD',KD):g} | {r['scale']:g} | {r['n']} | {r['method']} | "
            f"{d['max_iterations']} | {d['relative_residual']:.3g} | {r['wall']:.4f} | "
            f"{r['cpu_s']:.4f} | {r['peak_MiB']:.1f} | {s['pct_1dB']:.2f} | {label(s)} | "
            f"{counts(s)} | {u:.5g} | {s['all_complex_peak']:.4g} |")


def run(public):
    rows = read(ROOT/'weak_boxes.jsonl')
    first = rows[0]
    assert [(r['index'],r['method']) for r in rows]==[
        (i,m) for i in range(len(TRIALS)) for m in MODES]
    lines = [
        '# Weak returns from tilted rectangular prisms','',
        'A dielectric or magnetic prism does not have the uniform static '
        'interior of an ellipsoid. Test the [mean correction](MEAN_FIELDS.md) '
        'on planar faces, including polarizations with a vanishing first-order '
        'response. Ordinarily a small residual relative to the whole incident '
        'field does not ensure a resolved higher-order response.','',
        '## Reference and remainder','',
        'The relative material property in the table is 1 + δ, '
        'δ = s (1−0.2j). The other property is one. Widths are in meters, '
        'D is the box diagonal and the extrinsic x, y, z rotations are in '
        'degrees. Translate to (0.037, −0.083, 0.024) m. Use all four '
        'channels at 168 [bistatic receive directions](LONG_WAVE.md).','',
        '| body | widths | angles | property |','|---|---|---|---|']
    for name,(w,u,k) in BODIES.items():
        lines.append(f"| {name} | {w} | {u} | {k} |")
    lines += [
        '','The volume equation for this single scalar contrast has a Neumann '
        'series in δ. Use the first two terms. Retain the exact Fourier '
        'integral of the first term. For the second, at kD = 2e−8, use '
        'the [independent prism integral](STATIC_CHARGE.md#independent-controls). '
        'With r and sᵣ pointing toward the transmitter and receiver, p and q '
        'the polarizations and o the center, the electric response is','',
        '```text',
        'F = [k² V/(4π)] exp(j k (r+sᵣ)·o) [δ T(0) q·p + δ² qᵀ B₂ p + remainder].',
        'B₂ ≈ −N at kD = 2e−8.',
        '```','',
        'For magnetism replace p and q by p×r and q×sᵣ and negate the '
        'amplitude. T is defined below. Compute the exact double-precision '
        'contrast after adding one to the specified increment.','',
        'On all of space the static dyad H₀ is minus the longitudinal '
        'orthogonal projection. Zero extension and restriction give a '
        'volume operator norm at most one. For x = kR ≤ 1 the changes of '
        'the two pointwise eigenvalues after removing 1/(4πR³) are bounded '
        'by x². Their derivatives are (x−jx²) exp(−jx) and 2x exp(−jx). '
        'The Schur integral of k²/(4πR) over a ball of radius D is (kD)²/2. '
        'Thus the norm of Hₖ is at most b = 1+(kD)²/2. Cauchy–Schwarz on the '
        'incident and receive plane waves gives a remainder at most '
        '|δ|³ b²/(1−|δ|b), excluding the prefactor. For the static second '
        'term also allow |δ|² [kD+(kD)²/2]. The two centered phase factors '
        'differ from one by at most kD/2 each. This bounds the series '
        'truncation in exact arithmetic. It does not bound floating-point '
        'error or the numerical reference integrals.','',
        '## Fixed grid, four choices','',
        f"Linux x64, {first['cpu']}, one worker sharing a four-core quota. "
        f"NumPy {first['numpy']}, SciPy {first['scipy']}. For each body "
        'and increment run the methods in table order in one fresh process. '
        'MiB are process high-water marks. Wall and CPU times include the '
        'complete solve. Base uses ordinary tolerance 2e−7. Tight targets '
        'max(1e−14, 2e−7 |δ|). Mean adds only the static correction. Both '
        'uses the correction and tighter iteration. These experimental settings '
        'use 18 cells across the widest world-axis span.','',
        'Give main and weak dB maxima separately, split at −40 dB of the '
        'reference peak. Include every channel, even when the first term '
        'vanishes. ΔF is maximum absolute complex error divided by peak. '
        'The last dB column takes the worse ratio against the two endpoints '
        'of the allowed reference magnitude interval, then the largest over '
        'all samples. [Signed misses above 1 dB](weak_prism_misses.csv) give '
        'the complex error and reference allowance in meters.','',
        *HEADER]
    if public:
        rows += read(ROOT/'weak_boxes_public.jsonl')
        assert [(r['index'],r['method']) for r in rows[-len(TRIALS):]]==[
            (i,'solver') for i in range(len(TRIALS))]
    with (ROOT/'weak_prism_misses.csv').open('w',newline='',encoding='utf-8') as stream:
        sink = csv.writer(stream,lineterminator='\n')
        sink.writerow(('kind','kD','grid','scale','method','az_deg','el_deg','channel','weak',
                       'signed_db','complex_error_m','allowance_m'))
        for r in rows:
            kind,scale = TRIALS[r['index']]
            assert (kind,scale)==(r['kind'],r['scale']) and r['n']==18
            y,bd = reference(kind,scale)
            np.testing.assert_allclose(bd,r['bound_m'],atol=0.,rtol=2.e-13)
            lines.append(line(r,y,bd,sink))
        dynamic(lines,sink,public)
    lines += [
        '','## Repeat from the tool directory','',
        'Prepare `scratch/depolarization.so` using the '
        '[static experiment](STATIC_CHARGE.md#repeat-from-the-tool-directory). '
        'Use the volume code from `1059fb6` for the controlled changes.','',
        '```bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'mkdir -p scratch/gradient_control',
        'git archive 1059fb6 -- fullwave | tar -xf - -C scratch/gradient_control',
        'export PYTHONPATH="$PWD/scratch/gradient_control:$PWD"',
        'for i in {0..8}; do nice -n 19 python -P -m checks.weak_boxes "$i" || exit; done >results/weak_boxes.jsonl',
        'for i in {0..8}; do nice -n 19 python -P -m checks.box_dynamic "$i" || exit; done >results/box_dynamic.jsonl',
        'for n in 18 29; do',
        '  for i in {0..8}; do nice -n 19 python -P -m checks.box_sweep "$i" "$n" || exit; done',
        'done >results/box_sweep.jsonl','unset PYTHONPATH']
    if public:
        lines += [
            'for i in {0..8}; do nice -n 19 python -m checks.weak_boxes "$i" solver || exit; done >results/weak_boxes_public.jsonl',
            'for n in 18 29; do',
            '  for i in {0..8}; do nice -n 19 python -m checks.box_sweep "$i" "$n" solver || exit; done',
            'done >results/box_sweep_public.jsonl']
    lines += ['python -m checks.weak_box_report'+(' --public' if public else ''),'```','']
    (ROOT/'WEAK_BOXES.md').write_text('\n'.join(lines),encoding='utf-8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--public',action='store_true')
    run(**vars(p.parse_args()))
