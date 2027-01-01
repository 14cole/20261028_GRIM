"""Audit polarization near zeros using exact cell volumes with six normals."""
from argparse import ArgumentParser
import csv

import numpy as np

from . import interface_probe,section_probe,transparent_cells
from .krylov_report import ROOT,read,field,compare
from .radial_report import references


def assess(r,y):
    x = field(r)
    assert x.shape==y.shape==(168,4) and np.isfinite(x).all()
    assert r['threads']==1 and r['system']=='linux'
    s = compare(x,y,False)
    for k,v in r['score'].items():
        np.testing.assert_allclose(s[k],v,rtol=1.e-9,atol=1.e-10)
    weak = f"{s['weak_worst_dB']:.5g}" if s['looks']>s['above_floor'] else '–'
    return s,f"{s['worst_dB']:.5g}/{weak}"


def collect():
    tolerances = read(ROOT/'transparent_cells.jsonl')
    assert [(r['kind'],r['ka'],r['cells'],r['requested']) for r in tolerances]==transparent_cells.TRIALS
    assert all(r['case']=='transparent_cells' for r in tolerances)
    groups = {}
    for name,methods in [('interface_probe',interface_probe.METHODS),('section_probe',section_probe.METHODS)]:
        rows = read(ROOT/(name+'.jsonl'))
        expected = [(i,m) for i in range(len(interface_probe.TRIALS)) for m in methods]
        assert [(r['index'],r['method']) for r in rows]==expected
        for r in rows:
            key = r['kind'],r['ka'],r['n']
            assert r['case']=='interface_probe' and key==interface_probe.TRIALS[r['index']]
            assert r['cpu']==tolerances[0]['cpu'] and r['norm_cpu']>=0.
            groups.setdefault(key,{})[r['method']] = r
    return tolerances,groups


def detail(sink,r,s):
    for m in s['misses']:
        sink.writerow([r['kind'],r['ka'],r.get('cells',r.get('n')),r.get('method','inner'),
                       r.get('tolerance',''),m['az'],m['el'],m['channel'],int(m['weak']),
                       m['dB'],m['delta_m']])


