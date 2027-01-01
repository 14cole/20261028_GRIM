"""Check all complex reactions in the small transmission experiment."""
import csv
from itertools import product

import numpy as np

from .dual_trial import METHODS
from .krylov_report import ROOT, read, field
from .long_wave import compare, truth
from .tensor_reference import R, PROFILES


SIZES = {1:(2.e-8,.2),2:(.2,.002,2.e-6,2.e-8,2.e-10)}


def assess(r, writer):
    x = field(r)
    y = truth('dielectric',r['ka'])
    assert x.shape == y.shape == (168,4)
    np.testing.assert_allclose(field(r,'truth'),y,atol=abs(y).max()*1.e-13)
    d = compare(x,y,False)
    for key,value in r['score'].items():
        np.testing.assert_allclose(d[key],value,atol=1.e-10)
    for m in d['misses']:
        writer.writerow([r['dof'],r['ka'],r['method'],m['az'],m['el'],m['channel'],
                         int(m['weak']),m['dB'],m['delta_m']])
    assert d['looks'] == d['above_floor']
    curl = f"{r['curl_max']:.4g}" if 'curl_max' in r else '–'
    return (f"| {r['ka']:g} | {r['method']} | {r['wall']:.3f} | {r['cpu_s']:.3f} | "
            f"{r['peak_MiB']:.1f} | {r['rcond']:.4g} | {r['residual']:.4g} | {curl} | "
            f"{d['pct_1dB']:.3f}% | {d['over_3dB']} | {d['worst_dB']:.5g} | "
            f"{d['all_complex_peak']:.5g} | {d['max_leakage_m']/d['peak_m']:.4g} |")


def write():
    rows = read(ROOT/'dual_trial.jsonl')
    data = {(r['sub'],r['ka'],r['method']):r for r in rows}
    assert len(data) == len(rows)
    assert set(data) == {(g,x,m) for g in SIZES for x,m in product(SIZES[g],METHODS)}
    assert all(r['case']=='dual_trial' and r['threads']==1 and r['cpu']==rows[0]['cpu'] for r in rows)
    p = PROFILES['constant']
    demo = rows[0]['score']
    text = ['# Charge and curl cancellation at low frequency', '',
            f"Linux x64, {rows[0]['cpu']}, four-core quota. Run one low-priority thread "
            'concurrently with other work. Inject a unit plane wave and compare both '
            'polarizations over the [same bistatic grid](LONG_WAVE.md) to a spherical '
            f'wave expansion. Use radius {R:g} m, εᵣ = {p.eps[0]}, μᵣ = {p.mu[0]}. '
            'The air wave number times radius is x. The two discrete spheres are '
            'subdivisions of an icosahedron. At fixed x and grid, only the algebra '
            'and assembly change. The public mesher and material dispatcher are '
            'bypassed. This recovers failure modes that the public solver prevents.', '',
            'Wall and process CPU seconds cover the matrix construction, direct solve '
            'and field, ending before error evaluation. One process per mesh size. '
            'Peak resident memory includes all previous cases on that mesh. The '
            'reciprocal condition estimate uses the matrix one-norm and the LU '
            'factor. Residual is the largest relative column norm in the tested '
            'system, before any current transformation is undone.', '',
            '## Formulations', '',
            '* Ordinary assembles the two-current system with inverse frequency '
            'coefficients, exciting and testing with ordinary exponential waves.',
            '* Charge constructs a loop and a tree basis for each current. It uses '
            'two balanced coefficient choices with the same Green function to '
            'isolate the scalar potential. Apply the transformed excitation and '
            'radiation tests before dividing by the small electrical length. '
            'Leave the full curl integral in the loop-loop block.',
            '* Drop sets the entire cross coupling between electric and magnetic '
            'loops to zero. This deliberately loses the dynamic contribution.',
            '* Static subtracts the zero-frequency curl quadrature from the '
            'physical one in the loop-loop block only.',
            '* Rescale evaluates that difference at k₀D = 1e−4 when k₀D is '
            'smaller and scales by the square of the frequency ratio. D is the largest '
            'side of the bounding box. This is a leading-term approximation.', '',
            'In all transformed trials, average the two cross blocks with transpose '
            'symmetry before projection. Curl is the maximum absolute loop-loop cross '
            'entry after division by k₀h, with h the square root of mean twice-area. '
            'It should tend to zero linearly with x. Do not generalize static '
            'subtraction to harmonic currents around a handle.', '',
            f"Score all {demo['looks']} nonzero samples per job. All fall within "
            f"40 dB of the peak. The remaining {demo['zeros']} samples are below "
            '1e−12 of the peak in the reference. At these zeros report maximum '
            'absolute leakage relative to peak. ΔF is maximum complex difference '
            'relative to peak across every sample, including zeros. [Changes over '
            '1 dB](dual_misses.csv) give individual angles and errors in meters.']
    with (ROOT/'dual_misses.csv').open('w',newline='') as f:
        writer = csv.writer(f,lineterminator='\n')
        writer.writerow(['dof','ka','method','az_deg','el_deg','channel','weak','dB','delta_m'])
        for g,scales in SIZES.items():
            count = data[g,scales[0],METHODS[0]]['dof']
            text += ['',f'## {count:,} current coefficients','',
                     '| x | Method | Wall s | CPU s | MiB | 1/κ | Residual | Curl | ≤1 dB | >3 dB | Worst dB | ΔF | Leakage |',
                     '|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
            for x,m in product(sorted(scales,reverse=True),METHODS):
                item = data[g,x,m]
                assert item['dof']==count and item['score']['looks']==demo['looks']
                text.append(assess(item,writer))
    text += ['', '## Interpreting the curl', '',
             'Compare the magnitude of that cross block as the size decreases. '
             'A small residual in the charge experiment can coexist with a '
             'large spurious static contribution. Direct static subtraction '
             'still combines rounded integrals before dividing by electrical '
             'length. This motivates evaluating the dynamic remainder inside '
             'the kernel, using the physical wave number even in the smallest cases.',
             '', '## Repeat from tools/FULL_WAVE', '',
             'The report alone needs only the JSON lines and the check sources. '
             'For the historical integrations use the library from `1a37856`.', '',
             '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
             '(']
    for g,xs in SIZES.items():
        text.append(f"  nice -n 19 python -m checks.dual_trial {g} --scales " +
                    ' '.join(f'{x:g}' for x in xs)+' || exit')
    text += [') >results/dual_trial.jsonl','python -m checks.dual_report','~~~']
    (ROOT/'COUPLED_LIMIT.md').write_text('\n'.join(text)+'\n',encoding='utf-8')


if __name__=='__main__':
    write()
