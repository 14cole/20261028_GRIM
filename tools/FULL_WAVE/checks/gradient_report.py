"""Compare higher-order height choices at joint magnitude and complex error targets."""
import csv
from itertools import product
from pathlib import Path

from .gradient_prism import EXTRA
from .rocket_report import read
from .sheared import NAMES,SIDES,SLOPES,COUNTS


ROOT = Path('results')


def meets(r):
    return r['worst_dB']<=1. and r['weak_over3']==0 and r['error']<=.02


def rows():
    group = read(ROOT/'sheared.jsonl')+read(ROOT/'gradient_prism.jsonl')
    indexed = {}
    for r in group:
        method = r.get('method','linear')
        name,h,s,n = (r[k] for k in ('name','side','s','n'))
        assert r['case']=='shear' and r['threads']==1 and r['system']=='linux'
        assert r['residual']<1.e-7 and r['largest']<1.+2.e-8 and r['normal_check']<1.e-7
        assert r['main']==2*r['looks']
        count = (4+EXTRA.get(method,0))*n*len(r['layers'])-1
        assert count==r.get('unknowns',count)
        r.update(unknowns=count,method=method)
        indexed[name,h,s,n,method] = r
    expected = {(*key,n,m) for key in product(NAMES,SIDES,SLOPES) for m in ('linear',*EXTRA)
                for n in (COUNTS if m=='linear' else COUNTS[:3])}
    assert len(indexed)==len(group) and set(indexed)==expected
    return indexed


def make():
    index = rows()
    cpu, = {q['cpu'] for q in index.values()}
    common = list(product(NAMES,SIDES,SLOPES))
    lines = ['# Extra electric field variation through a slanted layer','',
        'Keep the exact [slanted stack problem](SHEAR.md), including material order, lateral '
        'cell size, oblique angles and power normalization. Compare 50 configurations per '
        'method and interval count. Each case tests 432 directions and all four complex reflection '
        'coefficients. The cross channels should vanish. All diagonal controls are within '
        '40 dB of unit incident amplitude. A case passes if the maximum absolute discrepancy '
        'over the full matrix stays within 0.02 and both diagonal magnitudes stay within 1 dB '
        'at every look. The independent normal test alone uses a 0.01 absolute tolerance.','',
        f'Linux x64, {cpu}, one low-priority BLAS thread on a shared four-core quota. '
        'Timings include element setup, dense periodic solve, independent transfers and checks. '
        'Use CPU seconds for the shortest solves. Peak MiB includes earlier rows of the same '
        'command. The periodic matrices are tiny. Wall times here cannot predict a full 3-D speedup.','',
        '## Spaces','',
        '* **Linear** uses the original edge element. Extra subdivisions add tangential traces '
        'and new transverse coefficients.',
        '* **Normal** adds the vertical variation λᵢ(1 − 2w) ∇w per transverse edge. This can '
        'cancel the spurious normal component at normal incidence.',
        '* **Gradient** adds ∇[λᵢ w(1 − w)] per transverse edge. Its curl is zero and its '
        'tangential component vanishes at both horizontal ends. The nodal side trace matches '
        'that on the adjacent element. It enriches the scalar potential space.',
        '* **Quadratic** also adds w(1 − w) times each Whitney tangential field. Its derivatives '
        'contribute to the curl. The full space permits quadratic tangential and linear '
        'transverse polynomials in reference coordinates.','',
        'For each method compare the two-by-two normal-incidence matrix against a separate '
        'transfer derivation. The first two additions remove the linear vertical defect. '
        'For the parabola b = w(1 − w), the projection of b onto the linears is its mean '
        '1/6 and the remaining variance is 1/180. The dimensionless bubble stiffness is '
        'K/3 − M(1/30 + s²/180) for K = 1/(μkd), M = εkd and shear s. The end-to-bubble '
        'entry is −M/12 at each end. Eliminate the bubble and propagate the resulting two-port '
        'admittance. The orthogonal polarization uses s = 0. The largest absolute difference '
        f'from the independent discrete formulas was {max(q["normal_check"] for q in index.values()):.5g}.','',
        '## Equal error thresholds','',
        'n is the count of intervals in each physical layer. N is the unknown count in a '
        'single-material cell. The matched stack has two layers. The time columns sum all '
        '50 configurations. Worst and Cross give absolute complex errors. Normal and All '
        'count passes of the respective criteria.','',
        '| Method | n | N | Normal | All | Worst | Cross | Worst dB | Wall s | CPU s | Peak MiB |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    keys = ['name','side','s','n','method','unknowns','seconds','cpu_s','peak_MiB','normal_error',
            'normal_check','error','cross','worst_dB','over3','theta','bearing','pol','residual','largest']
    with (ROOT/'gradient_cells.csv').open('w',encoding='ascii',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow([*keys,'pass'])
        for r in index.values():
            w.writerow([*(r[k] for k in keys),int(meets(r))])
    for m in ('linear',*EXTRA):
        for n in (COUNTS if m=='linear' else COUNTS[:3]):
            group = [index[*p,n,m] for p in common]
            ok = sum(map(meets,group))
            normal = sum(r['normal_error']<=.01 for r in group)
            lines += [f"| {m} | {n} | {group[0]['unknowns']} | {normal} | {ok} | "
                      f"{max(r['error'] for r in group):.5g} | {max(r['cross'] for r in group):.5g} | "
                      f"{max(r['worst_dB'] for r in group):.5g} | {sum(r['seconds'] for r in group):.4f} | "
                      f"{sum(r['cpu_s'] for r in group):.4f} | {max(r['peak_MiB'] for r in group):.1f} |"]
    lines += ['','## Same number of unknowns','',
        'Compare a quadratic cell with twice the number of ordinary intervals. All '
        'unknowns, including the two incident ports, are counted once. A tie in pass/fail '
        'does not mean identical complex fields.','',
        '| Quadratic n | Linear n | Both pass | Only quadratic | Only linear | Neither |',
        '|---:|---:|---:|---:|---:|---:|']
    for n in COUNTS[:3]:
        counts = [0]*4
        for key in common:
            a,b = index[*key,n,'quadratic'],index[*key,2*n,'linear']
            assert a['unknowns']==b['unknowns']
            counts[2*int(not meets(a))+int(not meets(b))] += 1
        lines += [f'| {n} | {2*n} | '+' | '.join(map(str,counts))+' |']
    lines += ['','## Interpretation','',
        'All gradient cells pass the normal test. At oblique incidence the same cells can '
        'still show errors near unity, including unwanted polarization coupling. '
        'Additional vertical functions alone cannot control the oblique response. '
        'Compare [all cells](gradient_cells.csv), [original runs](sheared.jsonl) and '
        '[added runs](gradient_prism.jsonl). The experiment uses the same two exterior '
        'orders as the original study and excludes a physical edge.','',
        '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'nice -n 19 python -m checks.sheared >results/sheared.jsonl',
        'nice -n 19 python -m checks.gradient_prism >results/gradient_prism.jsonl',
        'python -m checks.gradient_report','python -m unittest checks.test_gradient checks.test_plane_prism','~~~','']
    (ROOT/'GRADIENT.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    make()
