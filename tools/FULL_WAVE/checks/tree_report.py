"""Print checks for each physical-operator replay and aggregate the profile."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median
from .rocket_report import read


def write(build,files):
    inputs = [r for f in build for r in read(f)]
    all_rows = [r for f in files for r in read(f)]
    rows = [r for r in all_rows if r['case']=='tree']
    assert all(r['threads']==4 and r['cpu']==rows[0]['cpu'] for r in inputs+all_rows)
    lines = ['# Replaying a full physical symmetry sector','',
         f"Linux x64, {rows[0]['cpu']}, four-core quota, four native and BLAS threads. "
         'Every run starts a fresh process. Use the 100 inch assembly rocket at survey '
         'resolution with 100 + 15j Ω. Save the largest D4 sector before recompression '
         'or factorization. This includes both electric and magnetic currents, all '
         'diagonal and rectangular blocks, the independent projection, transmit '
         'vectors and receive rows. Each trial uses these same arrays. Storage for '
         'the archive is additional to solver RAM. It is for testing only.','',
         '## Freeze and reload','',
         'Call the production axial assembly. The time columns include the mesh, all '
         'symmetry sectors, source and receive preparation. Exclude file I/O and '
         'the following check. Compare the original and reloaded operators on 12 '
         'seeded test vectors, first by full products, then by comparing the signed '
         'projection with separately integrated rows. Restore error is a relative '
         'Frobenius norm. Projection error is the maximum difference in 2-norm '
         'relative to the full result in each column. Peak MiB includes verification.','',
         '| GHz | All | Sector | Leaf | Input MB | RHS | Wall s | CPU s | MiB | Restore error | Projection error |',
         '|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for r in inputs:
        lines.append(f"| {r['ghz']:g} | {r['unknowns']:,} | {r['n']:,} | {r['leaf']} | {r['tree_bytes']/1e6:.2f} | "
                     f"{r['columns']} | {r['direct_s']:.3f} | {r['direct_cpu_s']:.3f} | {r['peak_MiB']:.1f} | "
                     f"{r['roundtrip']:.4g} | {r['independent_defect']:.4g} |")
    lines.extend(['','## Factorization and solves','',
        'Current reproduces the solver at 90275f8 with a 1,536-current minimum '
        'for packed LDLᵀ. The profiled repeat measures cumulative '
        'function time with cProfile. Plain omits the protected row interpolant. '
        'Adaptive adjusts batch sizes to the observed decay of the projected residual. '
        'Tri and svd3 try [column bands](BANDS.md) for sufficiently large wide stacks. '
        'The trials still attempt row interpolation first. A rejected band falls '
        'back on an intact copy. Quarter first merges four groups of strips when '
        'at least eight strips are available. Qsvd uses the same partition with svd3 '
        'on the nearest quarter only. See also the [isolated join](CHAIN.md). '
        'The size and shape gates can suppress a trial completely. The table '
        'after the error checks counts actual attempts.','',
        'Total excludes reading inputs, computing the unprojected residual and '
        'writing results. Combine, expand, LU and join are portions of factor time. '
        'LU includes packed LDLᵀ. Solve includes the independent projection check. '
        'MiB is process peak before reopening the source. Factor MB counts only '
        'persistent factor arrays.','',
        '| GHz | Method | Total s | CPU s | Combine s | Expand s | LU s | Join s | Solve s | Rank | Factor MB | MiB |',
        '|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for r in rows:
        p, = r['profile']
        a = p['times']
        lines.append(f"| {r['ghz']:g} | {r['label']} | {r['method_s']:.3f} | {r['method_cpu_s']:.3f} | "
                     f"{a['combine']:.3f} | {a['expand']:.3f} | {a['lu']:.3f} | {a['join']:.3f} | "
                     f"{r['solve_s']:.3f} | {r['max_rank']} | {r['factor_bytes']/1e6:.2f} | {r['factor_peak_MiB']:.1f} |")
    lines.extend(['','## Error on every excitation','',
        'Take an evenly spaced subset of the nonzero polarization and lift columns '
        'of the 360-look cut after angular symmetry. Check all currents against all '
        'stored matrix rows in complex double. Full is the largest relative residual '
        'over those columns. Projected uses the independent directly integrated '
        'witness rows. Defect is the difference between the two matrix actions under '
        'the projection. Normalize each by the norm of the corresponding full '
        'weighted right-hand side. The stored input already includes assembly '
        'approximations. MiB here includes the second copy used in the checks.','',
        'Compare with current using the maximum relative 2-norm change in currents '
        'and the change of each complex reaction with its matching receive column. '
        'The last two dB columns split the reactions at −40 dB relative to their '
        'peak. These are individual sector contributions. They do not determine '
        'the RCS without all sectors.','',
        '| GHz | Method | Full | Projected | Defect | Δ current | Δ reaction / peak | Worst dB | Weak worst dB | MiB |',
        '|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for r in rows:
        lines.append(f"| {r['ghz']:g} | {r['label']} | {r['full_residual']:.4g} | {r['projected']:.4g} | "
                     f"{r['independent_defect']:.4g} | {r['current_change']:.4g} | {r['relative_complex_peak']:.4g} | "
                     f"{r['worst_dB']:.4g} | {r['weak_worst_dB']:.4g} | {r['peak_MiB']:.1f} |")
    for r in all_rows:
        if r['case']=='refused':
            lines.append(f"* {r['ghz']:g} GHz {r['label']} refused at {r['seconds']:.2f} s, "
                         f"{r['peak_MiB']:.1f} MiB. {r['reason']}")
    lines.extend(['','## Operation counts','',
          'Rows shows the smallest permitted height for a band trial, and aspect '
          'the required ratio of width to height. The two pairs of counts give '
          'successful and attempted band and row interpolation calls. A successful '
          'local compression does not imply a smaller final rank. The last columns '
          'describe the resulting factor tree.','',
          '| GHz | Method | Rows | Aspect | Bands | Row interpolation | Dense leaves | Largest leaf | Joins |',
          '|---:|:---|---:|---:|---:|---:|---:|---:|---:|'])
    for r in rows:
        methods = [v['method'] for v in r['reductions'] if v['method'] not in ('original','adaptive')]
        accepted = sum(not v.endswith('-miss') for v in methods)
        a = r['profile'][0]
        d = r['row_id']
        lines.append(f"| {r['ghz']:g} | {r['label']} | {r['minrows']} | {r['shape_ratio']:g} | "
                     f"{accepted}/{len(methods)} | {d['accepted']}/{d['attempts']} | "
                     f"{a['dense_blocks']} | {a['largest_dense']:,} | {a['joins']} |")
    if any(r['variant'].startswith('dense') for r in rows):
        lines.extend(['','## Additional factor and kernel trials','',
            'Dense25, dense5 and dense10 expand subtrees with at most 2,500, 5,000 '
            'and 10,000 currents before recompression and attempt a direct reciprocal '
            'factorization. DenseAuto uses the last limit when the sum of the ranks '
            'of the original upper strips is at least 0.19 times the node size. '
            'LDL lowers the packed factor threshold to 768. LU uses full pivoted '
            'storage at all leaves.','',
            'Panels, medium and wide use blocked LU width 192 and substitution widths '
            '128, 256 and 768. Single and column set the complex product work limit '
            'to 1,280 and 96 million terms per BLAS call. Production uses 320 million '
            'for these calls. This is a change to tiling only. Svd2 allows svd3 '
            'bands starting at 480 rows and aspect 1.8. Qsvd480 lowers only the '
            'minimum stack height of qsvd.',''])
        for g in sorted({r['ghz'] for r in rows}):
            controls = [r['method_s'] for r in rows if r['ghz']==g and r['variant']=='current'
                        and not r.get('instrumented')]
            if controls:
                lines.extend([f"At {g:g} GHz, {len(controls)} unprofiled current runs gave "
                        f"{min(controls):.2f} to {max(controls):.2f} s, median {median(controls):.2f} s. "
                        'Do not use the fastest individual observation to select a kernel.',''])
    sequence = [r for r in rows if r['label'].startswith(('r1-','r2-','r3-'))]
    if sequence:
        lines.extend(['## Repeated comparisons','',
            'Repeat with separate processes, first in the order below, then in reverse, '
            'then in a third order. Use these repeats for the aggregate timings. '
            'Packed256 and packed768 combine the smaller LDL threshold with medium '
            'and wide, respectively. Show medians for CPU and factor storage, '
            'maxima for errors and peak memory. Each of these trials is also in '
            'the individual tables above.','',
            '| GHz | Method | Passes | Minimum s | Median s | Maximum s | CPU s | Factor MB | MiB | Full residual | Weak worst dB |',
            '|---:|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
        for g,method in dict.fromkeys((v['ghz'],v['variant']) for v in sequence):
            group = [r for r in sequence if (r['ghz'],r['variant'])==(g,method)]
            times = [r['method_s'] for r in group]
            lines.append(f"| {g:g} | {method} | {len(times)} | {min(times):.2f} | {median(times):.2f} | "
                         f"{max(times):.2f} | {median(r['method_cpu_s'] for r in group):.2f} | "
                         f"{median(r['factor_bytes'] for r in group)/1e6:.2f} | "
                         f"{max(r['factor_peak_MiB'] for r in group):.1f} | "
                         f"{max(r['full_residual'] for r in group):.3g} | {max(r['weak_worst_dB'] for r in group):.4g} |")
        lines.extend(['','### Which change to keep','',
            'Try the 768-current LDLᵀ threshold on independent full sweeps. It reduced '
            'the median factor storage and elapsed time for the repeated physical '
            'sector test. Its largest weak difference stayed below 0.002 dB. '
            'The process peak was essentially unchanged. Neither the wider nor the '
            'narrower solve panels improved the LDL median. Expanding early under '
            'dense25 saved a little more factor storage at a cost in time. '
            'Quarter grouping did not reduce storage. These results do not establish '
            'the best setting on a different geometry, material or processor.',''])
    for r in rows:
        if 'profiled_functions' not in r:
            continue
        lines.extend(['',f"## Profile at {r['ghz']:g} GHz",'',
               'Inclusive times overlap for nested calls. Keep the first dozen named '
               'solver functions. The profile itself affects run time. The same '
               'row above gives its memory and solution checks.','',
               '| Module | Function | Calls | Inclusive s | Exclusive s |',
               '|:---|:---|---:|---:|---:|'])
        for item in r['profiled_functions'][:12]:
            lines.append(f"| {item['module']} | `{item['name']}` | {item['calls']:,} | "
                         f"{item['elapsed_s']:.3f} | {item['own_s']:.3f} |")
    lines.extend(['','## Reproduce from tools/FULL_WAVE','',
         'Keep the same ordering within each group to preserve the reference reactions. '
         'Omit all but the last command to print the report from the raw data.','',
         '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
         'python -m unittest checks.test_tree_data'])
    for file in build:
        r, = read(file)
        lines.append(f"python -m checks.tree_data {r['path']} --ghz {r['ghz']:g} --kind {r['kind']} "
                     f"--leaf {r['leaf']} --sector {r['sector']} --count {r['columns']} >{file}")
    for file in files:
        lines.append('(')
        for r in read(file):
            profile = ' --profile' if r.get('instrumented') else ''
            lines.append(f"  python -m checks.tree_replay {r['path']} {r['variant']} --label {r['label']} "
                   f"--batch {r['batch']} --shape {r['shape_ratio']:g} --minrows {r['minrows']}{profile} || exit")
        lines.append(') >'+file)
    lines.extend(['python -m checks.tree_report '+' '.join(files)+' --build '+' '.join(build),'~~~',''])
    Path('results/TREES.md').write_text('\n'.join(lines),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='+')
    p.add_argument('--build',nargs='+',required=True)
    write(**vars(p.parse_args()))
