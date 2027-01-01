"""Repeat per-rectangle integration and right contraction comparisons."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median

from .rocket_report import read


ROOT = Path('results')


def split(rows,predicate):
    groups = []
    for r in rows:
        if predicate(r):
            groups.append([])
        groups[-1].append(r)
    return groups


def command(r,short):
    name = 'tiling' if short else 'condense'
    cmd = f"python -m checks.{name}_trial"
    if r['old']:
        cmd += ' --old'
    for k in ('kind','ghz','leaf','offset','level'):
        cmd += f" --{k} {r[k]}"
    if short:
        return cmd+f" --width {r['width']} --cap {r['cap']}"
    if r['requested']:
        cmd += ' --blocks '+' '.join(map(str,r['requested']))
    return cmd+f" --tolerance {r['tolerance']}"


def tiles(rows):
    data = split(rows,lambda r:r['iteration']==0)
    lines = ['## Reusing the support of adjacent currents','',
        'Rows integrates short slabs and partitions test rows between workers. '
        'Cluster orders test rows with a k-d tree first. Columns assigns disjoint '
        'source columns per worker, keeping the original test slab. Tiles uses '
        'contiguous source leaves spanning the full test interval. Every source '
        'orbit stays intact. Joint combines tiles and clustering. '
        'Run rows at each end of the sequence. Divide their median wall time by '
        'the trial wall time. Time integration and signed reduction only, before '
        'any rank selection. The times include work to prepare individual panels. '
        'The common geometry, support points and worker-pair counts are outside the timer. '
        'These are direct interactions. No far interpolation is attempted.','',
        'The lower bound counts distinct physical test triangles times distinct '
        'physical source triangles. Pairs counts the work over the actual worker '
        'calls, including repetitions. Check every projected entry against the '
        'first run. Block and sketch report the largest relative Frobenius difference '
        'over all symmetry sectors. For reciprocal systems the full sketch is a '
        'separate operation and is omitted here. MiB is process peak through scoring, '
        'including the original comparison blocks and any preceding trials in the '
        'same rectangle.','']
    for j,g in enumerate(data,1):
        first = g[0]
        h = first['parameters']
        assert g[-1]['method']==first['method']=='rows'
        assert all(h==r['parameters'] and r['minimum']==first['minimum'] and
                   h['rows']*h['columns']==r['entries'] and r['pairs']>=r['minimum'] for r in g)
        ref = median([g[0]['wall_s'],g[-1]['wall_s']])
        lo,hi = h['interval']
        lines += [f"### {j}. {first['kind']} at {first['ghz']:g} GHz",'',
            f"{h['dof']:,} currents, leaf {h['strip']} of {h['strips']} from zero. "
            f"Source leaves [{lo}, {hi}). {h['rows']:,} × {h['columns']:,} entries. "
            f"The lower bound is {first['minimum']:,} triangle pairs.",'',
            '| Layout | Slabs | Calls | Pairs | Multiple | Integrate s | Reduce s | CPU s | Wall s | Ratio | MiB | Block | Sketch |',
            '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
        for r in g:
            test = f"{r['probe']:.4g}" if r['sketch'] else '–'
            t = r['times']
            lines.append(f"| {r['method']} | {r['slabs']} | {r['calls']} | {r['pairs']:,} | "
                f"{r['pairs']/r['minimum']:.3f} | {t['assembly']:.3f} | {t['reduction']:.3f} | "
                f"{r['worker_s']:.3f} | {r['wall_s']:.3f} | {ref/r['wall_s']:.3f} | "
                f"{r['peak_MiB']:.1f} | {r['worst']:.4g} | {test} |")
        lines.append('')
    return lines,[command(g[0],True) for g in data]


def contraction(rows):
    data = split(rows,lambda r:r['case'] in ('setup','no_split'))
    lines = ['## Avoiding the expansion of the far part','',
        'Integrate the near end N of one sibling and use the [split check](SPLIT.md) '
        'to get the distant product L R. Subscripts in the source are zero based. '
        'Expand forms the ordinary wide [N, L R] and reduces its range. '
        'For QR write Rᵀ = U T with U orthonormal and reduce [N, L Tᵀ]. '
        'Multiply the last columns of the result by Uᵀ. For Gram compute '
        'C C* = R R* + δ I in double precision. Compress [N, L C] and '
        'multiply its far part on the right by C⁻¹ R, using a triangular solve. '
        'The last transform is contractive in exact arithmetic. The diagonal '
        'regularization can include extra directions in the small matrix. '
        'A 32 suffix requests single precision for the final product and for QR. '
        'All methods store single precision factors.','',
        'Keep the strip if the range passes at 0.45 times the stated tolerance. '
        'For the experiment additionally reconstruct each stored product in double '
        'precision and require an error of at most half the tolerance. The reference '
        'is the single precision rectangle after projection and expansion, before '
        'any range reduction. Compare Frobenius norms. This tests compression only. '
        'A no-fit result needs an alternative representation. A declined split '
        'needs direct integration. Neither has a compressed field error.','',
        'Time the compression, including formation of the right coordinates and '
        'lifting back to the full width. Exclude the initial integration, projection '
        'and subsequent scoring. Time and peak process RSS for preparing the inputs '
        'appear separately. This includes generating the mesh and choosing the '
        'interpolant. The setup errors use independent columns and verification '
        'rows on the distant part. MiB includes all prior work in each process.','',
        '| ID | Skin | GHz | Test leaf | Currents | Near quarters | Pivot rows | Held column | Held row | Setup s | MiB |',
        '|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    scores = []
    for j,g in enumerate(data,1):
        first = g[0]
        meta = f"| {j} | {first['kind']} | {first['ghz']:g} | {first['strip']} | {first['dof']:,} |"
        if first['case']=='setup':
            meta += (f" {first['q']} | {first['maximum_rank']} | {first['maximum_column_check']:.4g} | "
                     f"{first['maximum_row_check']:.4g} |")
        else:
            meta += ' No split | – | – | – |'
        lines.append(meta+f" {first['seconds']:.3f} | {first['peak_MiB']:.1f} |")
        for block in split(g[1:],lambda r:r['step']==0):
            r = block[0]
            scores += [f"### {j}. Sector {r['block']} at {r['ghz']:g} GHz",'',
                f"{r['m']:,} rows, {r['near']:,} direct and {r['far']:,} distant columns. "
                f"Right factor height {r['rank_width']:,}. Tolerance {r['tolerance']:g}.",'',
                '| Method | Rank | MB | Prep s | Range s | Lift s | CPU s | Wall s | MiB | Internal | Measured | Pass |',
                '|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---|']
            for x in block:
                time = f" {x['cpu_s']:.3f} | {x['wall_s']:.3f} | {x['peak_MiB']:.1f} |"
                if x['case']=='no_fit':
                    scores.append(f"| {x['method']} | – | – | – | – | – |"+time+' – | – | No fit |')
                    continue
                assert x['error']>=0. and x['accept']==(x['error']<=.5*x['tolerance'])
                scores.append(f"| {x['method']} | {x['rank']} | {x['stored_bytes']*1.e-6:.3f} | "
                    f"{x['prep_s']:.3f} | {x['range_s']:.3f} | {x['lift_s']:.3f} |"+time+
                    f" {x['internal']:.4g} | {x['error']:.4g} | {'yes' if x['accept'] else 'no'} |")
            scores.append('')
    return lines+['']+scores,[command(g[0],False) for g in data]


def write():
    a,b = read(ROOT/'tile_samples.jsonl'),read(ROOT/'condensed.jsonl')
    assert all(r['cpu']==a[0]['cpu'] and r['threads']==4 and r['system']=='linux' for r in a+b)
    first,aa = tiles(a)
    second,bb = contraction(b)
    assert len(aa)==len(bb)==6
    lines = ['# Dividing the physical rectangle','',
        f"Linux x64, {a[0]['cpu']}, four-core quota. Four native workers and four "
        'BLAS threads. Fresh process for each rectangle. Survey resolution on the '
        '100 inch rocket, using the historical mesh ordering. Loaded uses a '
        '100 + 15j ohm wall. PEC uses the combined field. A per-panel saving is '
        'only relevant to the portions of the matrix that use that layout. '
        'These differences measure matrix accuracy. They do not measure RCS.','',
        *first,*second,'## Repeat','',
        '~~~bash','mkdir -p scratch','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4']
    for name,commands in [('tile_samples',aa),('condensed',bb)]:
        lines += ['(',*['  '+cmd+' || exit' for cmd in commands],') >results/'+name+'.jsonl']
    lines += ['python -m checks.panel_report','~~~','']
    (ROOT/'PANELS.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    ArgumentParser().parse_args()
    write()
