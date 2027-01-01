"""Summarize interleaved old/new assembly projections on complete solves."""
from pathlib import Path

import numpy as np

from .combined import cfg
from .metrics import score
from .rocket_report import read


ROOT = Path('results')


def panel(p):
    a,b = p['legacy'],p['release']
    full = p['height']*p['width']
    assert p['cells']>0 and p['err']==0.
    assert full==a['integrated_entries']==b['integrated_entries']+b.get('entries_saved',0)
    assert a['wall']>0 and b['wall']>0
    return [a['wall'],b['wall'],a['cpu'],b['cpu'],a['times']['assembly'],b['times']['assembly'],
            a['times']['reduction'],b['times']['reduction'],full,b.get('entries_saved',0)]


def summary(title,rows):
    matrix = np.array([panel(r) for r in rows])
    x,y,u,v,a,b,c,d,whole,saved = matrix.sum(0)
    wins = sum(matrix[:,0]>matrix[:,1])
    return (f"| {title} | {len(rows)} | {wins} | {whole/1.e6:.3f} | {100*saved/whole:.2f}% | "
            f"{x:.4f} | {y:.4f} | {x/y:.3f}× | {u:.4f} | {v:.4f} | {u/v:.3f}× | "
            f"{a:.4f} | {b:.4f} | {c:.4f} | {d:.4f} |")


def main():
    runs = read(ROOT/'paired_cpu.jsonl')
    cpu, = {r['cpu'] for r in runs}
    assert len(runs)==4
    out = ['# Two projection methods on each physical strip','',
        'In [complete sweeps](COMBINED.md) even the factorization time can change substantially '
        'between identical input matrices. Here both paths see every directly evaluated '
        'rectangle on the same run. Alternate the order on successive calls and repeat '
        'in the opposite order. Use all release panels for the final solve.','',
        f'Linux x64 on {cpu}, four-core quota, four native and BLAS workers. '
        'Each process remeshes the 100 inch GRIM rocket at 4 GHz and computes all fields '
        'at 360 equatorial looks. PEC uses axial survey settings. The impedance case uses '
        '100 + 15j Ω and packed reciprocal factors on disk. Both use the controls and mesh '
        'ordering from [the complete sweeps](COMBINED.md). '
        'See [raw fields and paired timings](paired_cpu.jsonl).','',
        '## End-to-end verification cost','',
        'Includes both passes, verification copies and matrix comparisons. '
        'Peak resident MiB therefore includes the extra reference. '
        'The matrix comparison is exact at single precision before compression. '
        'Witness measures the largest absolute change in double check sums. '
        'The last columns give the maximum VV and HH discrepancies on each side of '
        '−40 dB from the peak of the stored reference and the maximum absolute '
        'difference divided by that peak. Neither reference establishes physical accuracy.','',
        '| Path | First | DOF | s | CPU s | MiB | Entries checked | Max entry Δ | Witness | Band dB | Weak dB | ΔF |',
        '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in runs:
        assert r['system']=='linux' and r['threads']==4 and r['ghz']==4. and r['case']=='paired_cpu'
        x = np.asarray(r['field']).view(complex)
        _,ref = cfg(r['medium'],'survey',4.)
        assert x.shape==ref.shape==(360,4) and np.isfinite(x).all()
        s = score(x[:,:2],ref[:,:2])
        for k in ('worst_dB','weak_worst_dB','relative_complex_peak'):
            np.testing.assert_allclose(s[k],r[k],atol=1.e-12)
        group = r['panels']
        for i,z in enumerate(group):
            assert z['i']==i and z['forward']==((i%2==0)!=r['reverse'])
        first = 'release' if r['reverse'] else 'legacy'
        out.append(f"| {r['medium']} | {first} | {r['details']['dof']} | {r['wall_s']:.3f} | "
                   f"{r['cpu_s']:.3f} | {r['peak_MiB']:.1f} | {sum(p['cells'] for p in group)} | "
                   f"{max(p['err'] for p in group):.6g} | {max(p['witness'] for p in group):.5g} | "
                   f"{s['worst_dB']:.6g} | {s['weak_worst_dB']:.6g} | {s['relative_complex_peak']:.6g} |")
    out += ['','## Paired wall and process times','',
        'Sum over calls to the direct rectangular integrator. Legacy selects rows '
        'through a full sparse slice and folds one sector at a time. Release uses the '
        'automatic source cache, signed projection and current pairing thresholds. '
        'In both passes use the original far kernel. Wall seconds include local setup, '
        'workers, temporary memory and reduction. They exclude comparison, copying, '
        'interpolation, compression and solution. Integrate and fold are the measured '
        'parts of wall seconds. M counts legacy physical entries in millions. Wins '
        'counts calls with less release wall time. Individual calls are sensitive to '
        'cache state and host load. First indicates which path runs before the other '
        'on each pair. Each physical rectangle appears twice in the totals.','',
        '| Group | Calls | Wins | M | Skipped | Legacy s | Release s | Gain | Old CPU | New CPU | Gain | Old integrate | New integrate | Old fold | New fold |',
        '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for name in ['pec','skin']:
        a,b = [r for r in runs if r['medium']==name]
        assert a['reverse']!=b['reverse']
        p,q = a['panels'],b['panels']
        for left,right in zip(p,q,strict=True):
            for k in ('height','width','cells'):
                assert left[k]==right[k]
        rows = p+q
        out.append(summary(name,rows))
        for part in ('legacy first','release first','paired currents','all rows'):
            subset = [r for r in rows if
                (r['forward']==(part=='legacy first') if part.endswith('first') else
                 bool(r['release'].get('entries_saved',0))==(part=='paired currents'))]
            if subset and len(subset)<len(rows):
                out.append(summary(name+' '+part,subset))
    out += ['','## Repeat in tools/FULL_WAVE','',
        '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
        'mkdir -p scratch','(','for q in pec skin; do',
        ' python -m checks.paired_cpu "$q" || exit',
        ' python -m checks.paired_cpu "$q" --reverse || exit',
        'done',') >results/paired_cpu.jsonl','python -m checks.paired_cpu_report','~~~','']
    (ROOT/'PAIRED_CPU.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    main()
