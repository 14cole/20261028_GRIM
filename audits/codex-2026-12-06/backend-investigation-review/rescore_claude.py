"""Score the immutable Claude study from the NPZ fields and external process records.

Usage: python rescore.py <study-directory> > verified.json
No GHOST installation is used. NPZs store frequency but omit angle coordinates.
The archived runner declares the same 0, 2, ..., 358 degree order for each solve.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np


def read(path):
    return json.loads(path.read_text())


def archive_row(results, name):
    data = read(results / (name + '.json'))
    meters = results / ('m_' + name + '.json')
    timer = read(meters) if meters.exists() else {}
    stages = results / (name + '.report.txt')
    timings = dict((key, float(value)) for key, value in re.findall(
        r'^  (.+): ([0-9.]+) s$', stages.read_text(), re.MULTILINE)) if stages.exists() else {}
    return {
        'outcome': data['outcome'],
        'error': data.get('error'),
        'message': (data.get('message') or '').split('. Dense override')[0],
        'certified': data.get('mesh_convergence_certified', False),
        'quality_gate': data.get('quality_gate'),
        'wall_s': timer.get('wall_seconds'),
        'peak_gib': timer.get('peak_tree_rss_gib'),
        'budget_gib': data.get('budget'),
        'unknowns': data.get('dense_largest_system'),
        'steps': [[step.get(key) for key in ('polynomial_degree', 'panels', 'nodes', 'backend')]
                  for step in data.get('adaptive', {}).get('steps', [])],
        'stages_s': timings,
        'normalized_mesh_pair_change': data.get('mesh_convergence', {}).get('complex_max_normalized'),
    }


def compare(results, name, reference):
    ref_name = results / (reference + '.npz')
    with np.load(results / (name + '.npz')) as candidate, np.load(ref_name) as ref:
        assert np.array_equal(candidate['freq'], ref['freq'])
        assert np.all(np.isfinite(ref['freq']))
        fields = {}
        for pol in ['TE', 'TM']:
            trial, expected = candidate[pol], ref[pol]
            assert trial.shape == expected.shape == (180,)
            assert trial.dtype == expected.dtype == np.complex128
            assert np.all(np.isfinite(trial)) and np.all(np.isfinite(expected))
            largest = np.max(np.abs(expected))
            assert largest > 0
            delta = np.abs(trial - expected)
            fields[pol] = {
                'relative_to_reference_peak': float(np.max(delta) / largest),
                'byte_identical': trial.tobytes() == expected.tobytes(),
                'angle_index_of_largest_difference': int(np.argmax(delta)),
            }
        return fields


def main(study):
    results = study / 'results'
    report = {'archive': '14cole/20261028_GRIM@f2727f0',
              'plan': 'cf3917d', 'uses_new_solves': False}
    references = {}
    for geo in ['pent', 'air', 'diel', 'chev']:
        ref = 'mesh_' + geo + '_c8'
        for c in [8, 12, 16, 24]:
            references[f'mesh_{geo}_c{c}'] = ref
        references['pair_' + geo] = ref
        if geo != 'pent':
            for exponent in [10, 8, 6]:
                references[f'tol{exponent}_{geo}'] = ref
            references['dense_' + geo] = ref
            references['prof_' + geo] = ref
    references.update({
        'skip_pent13': 'mesh_pent_c8', 'skip_pent525': 'mesh_pent_c8',
        'skip_strip13': 'stock_strip13', 'skip_strip0_13': 'stock_strip0_13',
        'skip_chev6': 'mesh_chev_c8', 'skip_air': 'mesh_air_c8',
        'stall_air_stock': 'mesh_air_c8', 'stall_chev_stock': 'mesh_chev_c8',
    })
    rows = {}
    for name, ref in references.items():
        row = archive_row(results, name)
        base = archive_row(results, ref)
        row['reference'] = ref
        same_grant = row['budget_gib'] == base['budget_gib']
        row['same_grant'] = same_grant
        row['saved_wall_percent'] = 100 * (1 - row['wall_s'] / base['wall_s']) if same_grant else None
        row['peak_change_percent'] = 100 * (row['peak_gib'] / base['peak_gib'] - 1) if same_grant else None
        row['same_panel_ladder'] = ([s[:3] for s in row['steps']] == [s[:3] for s in base['steps']])
        if row['outcome'] == 'published':
            row['field_comparison'] = compare(results, name, ref)
            assert row['quality_gate'] and row['certified']
        else:
            assert not (results / (name + '.npz')).exists()
        rows[name] = row
    assert set(p.stem for p in results.glob('*.npz')) == (
        {name for name, row in rows.items() if row['outcome'] == 'published'}
        | {'stock_strip13', 'stock_strip0_13'})
    fixtures = {}
    for job in sorted(results.glob('*.json')):
        data = read(job)
        fixture = data.get('geometry')
        if not fixture:
            continue
        fixture = Path(fixture).name
        group = fixtures.setdefault(fixture, {'records': [], 'frequencies_GHz': set()})
        group['records'].append(job.stem)
        group['frequencies_GHz'].add(data['frequency_ghz'])
    for name, group in fixtures.items():
        lines = (results / name).read_text().splitlines()
        geometry_lines = lines[:next((i for i,line in enumerate(lines) if line.lower().startswith('ibc')), len(lines))]
        coordinates = []
        for line in geometry_lines:
            words = line.strip().split()
            if len(words) == 4:
                try:
                    coordinates.append([float(x) for x in words])
                except ValueError:
                    continue
        limits = np.array(coordinates).reshape(-1,2)
        group.update(title=lines[0], primitives=len(coordinates), bounds=[limits.min(axis=0).tolist(),limits.max(axis=0).tolist()],
                     frequencies_GHz=sorted(group['frequencies_GHz']))
    report['fixtures'] = fixtures
    report['runs'] = rows
    report['checks_on_sources'] = {
        'n_npz': len(list(results.glob('*.npz'))),
        'n_mesh_runs_passing': sum(r['certified'] and r['quality_gate'] for n, r in rows.items() if n.startswith('mesh_')),
        'mesh_geometries_with_25_percent_saving': sorted({
            n.split('_')[1] for n, r in rows.items() if n.startswith('mesh_') and r['saved_wall_percent'] >= 25}),
        'positive_projection_stages': {
            n: {k: v for k,v in r['stages_s'].items() if 'polynomial ' in k}
            for n, r in rows.items() if n.startswith('pair_')},
    }
    stack = {}
    for geo in ['air','chev','diel']:
        name = 'prof_' + geo
        data = read(results / (name + '.json'))
        sample = data['sample']
        counts = {int(k):v for k,v in sample['busy_python_threads'].items()}
        busy = sum(k*v for k,v in counts.items())
        stack[name] = {
            'cpu_cores_whole_job': (sample['cpu_seconds_self'] + sample['cpu_seconds_children']) / rows[name]['wall_s'],
            'python_busy_observations': busy,
            'one_nonexcluded_python_thread_pct': 100 * counts[1]/sum(counts.values()),
            'truncated_solver_frame_count': sum(c for _, c in sample['ghost']),
            'regional_coefficients_and_fused_samples': sum(c for n,c in sample['ghost'] if any(k in n for k in
                 ['regional_coefficients.py:get_with_error', 'combined_regions.py:fused_outputs', 'regional_coefficients.py:select'])),
        }
    report['stack_accounting'] = stack
    diag = {}
    for name in ['stall_strip_stock', 'stall_pent_stock', 'stall_air_stock', 'stall_chev_stock', 'stall_strip_relax', 'stall_pent_relax']:
        d = read(results/(name+'.json'))
        builds = [s for s in d['factor_log'] if s['ev'] == 'hbuild']
        errors = [s['worst'] for s in d['factor_log'] if s['ev'] == 'err' and s['phase'] == 'condition_probe']
        diag[name] = {'operator_sizes_in_application_order': [s['n'] for s in builds],
                      'observed_max_saved_block_error': max(b[-1] for s in builds for b in s['blocks']),
                      'first_probe_backward_errors': errors[:3]}
    report['factor_logs'] = diag
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
