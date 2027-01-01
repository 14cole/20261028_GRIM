"""Check and summarize rank changes after a real range search."""
from collections import defaultdict
from statistics import median

import numpy as np

from .metrics import score
from .real_range import CASES,METHODS
from .bem_report import ROOT
from .rocket_report import read


def control_rows(ref):
    rows = ['| GHz | Currents | Columns | Wall s | CPU s | MiB | Residual |',
            '|---:|---:|---:|---:|---:|---:|---:|']
    for ghz,r in ref.items():
        assert r['case']=='real_control' and r['max_residual']<1.e-9
        rows.append(f"| {ghz:g} | {r['dof']:,} | {r['columns']} | {r['wall_s']:.3f} | "
                    f"{r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | {r['max_residual']:.4g} |")
    return rows


def blocks(rows,ref):
    groups = defaultdict(list)
    for r in rows:
        assert r['case']=='real_block' and r['tol']==4.5e-6 and r['batch']==96
        if r['rank']:
            assert r['bound']<=r['tol'] and r['rank']<=r['limit']
        else:
            assert r['ratio']==1. and r['relative']==0.
        groups[r['ghz'],r['block'],r['method']].append(r)
    result = ['| GHz | Block | Method | Shape | Rank | Storage % | Wall s | CPU s | Project CPU s | MiB | Error | Largest entry Δ |',
              '|---:|:---|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
    assert len(groups)==len(ref)*len(METHODS)*len(CASES)
    for g in ref:
        for i,(level,a,b) in enumerate(CASES):
            for method in METHODS:
                trials = groups[g,i,method]
                assert sorted(r['trial'] for r in trials)==[0,1,2]
                m,n = trials[0]['shape']
                rank, = {r['rank'] for r in trials}
                wall,cpu = (median(r[k] for r in trials) for k in ('wall_s','cpu_s'))
                ram,error,peak,share = (max(r[k] for r in trials) for k in ('peak_MiB','relative','peak','ratio'))
                proj = median(r['stages'].get('project',0.) for r in trials)
                result.append(f"| {g:g} | {a},{b} of {2**level} | {method} | {m} × {n} | "
                              f"{rank or 'full'} | {100*share:.2f} | {wall:.4f} | "
                              f"{cpu:.4f} | {proj:.4f} | {ram:.1f} | {error:.4g} | {peak:.4g} |")
    return result


def sectors(rows,ref):
    groups = defaultdict(list)
    for r in rows:
        assert r['case']=='real_factor' and r['batch']==96 and r['tol']==1.e-5 and r['leaf']==1024
        control = ref[r['ghz']]
        assert r['columns']==control['columns'] and r['dof']==control['dof']
        test = np.array(r['projected']).view(complex)
        target = np.array(control['reference']).view(complex)
        assert len(test)==len(target)==r['columns']
        for k,val in score(test,target).items():
            np.testing.assert_allclose(r[k],val,rtol=1.e-10,atol=1.e-13)
        groups[r['ghz'],r['method']].append(r)
    assert len(groups)==len(ref)*len(METHODS)
    result = ['| GHz | Method | Root ranks | Wall s | CPU s | Project CPU s | CPU ratio | MiB | Factors MB | Residual | Band dB | Weak dB | ΔF |',
              '|---:|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for g in ref:
        base = median(r['cpu_s'] for r in groups[g,'complex'])
        for method in METHODS:
            trials = groups[g,method]
            assert sorted(r['trial'] for r in trials)==[0,1,2]
            root, = {tuple(r['tree'][0].get('rank',[])) for r in trials}
            label = ' × '.join(map(str,root)) if root else 'full'
            wall,cpu = (median(r[k] for r in trials) for k in ('wall_s','cpu_s'))
            proj = median(r['stages'].get('project',0.) for r in trials)
            peak,mb,res,band,weak,delta = (max(r[k] for r in trials) for k in (
                'peak_MiB','storage_bytes','max_residual','worst_dB','weak_worst_dB','relative_complex_peak'))
            result.append(f"| {g:g} | {method} | {label} | {wall:.3f} | {cpu:.3f} | {proj:.3f} | "
                          f"{base/cpu:.3f} | {peak:.1f} | {mb/1.e6:.2f} | {res:.4g} | "
                          f"{band:.5g} | {weak:.5g} | {delta:.4g} |")
    return result


def main():
    controls,block_runs,factor_runs = [read(ROOT/f'range_{k}.jsonl') for k in ['control','blocks','sector']]
    cpu, = {r['cpu'] for r in controls+block_runs+factor_runs}
    assert all(r['threads']==1 and r['system']=='linux' for r in controls+block_runs+factor_runs)
    ref = {r['ghz']:r for r in controls}
    assert len(ref)==len(controls)==2 and set(ref)=={2.,3.}
    result = ['# Can the row basis use only real arithmetic?','',
       'The [first profile](compression_profile.jsonl) identified range projection and '
       'the update of the residual as the main costs for a large rectangle. Repeat on '
       'the largest sector of the survey mesh of the 100 inch finned conductor. '
       'Order supports by the longest axis. Sweep 360 monostatic equatorial angles. '
       'Retain the active incident columns after symmetry folding and the independent '
       'linear combination test.','',
       '* Complex uses the usual random signed sketches and Householder QR on the complex strip A.',
       '* Real uses the same range algorithm on the interleaved real and imaginary columns. '
       'One real basis Q approximates both. Adjacent columns of the short matrix are recombined as complex pairs.',
       '* Plane first divides rows by exp(±ikz), choosing the sign from the order of the two '
       'intervals and z along the long axis. Restore that phase in the left basis.',
       '* Moment instead rotates each row by half the argument of the sum of squared '
       'complex values over regularly spaced columns, favoring the real axis. Restore it after compression.','',
       'Retain both final factors in complex64. Real projections save multiplication work '
       'per column of Q. They can require more columns for oscillatory waves. A larger '
       'rank can increase factor storage or force a dense fallback.','',
       f'Linux x64, {cpu}, one low-priority worker and one BLAS thread sharing a four-core '
       'quota with other runs. Each comparison uses three trials in varying order. Times '
       'are medians. Project measures CPU inside the projection and update, including '
       'the norm and all passes. Errors and peak RSS use maxima. RSS includes the dense '
       'input and the additional validation work in the same process.','',
       '## Whole sector with a direct factor','',
       'Factor the entire ordered sector and evaluate all retained columns. One process '
       'per trial, starting after the matrix read and permutation. Use leaves at 1,024, '
       'up to 38% rank at each square join, 96 columns per range increment and 1e−5 '
       'relative tolerance without trimming the final increment. CPU ratio is complex '
       'time divided by trial time. Root ranks are upper and lower. Residual is the '
       'largest relative column norm against the uncompressed double matrix. '
       'For each active excitation use its receiving test on this one sector. Compare '
       'with a double dense solve of the same meshed problem. Band extends to −40 dB '
       'of this sector peak. Weak means lower. ΔF is the largest absolute complex '
       'difference divided by peak. These responses are partial contributions before '
       'adding other symmetry sectors.','',*sectors(factor_runs,ref),'',
       '## Separate rectangles','',
       'Number groups from zero. Use tolerance 4.5e−6, batch 96 and the usual final '
       'trim with a common storage limit of 78%. On failure retain the full single '
       'matrix. The error then vanishes and time includes the rejected work. '
       'Reconstruct each accepted product in complex128 and compare with the complete '
       'complex64 input. Error is relative Frobenius norm. Largest entry Δ divides the '
       'maximum absolute change by the largest absolute entry. Use one process per frequency, '
       'so RSS includes previous rectangles.','',*blocks(block_runs,ref),'',
       '## Dense controls','',
       'Fresh process per frequency. Include meshing, preparation, assembly, dense complex128 '
       'factorization, substitution and saving the physical inputs. Check all residuals '
       'after the timer. The reference arrays and tested responses are stored in '
       '[the controls](range_control.jsonl) and [the tests](range_sector.jsonl).','',
       *control_rows(ref),'','## Reproduce from tools/FULL_WAVE','',
       'To rescore archived data run only the last line.','',
       '~~~bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1',
       'for g in 2 3; do nice -n 19 python -m checks.real_range prepare --ghz "$g" || exit; done >results/range_control.jsonl',
       'for g in 2 3; do nice -n 19 python -m checks.real_range blocks --ghz "$g" --repeat 3 || exit; done >results/range_blocks.jsonl',
       '(']
    for r in factor_runs:
        result.append(f"  nice -n 19 python -m checks.real_range factor --ghz {r['ghz']:g} "
                      f"--trial {r['trial']} --methods {r['method']} || exit")
    result += [') >results/range_sector.jsonl','python -m checks.real_range_report','~~~','']
    (ROOT/'REAL_RANGE.md').write_text('\n'.join(result),encoding='utf8')


if __name__=='__main__':
    main()
