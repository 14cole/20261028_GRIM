"""Score complete jobs and report the observed resource grants, PIDs, fields and cost."""
import json
from pathlib import Path
from statistics import mean
import sys

from analyze import data

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from verify_study import exported, verify


def main(root):
    reference = exported(root / 'A1')
    rows = []
    for label in ('A1', 'B1', 'B2', 'A2'):
        directory = root / label
        row = verify(directory, reference)
        analysis = data(directory)
        assert row['count'] == 1448 and row['ordered_frequencies_ghz'] == [1, 2, 3, 4]
        assert row['certification_and_quality_all_pass'] and row['max_normalized_field_change'] <= 1e-8
        assert set(analysis['published']) == {1, 2, 3, 4}
        policy = analysis.get('execution') or {}
        row.update(label=label, cpu_budget=policy.get('cpu_budget'),
                   host=json.loads((directory / 'smt-host.json').read_text()),
                   intervals=analysis['intervals'], observations_of_busy_workers=analysis['busy_worker_counts'],
                   seconds_at_concurrency=analysis['worker_seconds'],
                   frequency_diagnostics=analysis['frequency_diagnostics'], process_cpu_s=analysis['cpu_seconds'])
        print(label, 'peak PIDs', row['peak_active_distinct_worker_pids'], 'peak grant',
              row['peak_concurrent_cpu_grants'], 'cpu budget', row['cpu_budget'],
              'wall', row['wall_s'], 'RSS', row['sampled_tree_peak_gib'],
              'max field error', row['max_normalized_field_change'], flush=True)
        print(json.dumps(row['intervals']), flush=True)
        rows.append(row)
    time_a = mean(r['wall_s'] for r in rows if r['label'].startswith('A'))
    time_b = mean(r['wall_s'] for r in rows if r['label'].startswith('B'))
    summary = dict(runs=rows, mean_A_seconds=time_a, mean_B_seconds=time_b,
                   percent_wall_change=100 * (time_b / time_a - 1))
    print('mean A', time_a, 'mean B', time_b, 'percent wall change', summary['percent_wall_change'])
    (root / 'smt-summary.json').write_text(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
