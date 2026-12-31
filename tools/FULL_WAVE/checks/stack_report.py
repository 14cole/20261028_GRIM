"""Reproduce timing, ranks, error and memory of the recompression trials."""
from collections import defaultdict
from pathlib import Path
from statistics import median

from .compact_report import collect


def main():
    build = collect('stack_data')+collect('stack_data6')
    inputs = {r['path']:r for r in build}
    cpu = build[0]['cpu']
    text = ['# Recompressing the off-diagonal strips','',
        f"Linux x64, {cpu}, one worker and one BLAS thread on a four-core quota shared with a "
        "large sweep. Use CPU medians as well as wall time. Memory is process peak RSS in MiB. "
        "These are matrix experiments. Field checks still have to exercise the whole solver.",'',
        '## Freeze the Maxwell matrices','',
        'Integrate the survey rocket with 100 + 15j ohms on its surface. Take sector index 2, '
        'the largest, and its top right block. Compress the individual strips at relative '
        'tolerance 4.5e−6, then save the factors. Quarter 0 contains the far end of the block. '
        'Quarter 3 is closest to the adjacent diagonal and contains the difficult interactions. '
        'A stack consists of the concatenated right factors. It is shorter than the physical '
        'rectangle. Error is the relative Frobenius difference from the freshly integrated '
        'rectangle. Times per quarter exclude the common mesh setup. RSS can include the earlier '
        'quarter in the same process.','',
        '| GHz | Quarter | Unknowns | Physical rows | Stack rows | Columns | Strip ranks | Error | Wall s | MiB |',
        '|---:|---:|---:|---:|---:|---:|:---|---:|---:|---:|']
    for r in build:
        assert r['cpu']==cpu and r['threads']==1
        text.append(f"| {r['ghz']:g} | {r['quarter']} | {r['dof']} | {sum(r['heights'])} | "
                    f"{sum(r['ranks'])} | {r['width']} | {', '.join(map(str,r['ranks']))} | "
                    f"{r['relative']:.3g} | {r['section_s']:.2f} | {r['peak_MiB']:.1f} |")
    text.extend(['','## Recompress the very same input','',
        'Each method starts fresh. Median of three passes per process, excluding input, copying '
        'the common stack and the independent check. RSS includes those operations. Score the '
        'first pass by recomputing the product in double, both as a stack and lifted through '
        'the original left factors. Both errors are relative to the input to this stage. '
        'The acceptance column uses the internal bound at 1.5e−6. A rejected approximation '
        'would never replace the input. A dash means the method declined before returning a '
        'candidate. The original range method then has to do the work.', '',
        'The instrumented range finder (profile) hashes each current residual, projects, '
        'updates and checks the remainder. Current uses the original production code. '
        'Adaptive extrapolates residual decay. Cache limits the panel size. Pilot and small '
        'estimate the rank on an initial sketch. ID uses a single signed hash and pivoted QR. '
        'ID32 uses single precision in QR. Striped permutes distinct buckets within a local '
        'run of columns. Fast uses that method with single-precision QR. Direct ID and direct '
        'omit orthogonalization for the ordinary and striped hashes respectively. Protected '
        'keeps both endpoints separate. Checked normalizes the protected interpolant, evaluates '
        'every residual column in panels and limits the pivoted QR size. Wider varies its '
        'sketch width for the largest case.', ''])
    for filename,title,expected in [
            ('stack_trial','Range profile and panel choices',16),
            ('stack_id','Ordinary signed hash',6),
            ('stack_stripe','Striped and protected sketches',8),
            ('stack_checked','Production candidate and fallback',8),
            ('stack_wide','Increasing the width cap for the hard stack',2)]:
        groups = defaultdict(list)
        for r in collect(filename):
            assert r['cpu']==cpu and r['threads']==1
            groups[r['path'],r['variant'],r['batch']].append(r)
        assert len(groups)==expected
        text.extend([f'### {title}','','| GHz | Quarter | Method | Batch or width | Rank | CPU s | Wall s | MiB | Stack error | Lifted error | Accept |',
                     '|---:|---:|:---|---:|---:|---:|---:|---:|---:|---:|:---|'])
        for (path,name,b),data in groups.items():
            assert len(data)==3 and all(d['success']==data[0]['success'] for d in data)
            trial = inputs[path]
            r = data[0]
            stats = [median(d[k] for d in data) for k in ['cpu_s','wall_s']]
            err = f"{r['relative']:.4g} | {r['lifted']:.4g}" if 'rank' in r else '− | −'
            step = b if name in ('current','profile','wider','cache','pilot','small','adaptive') else '−'
            text.append(f"| {trial['ghz']:g} | {trial['quarter']} | {name} | {step} | {r.get('rank','−')} "
                        f"| {stats[0]:.4f} | {stats[1]:.4f} | {max(d['peak_MiB'] for d in data):.1f} "
                        f"| {err} | {'yes' if r['success'] else 'no'} |")
        if filename=='stack_trial':
            text.extend(['','CPU share for the profile with batch 96, summed over all passes.',''])
            for (path,name,b),data in groups.items():
                if name!='profile' or b!=96:
                    continue
                share = sum(d['times']['project']+d['times']['update'] for d in data)/sum(d['cpu_s'] for d in data)
                text.append(f"* Quarter {inputs[path]['quarter']} spent {100*share:.1f}% projecting and updating.")
        text.append('')
    text.extend(['## Reproduce from tools/FULL_WAVE','', '```bash',
        'mkdir -p scratch',
        'export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1',
        'nice -n 15 python -m checks.stack_data >results/stack_data.jsonl',
        'nice -n 15 python -m checks.stack_data --ghz 6 --tag stack6 >results/stack_data6.jsonl',
        'compare_stacks() {',
        '  for section in 0 3; do',
        '    for mode in "$@"; do',
        '      nice -n 15 python -m checks.stack_trial scratch/stack-$section.npz $mode --cycles 3 || return',
        '    done',
        '  done',
        '}',
        'compare_stacks profile current adaptive cache pilot small "profile --batch 48" "profile --batch 160" >results/stack_trial.jsonl',
        'compare_stacks id id32 direct_id >results/stack_id.jsonl',
        'compare_stacks striped fast direct protected >results/stack_stripe.jsonl',
        'for tag in stack stack6; do',
        '  for section in 0 3; do',
        '    for mode in checked current; do',
        '      nice -n 15 python -m checks.stack_trial scratch/$tag-$section.npz $mode --cycles 3 || exit',
        '    done',
        '  done',
        'done >results/stack_checked.jsonl',
        'for mode in 1280 1600; do',
        '  nice -n 15 python -m checks.stack_trial scratch/stack6-3.npz wider --batch "$mode" --cycles 3 || exit',
        'done >results/stack_wide.jsonl',
        'python -m checks.stack_report',
        '```',''])
    Path('results/STACKS.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
