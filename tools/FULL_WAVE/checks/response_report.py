"""Compare alternative child inverses using the independent stored operator."""
from argparse import ArgumentParser
from pathlib import Path
from statistics import median
from .rocket_report import read


def write(files):
    cases = [row for f in files for row in read(f)]
    cpu,threads,system,n,rhs = {(d['cpu'],d['threads'],d['system'],d['n'],d['columns']) for d in cases}.pop()
    assert all((d['cpu'],d['threads'],d['system'],d['n'],d['columns'])==(cpu,threads,system,n,rhs) for d in cases)
    joint = any(r['label'].startswith('join-') for r in cases)
    out = ['# Low-rank incident fields within a direct factor','',
           f'{system.capitalize()} x64 on {cpu}, four-core quota, {threads} threads. Each row starts a fresh '
           f'process, reloads the same {n:,}-unknown physical sector from the [tree study](TREES.md) and '
           f'applies the resulting factors to the same {rhs} columns. The assembly of the frozen data, '
           'the reload and the separate full-row check are outside the factor and solve times. MiB is '
           'process high water through the solve. Factor size in MB uses decimal units.','',
           'At a symmetric join an upper rectangle Q V requires two inverse images, one for Q at the '
           'left child and one for Vᵀ on the right. For a descendant more distant from the join try '
           'approximating its input B by U W. Solve A X = U and expand X W. The closer child and '
           'the corrections between the children still act on all columns. This change is internal '
           'to factorization. The final incidence angles and checks remain the same.','',
           'Full skips the trial. Wide works on Bᵀ, tall on B. Left and right restrict wide to Q or Vᵀ '
           'respectively. Stop attempting compression before the expected cost exceeds the dense '
           'application. For a panel of k columns and n rows, let h be the factor storage in complex '
           'scalars divided by n. Limit the rank to floor(0.9 min(0.48k, kh/(h+3k))). '
           'Skip limits below 48. A rejected projection leaves the original solve available. The '
           'approximation uses the same measured residual as the main range finder. There is no '
           'scratch displacement or production memory accounting for these extra temporary arrays.','',
           '## Cost','',
           '| Label | Trial | Min rows | Local tol | Trials | Used | Rank / input | Reduce s | Lift s | All joins s | Total s | CPU s | MB | MiB |',
           '|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for d in cases:
        if d['case']=='refused':
            continue
        a = d['response']
        b = a['blocks']
        ok = [r for r in b if 'rank' in r]
        frac = f"{sum(r['rank'] for r in ok)}/{sum(r['cols'] for r in ok)}" if ok else '–'
        out.append(f"| {d['label']} | {a['mode']} | {a['minimum']} | {a['tolerance']:.2g} | {len(b)} | "
                   f"{len(ok)} | {frac} | {sum(r['reduce_s'] for r in b):.3f} | "
                   f"{sum(r['lift_s'] for r in ok):.3f} | {d['profile'][0]['times']['join']:.3f} | "
                   f"{d['method_s']:.3f} | {d['method_cpu_s']:.3f} | {d['factor_bytes']/1.e6:.1f} | {d['factor_peak_MiB']:.1f} |")
    out += ['','Rank / input sums over successful trials only. Time in all joins includes failed '
            'projections and lifts. Total covers factorization and substitution.','',
            '## Physical sector checks','',
            'Full residual uses all rows of the assembled strips and the maximum over the right '
            'sides. This check includes the change to the child solves but cannot detect errors '
            'in the initial strips. Compare currents and reactions with the original 1,536 threshold '
            'control. A single sector does not give the total far field. Use the joint peak of the '
            'reference reactions for the −40 dB floor.','',
            '| Label | Projected | Full residual | Worst column | Current change | Reaction Δ / peak | Worst dB | Weak worst dB |',
            '|:---|---:|---:|---:|---:|---:|---:|---:|']
    for d in cases:
        if d['case']=='refused':
            continue
        out.append(f"| {d['label']} | {d['projected']:.4g} | {d['full_residual']:.4g} | "
                   f"{d['worst_column']} | {d['current_change']:.4g} | {d['relative_complex_peak']:.4g} | "
                   f"{d['worst_dB']:.4g} | {d['weak_worst_dB']:.4g} |")
    for d in cases:
        if d['case']=='refused':
            out += ['',f"Stopped {d['label']} at {d['seconds']:.2f} s and {d['peak_MiB']:.1f} MiB. {d['reason']}"]
    groups = {}
    for r in cases:
        label = r['label']
        if r['case']=='refused' or not label.startswith(('join-','rsp-')) or label.count('-')<2:
            continue
        test = label.split('-')[0]+'-'+label.split('-')[-1]
        groups.setdefault(test,[]).append(r)
    if groups:
        out += ['','## Repeats in different orders','',
                'All variants attempt the same packed diagonal from 768 unknowns. The reference '
                'reaction above uses the archived threshold 1,536. The first set of exploratory '
                'runs is excluded from medians. Each row below uses the full set of labeled '
                'repeats in the first two tables. Time ratios can vary with host load.']
        if joint:
            out += ['','The second set (join) tries overwriting two reduced right sides by '
                    'BLAS subtraction and triangular solve. It retains the original response '
                    'inputs until both test products are formed. Reuse chooses in-place subtraction, '
                    'tall uses only the distant low-rank response and both applies the two changes.']
        out += ['','| Test | Runs | Median joins s | Median total s | Min–max s | Median CPU s | Peak MiB | Max full residual | Worst weak dB |',
                '|:---|---:|---:|---:|---:|---:|---:|---:|---:|']
        for test,gg in groups.items():
            times = [r['method_s'] for r in gg]
            out.append(f"| {test} | {len(gg)} | {median(r['profile'][0]['times']['join'] for r in gg):.3f} | "
                       f"{median(times):.3f} | {min(times):.3f}–{max(times):.3f} | {median(r['method_cpu_s'] for r in gg):.3f} | "
                       f"{max(r['factor_peak_MiB'] for r in gg):.1f} | {max(r['full_residual'] for r in gg):.4g} | "
                       f"{max(r['weak_worst_dB'] for r in gg):.4g} |")
    out += ['','## Reproduce','',
            'Use tools/FULL_WAVE. The first commands generate the frozen sector and control currents. '
            'Use the original processor dispatch and the historical tie order. '
            'Omit all but the final command to use committed measurements.','',
            '~~~bash','export OPENBLAS_NUM_THREADS=4 OMP_NUM_THREADS=4 MKL_NUM_THREADS=4',
            'python -m checks.tree_data scratch/tree4.npz --historical --ghz 4 --kind loaded --leaf 1280 --sector 2 --count 128',
            'python -m checks.tree_replay scratch/tree4.npz current --label current']
    for file in files:
        out.append('(')
        for d in read(file):
            if d['label'].startswith('join-'):
                out.append(f"  python -m checks.join_control {d['path']} {d['label']} {d['label'].split('-')[-1]} || exit")
                continue
            a = d['response']
            out.append(f"  python -m checks.response {d['path']} {d['label']} {a['mode']} "
                       f"--minimum {a['minimum']} --batch {a['batch']} --tolerance {a['tolerance']} || exit")
        out.append(') >'+file)
    out += ['python -m checks.response_report '+' '.join(files),'~~~','']
    Path('results/RESPONSE.md').write_text('\n'.join(out),encoding='utf8')


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('files',nargs='*',default=['results/response4.jsonl'])
    write(p.parse_args().files)
