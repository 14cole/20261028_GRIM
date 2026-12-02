"""Read published GHOST fields, worker events, and per-process CPU/memory samples."""
import json
import sys
from pathlib import Path
from statistics import mean

root = Path(sys.argv[1]).resolve()
old_study = Path(__file__).resolve().parents[1] / 'airfoil-frequency-concurrency'
sys.path.insert(0, str(old_study / 'bench'))
sys.path.insert(0, str(old_study))
from analyze import data
from verify_study import exported, verify


def score(directory, reference, expected, sha):
    request = json.loads((directory / 'inputs.json').read_text())
    assert request['source_revision'] == sha and request['requested_max_workers'] is None
    result = verify(directory, reference)
    observed = data(directory)
    policy = observed['execution']
    assert result['count'] == 1448
    assert result['ordered_frequencies_ghz'] == [1, 2, 3, 4]
    assert result['certification_and_quality_all_pass'] and all(result['per_frequency_mesh_and_backend_matches'].values())
    assert result['max_normalized_field_change'] <= 1e-8
    assert policy['workers'] == expected and policy['cpu_budget'] == expected
    assert result['peak_concurrent_cpu_grants'] == result['peak_active_distinct_worker_pids'] == expected
    assert observed['busy_worker_counts'].get(expected, 0) >= 2
    assert observed['worker_seconds'][expected] > 1.
    assert not result['parent_solved_frequencies'] and not result['worker_memory_retries']
    assert all(r['kernel_eval'] == ['native_horner'] for r in observed['frequency_diagnostics'])
    assert all(r['cpus'] == 1 for r in observed['intervals'])
    assert all(r['outcome'] == 'worker_end' for r in observed['intervals'])
    return dict(result, selected_workers=policy['workers'], run_cpu_budget=policy['cpu_budget'], tree_cpu_s=observed['cpu_seconds'],
                busy_worker_samples=observed['busy_worker_counts'], overlap_s=observed['worker_seconds'], source_revision=sha,
                worker_intervals=observed['intervals'], solver_stages=observed['frequency_diagnostics'])


if __name__ == '__main__':
    host = json.loads((root / 'host.json').read_text(encoding='utf-8-sig'))
    assert host['physical'] == 2 and host['logical'] == 4 and len(host['affinity']) == 4
    assert host['candidate'] != host['baseline']
    reference = exported(root / 'A1')
    rows = []
    labels = ('A1', 'B1') if '--pair' in sys.argv[2:] else ('A1', 'B1', 'B2', 'A2')
    for label in labels:
        baseline = label.startswith('A')
        row = score(root / label, reference, 2 if baseline else 3,
                    host['baseline'] if baseline else host['candidate'])
        rows.append(row)
        print(label, row['wall_s'], row['sampled_tree_peak_gib'], row['peak_active_distinct_worker_pids'],
              row['max_normalized_field_change'])
    times = {key: mean(r['wall_s'] for r in rows if r['run'].startswith(key)) for key in ('A', 'B')}
    output = dict(host=host, runs=rows, mean_wall_s=times, wall_change_percent=100*(times['B']/times['A']-1))
    (root / 'desktop-cpu-score.json').write_text(json.dumps(output, indent=2)+'\n')
