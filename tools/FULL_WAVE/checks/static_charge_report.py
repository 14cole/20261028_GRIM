"""Check electrostatic surface dyads on prisms and polygonal ellipsoids."""
from collections import defaultdict

import numpy as np

from .depolarization_probe import TRIALS,PRISMS,LEVELS,input_case
from .krylov_report import ROOT,read


def run():
    rows = read(ROOT/'static_charge.jsonl')
    assert [(r['index'],r['level']) for r in rows]==[
        (i,l) for i in range(len(TRIALS)) for l in range(len(LEVELS))]
    first = rows[0]
    text = [
        '# Energy of a uniformly polarized body','',
        'Let V be the volume and n the outward normal. The static field '
        'averaged over the volume, from a uniform polarization P, equals −N P. '
        'Applying the divergence theorem once to the observation coordinate '
        'and once to the source gives','',
        '```text',
        'N = ∫S ∫S n(x)n(y)ᵀ / (4π |x−y|) dSᵧ dSₓ / V .',
        '```','',
        'In general N describes a test with prescribed uniform polarization. '
        'The actual field inside a dielectric need not be uniform. Symmetry '
        'follows by interchanging x and y, positivity from static energy, and '
        'tr N = 1 from the Laplacian of the Newton potential. Test the trace '
        'before normalizing. In the candidate correction use the symmetric result '
        'divided by its trace.','',
        '## Independent controls','',
        'For ellipsoids use the [continuous solution](ELLIPSOIDS.md) at the '
        'specified axis ratios. The polyhedron in the calculation differs from '
        'that smooth boundary. The prism control uses precisely the same solid '
        'with either 12 or 192 triangles. Let a, b, c be the widths along the '
        'principal directions. Only faces normal to the first axis contribute '
        'to the first diagonal entry. Integrating first in the common z direction '
        'reduces the product of two triangular overlap functions to','',
        '```text',
        'J(r) = c asinh(c/r) − c² / (sqrt(c²+r²)+r)',
        'N₁₁ = 2/(πabc) ∫₀ᵇ (b−y) [J(y) − J(sqrt(y²+a²))] dy .',
        '```','',
        'Integrate numerically with y = b t². Permute axes and rotate the '
        'diagonal tensor with the body. For the prisms use extrinsic x, y, z '
        'rotations by 23°, −47° and 18°.','',
        '| prism | a | b | c |','|---|---:|---:|---:|']
    for k,(a,b,c) in PRISMS.items():
        text.append(f'| {k} | {a} | {b} | {c} |')
    text += [
        '','## Static quadrature','',
        'For one triangle with side lengths lᵢ and perimeter p, its self mean '
        'of 1/R is (4/3) Σ log(p/(p−2lᵢ))/lᵢ. The difference domain consists '
        'of six triangular sectors. At radial fraction r the overlap area is '
        'A(1−r)². The radial integral is 1/3 and the tangential integrals '
        'reduce to the three edge potentials, each counted twice. Near a '
        'degenerate triangle evaluate the line logarithm by two inverse '
        'hyperbolic sines.','',
        'For distinct patches use the following cutoffs on center distance '
        'divided by the sum of the radii about each centroid. Start with the '
        'first applicable rule. The first two columns use products of '
        'symmetric triangle rules. The next two integrate the potential of '
        'the larger triangle analytically and test the other one. When the '
        'radii agree within 2% of the larger, average both orders. '
        'The last rule clusters samples along all three edges.','',
        '| level | 3 × 3 above | 6 × 6 above | 12 tests above | closest tests |',
        '|---:|---:|---:|---:|---:|']
    for i,num in enumerate(LEVELS):
        text.append(f"| {i} | {(3,6,12,24)[i]} | {(1.65,2,3,5)[i]} | "
                    f"{(.95,1.12,1.4,2)[i]} | {3*num*num} |")
    text += [
        '','## Accuracy and work','',
        f"Linux x64, {first['cpu']}, one worker sharing a four-core quota. "
        f"NumPy {first['numpy']}, SciPy {first['scipy']}. Wall and CPU seconds "
        'include one complete static dyad calculation, including the first '
        'library load at level 0. Peak RSS is cumulative across the four levels '
        'in one process per geometry. Report maximum absolute entry errors '
        'before and after dividing by the trace and the normalized difference '
        'from level 3 on the same triangles. These are operator tests. No '
        'incident waves or RCS amplitudes enter this comparison.','',
        '| shape | faces | level | trace − 1 | raw error | normalized error | vs 3 | wall s | CPU s | MiB |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    per = defaultdict(list)
    for i,(name,sub) in enumerate(TRIALS):
        t,y = input_case(name,sub)
        final = np.array(rows[4*i+3]['raw'])
        final /= final.trace()
        for level in range(4):
            r = rows[4*i+level]
            assert r['kind']==name and r['sub']==sub and r['faces']==len(t)
            assert r['system']=='linux' and r['threads']==1 and r['cpu']==first['cpu']
            x = np.array(r['raw'])
            np.testing.assert_allclose(r['target'],y,rtol=0.,atol=1.e-12)
            np.testing.assert_allclose(x,x.T,atol=0.,rtol=0.)
            assert np.linalg.eigvalsh(x).min()>0.
            z = x/x.trace()
            raw,worst,delta = (abs(x-y).max(),abs(z-y).max(),abs(z-final).max())
            np.testing.assert_allclose([x.trace(),raw,worst],[r['trace'],r['absolute'],r['normalized']],
                                       rtol=1.e-9,atol=1.e-12)
            per[level].append((abs(1-x.trace()),delta,worst,r['cpu_s']))
            text.append(f"| {name} | {len(t)} | {level} | {x.trace()-1:+.4g} | {raw:.4g} | "
                        f"{worst:.4g} | {delta:.4g} | {r['wall']:.5f} | {r['cpu_s']:.5f} | {r['peak_MiB']:.1f} |")
    text += [
        '','## Across all shapes','',
        '| level | worst trace error | worst vs 3 | worst normalized | total CPU s |',
        '|---:|---:|---:|---:|---:|']
    for level in range(4):
        a,b,c,d = np.array(per[level]).T
        text.append(f"| {level} | {a.max():.4g} | {b.max():.4g} | {c.max():.4g} | {d.sum():.3f} |")
    text += [
        '','Use level 1 as a candidate. A large trace defect suggests repeating '
        'with a finer rule. A small defect can conceal a traceless error. '
        'Check the resulting complex fields separately.','',
        '## Repeat from the tool directory','',
        'Use Zig 0.13.0 for the optional Linux prototype. The rescore needs '
        'only the records, Python, NumPy and SciPy.','',
        '```bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'mkdir -p scratch',
        'zig cc -target x86_64-linux-gnu.2.28 -march=x86_64 -std=c11 -O3 -ffp-contract=off -fno-math-errno -Wall -Wextra -Werror -shared -s -fPIC checks/depolarization.c -o scratch/depolarization.so -lm',
        f'for i in {{0..{len(TRIALS)-1}}}; do',
        '  nice -n 19 python -m checks.depolarization_probe "$i" || exit',
        'done >results/static_charge.jsonl',
        'python -m checks.static_charge_report','```','']
    (ROOT/'STATIC_CHARGE.md').write_text('\n'.join(text),encoding='utf-8')


if __name__=='__main__':
    run()
