"""Summarize the preflight changes on the sharp uniformly coated body."""
from pathlib import Path
from .compact_report import collect


def main():
    first = collect('layer_large_plans')[1]
    pair,repeat,final = (collect(k)[0] for k in ('layer_paired_plan','layer_diagonal_check','layer_split_plan'))
    assert pair['reason']==repeat['reason']
    plan = final['plans'][0]
    text = ['# Sharp layer at the fin root','',
        f"Linux x64, {pair['cpu']}. Shared four-core host. The 100 inch rocket at 4 GHz, "
        "with 2 mm of the magnetic dielectric from [the initial layer trials](COATING.md). "
        "All rows are preflight measurements in fresh processes. No fields were solved. "
        "Time covers the plan and MiB is process peak RSS. The later rows shared the "
        "machine with a large sweep and smaller numerical checks.",'',
        '| Mesh | Threads | s | MiB | Outcome |',
        '|:---|---:|---:|---:|:---|']
    for title,r in [('Original',first),('Common diagonal',pair),('Repeat without splits',repeat),
                    ('Common diagonal and midpoints',final)]:
        assert r['ghz']==4 and r['cpu']==pair['cpu'] and r['model']==first['model']
        result = r.get('reason',f"Plan ready, {plan['dof']} currents and {plan['sectors']} sectors")
        text.append(f"| {title} | {r['threads']} | {r['seconds']:.2f} | {r['peak_MiB']:.1f} | {result} |")
    text.extend(['',next(n for n in plan['notes'] if n.startswith('Replaced'))+'.','',
        f"The longest metal edge was {repeat['maximum_support_m']*1000:.3f} mm. The offset "
        f"stretched {repeat['over_quadrature']} of the {repeat['outer_edges']} outer edges "
        f"past the {repeat['limit_m']*1000:.3f} mm quadrature limit. "
        +next(n for n in plan['notes'] if n.startswith('Added'))+'.','',
        f"The maximum sampled interface centroid deviation from the input was "
        f"{plan['max_centroid_error_m']*1000:.4g} mm. The solver still warns about the long "
        "idealized miter. This construction does not establish that the tip matches a physical "
        "coating. Model a real fillet or rounded edge with explicit geometry.",'',
        '## Repeat','',
        'Use the original plan command in COATING.md for the initial failure. '
        'The first diagonal-only run preceded midpoint refinement. The diagnostic below '
        'disables that refinement to repeat the same refusal and measure the edge lengths. '
        'Use the normal solver for the final plan. Times and forecasts will vary.','',
        '```sh',
        'OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -m checks.miter_trial > results/layer_diagonal_check.jsonl',
        '''python -m checks.coated_suite layer split --threads 1 --ghz 4 --plan --options '{"miter_limit":12,"scratch_dir":"scratch","scratch_gb":29.3,"leaf_size":2048}' > results/layer_split_plan.jsonl''',
        'python -m checks.miter_report','```',''])
    Path('results/MITER.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