def verify_installed(text,sink,groups,truth,tolerances):
    rows = read(ROOT/'transparent_gradient.jsonl')
    assert len(rows)==len(tolerances)
    text += [
        '','## Installed gradient','',
        'Recheck the first tolerance table with the installed direction at '
        '`1059fb6`. Repeat with tighter iteration requested as before. '
        'Every run starts a fresh process on the same machine with one worker. '
        'For comparison with the installed ordinary tolerance, the gradient '
        'pilot used a full padded array. The solver reads only six neighboring '
        'cells. ΔF is the maximum difference from that pilot divided by the '
        'reference peak. Lost counts unresolved directions in partial cells.','',
        '| material / k₀a | grid | requested | lost | iterations | residual | worst dB | leakage | ΔF | wall s | CPU s | peak MiB |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r,old in zip(rows,tolerances):
        assert all(r[k]==old[k] for k in ('index','cpu','kind','ka','cells','requested','tolerance'))
        key = r['kind'],r['ka'],r['cells']
        d = r['detail']
        a = d['volume_resolution']
        assert a['interface_normal']=='fraction_gradient'
        s,score = assess(r,truth[key[:2]])
        detail(sink,dict(r,method='installed'),s)
        delta = abs(field(r)-field(groups[key]['gradient'])).max()/s['peak_m']
        if r['requested'] is None:
            assert delta<2.e-12
        text.append(f"| {key[0]} / {key[1]:g} | {key[2]} | {r['tolerance']:.2g} | "
                    f"{a['ambiguous_normals']} | {d['max_iterations']} | {d['relative_residual']:.5g} | "
                    f"{score} | {s['max_leakage_m']/s['peak_m']:.4g} | {delta:.4g} | "
                    f"{r['wall']:.3f} | {r['cpu_s']:.3f} | {r['peak_MiB']:.1f} |")


def write(public=False):
    tolerances,groups = collect()
    host = tolerances[0]
    truth = references()
    text = [
        '# Weak polarization on a volume grid','',
        'The [transmission orbit test](DUAL_ORBITS.md) misses very small but '
        'nonzero returns of a nearly transparent sphere. Here solve the same '
        'translated input by volume equations, with a single grid specified '
        'by the number of cells along the largest box side. This explicit '
        'setting suppresses the automatic scalar surface reduction. Compare '
        'all 672 channels and receive directions with the [high-precision '
        'reference](RADIAL_PRECISION.md) for the continuous sphere. Ratios '
        'are relative to the peak across all channels. Give the worst dB error '
        'within 40 dB of peak first, then the worst below the floor. Omit '
        'samples at or below 1e−12 of peak and record their maximum leakage. '
        'A dash means there is no finite weak group. See the [signed misses '
        'over 1 dB](interface_misses.csv).','',
        f"Linux x64 on {host['cpu']}, four-core quota, one native and BLAS worker "
        f"per run. NumPy {host['numpy']}, SciPy {host['scipy']}. These low-priority "
        'experiments shared the processor. Peak RSS is process-wide. For the '
        'tolerance trial start each run in a separate process. For the normal '
        'tests group the first four methods and the last two separately, one '
        'fresh process per grid and material in each group. Wall and process CPU '
        'seconds include the complete solve. In the second experiment they also '
        'include the discrete tensor symmetry audit.','',
        '## Iteration tolerance','',
        'Keep the original nearest-triangle unit normal. The first tolerance '
        'is the ordinary direct-frequency tolerance, the second changes only '
        'the polarization iteration. Use a fixed transmitter and evaluate every '
        'requested receiver directly.','',
        '| material / k₀a | grid | requested | iterations | residual | worst dB | leakage | wall s | CPU s | peak MiB |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    with (ROOT/'interface_misses.csv').open('w',encoding='utf-8',newline='') as stream:
        sink = csv.writer(stream,lineterminator='\n')
        sink.writerow(('material','ka','grid','method','tolerance','az','el','channel','weak','dB','error_m'))
        for r in tolerances:
            key = r['kind'],r['ka'],r['cells']
            d = r['detail']
            s,score = assess(r,truth[key[:2]])
            detail(sink,r,s)
            text.append(f"| {key[0]} / {key[1]:g} | {key[2]} | {r['tolerance']:.2g} | "
                        f"{d['max_iterations']} | {d['relative_residual']:.5g} | {score} | "
                        f"{s['max_leakage_m']/s['peak_m']:.4g} | {r['wall']:.3f} | "
                        f"{r['cpu_s']:.3f} | {r['peak_MiB']:.1f} |")
            if r['requested'] is None:
                u = groups[key]['closest']
                assert abs(field(r)-field(u)).max()<2.e-12*s['peak_m']
        text += [
            '','## Local interface direction','',
            'Each method uses the same clipped volume fractions and the same '
            'laminate formula. Only the normal input changes. Test the full '
            'discrete contrast tensors under the 24 signed cyclic permutations '
            'of the input sphere. Point is the largest entrywise mismatch '
            'relative to the largest coefficient. Integral measures the largest '
            'entry of the traceless part of each summed tensor relative to the '
            'largest summed entry. A negligible integral defect alone cannot '
            'guarantee a small radiation error. Normal CPU time is in milliseconds.','',
            '* Closest uses the face selected by Euclidean projection of the cell center. '
            'At an edge or vertex several faces can be tied.',
            '* Gradient takes centered differences of the fill fractions with air padding.',
            '* Shift differentiates the clipped fractions after moving the grid '
            'by ±1e−5 cells. The limiting derivative gives the oriented area vector.',
            '* Average sets the normal to zero and therefore mixes the two tensors linearly.',
            '* Area clips each triangle inside the open cell and sums its vector area.',
            '* Moment integrates the dyad of the normal by the same clipping and '
            'uses the eigenvector of the largest eigenvalue. If the largest two '
            'eigenvalues tie, use the average.','',
            '| material / k₀a | grid | normal | point | integral | worst dB | over 3 dB | leakage | field error | normal ms | wall s | CPU s | peak MiB |',
            '|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for key,group in groups.items():
            for method,r in group.items():
                y = truth[key[:2]]
                s,score = assess(r,y)
                detail(sink,r,s)
                p = r['audit']
                text.append(f"| {key[0]} / {key[1]:g} | {key[2]} | {method} | {p['point_error']:.4g} | "
                            f"{p['integral_error']:.4g} | {score} | {s['over_3dB']}/{s['weak_over_3dB']} | "
                            f"{s['max_leakage_m']/s['peak_m']:.4g} | {s['all_complex_peak']:.5g} | "
                            f"{1000*r['norm_cpu']:.3f} | {r['wall']:.3f} | {r['cpu_s']:.3f} | {r['peak_MiB']:.1f} |")
        if public:
            verify_installed(text,sink,groups,truth,tolerances)
    case = groups['weak',.02,18]
    largest = lambda name: case[name]['score']['weak_worst_dB']
    text += [
        '',f"At 18 cells the weak-channel maximum was {largest('closest'):.5g} dB "
        f"using the nearest face, {largest('gradient'):.5g} with centered differences "
        f"and {largest('area'):.5g} using clipped surface area. The tighter iteration "
        'alone did little. The two discrete normal integrations and the centered '
        'difference preserve the input symmetry to much higher precision here. '
        'A shape without that symmetry is a separate test.','',
        '## Repeat from the tool directory','',
        'Use the surface and volume modules at `5b9972f` to reconstruct the '
        'original nearest-face behavior. The second group also requires Zig 0.13.0 '
        'and a Linux x64 host for the experimental area code. Neither the native '
        'experiment nor the optional high precision package is needed to rescore.','',
        '```bash',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
        'mkdir -p scratch/base',
        'git archive 5b9972f -- fullwave | tar -xf - -C scratch/base',
        'export PYTHONPATH="$PWD/scratch/base:$PWD"',
        'for i in {0..15}; do nice -n 19 python -P -m checks.transparent_cells "$i" || exit; done >results/transparent_cells.jsonl',
        'for i in {0..10}; do nice -n 19 python -P -m checks.interface_probe "$i" || exit; done >results/interface_probe.jsonl',
        'zig cc -target x86_64-linux-gnu.2.28 -march=x86_64 -std=c11 -O3 -ffp-contract=off -fno-math-errno -Wall -Wextra -Werror -shared -s -fPIC checks/section.c -o scratch/section.so -lm',
        'for i in {0..10}; do nice -n 19 python -P -m checks.section_probe "$i" || exit; done >results/section_probe.jsonl',
        'unset PYTHONPATH']
    if public:
        text += [
            'mkdir -p scratch/gradient_control',
            'git archive 1059fb6 -- fullwave | tar -xf - -C scratch/gradient_control',
            'export PYTHONPATH="$PWD/scratch/gradient_control:$PWD"',
            'for i in {0..15}; do nice -n 19 python -P -m checks.transparent_cells "$i" || exit; done >results/transparent_gradient.jsonl',
            'unset PYTHONPATH']
    text += ['python -m checks.interface_report'+(' --public' if public else ''),'```','']
    (ROOT/'INTERFACE.md').write_text('\n'.join(text),encoding='utf-8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('--public',action='store_true')
    write(**vars(p.parse_args()))
