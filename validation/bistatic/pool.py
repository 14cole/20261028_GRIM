"""Compare published, ordered complex bistatic fields across real Windows processes."""
from itertools import product
import json
from pathlib import Path
import sys
from threading import Event, Thread
import psutil
from time import perf_counter
import numpy as np


def fields(result, frequencies, incidence, observations):
    expected = list(product(frequencies, incidence, observations))
    out = {}
    for name in ('VV','HH'):
        rows = list(result['co_solved_samples'][name])
        assert [(r['frequency_ghz'],r['theta_inc_deg'],r['theta_scat_deg']) for r in rows] == expected
        out[name] = np.asarray([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in rows])
        assert np.isfinite(out[name]).all(), name
    return out


def run(root, out, certified, workers, file_count=3, recover=False, panels=48, ram_gib=5):
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.execution.options import automatic_run, cpu_allocation_scope, execution_scope
    from ghost_backend.execution.recovery import RecoveryRun
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.twod import solver
    from ghost_backend.twod.samples import compact_samples
    source = root / 'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type2_pec.geo'
    snapshot, directory = load_geometry_snapshot(str(source), {})
    for segment in snapshot['segments']:
        segment['properties'][1] = str(panels)
    # Nonmonotonic request verifies merged result order regardless of completion order.
    frequencies = [1.2,.9,1.05,1.125][:file_count]
    incidence = [37.,0.]
    observations = [90.,1.,-73.,178.,0.,45.,91.,18.,28.]
    options = automatic_run('bistatic')['execution_options']
    args = dict(geometry_snapshot=snapshot, material_base_dir=directory, geometry_units='meters',
                frequencies_ghz=frequencies,incidence_angles_deg=incidence,observation_angles_deg=observations)
    solve = solver.solve_bistatic_rcs_2d_certified if certified else solver.solve_bistatic_rcs_2d_survey
    recovery = RecoveryRun.create(out, args, options, 'double', certified, source_path=str(source)) if recover else None
    saved = {}
    def completed(f, value):
        saved[f] = value is None
        if recovery:
            assert f in recovery.completed()
    stopped = Event()
    peak = {'active_child_cpus': 0, 'peak_spawn_workers':0, 'peak_process_tree_bytes':0}
    def observe():
        owner=psutil.Process()
        previous={}
        while not stopped.is_set():
            current={}
            rss=owner.memory_info().rss
            for child in owner.children(recursive=True):
                try:
                    rss += child.memory_info().rss
                    if not any('spawn_main' in x for x in child.cmdline()):
                        continue
                    cpu=child.cpu_times()
                    current[child.pid]=cpu.user+cpu.system
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            active=sum(t>previous.get(pid,t) for pid,t in current.items())
            peak['active_child_cpus']=max(peak['active_child_cpus'],active)
            peak['peak_spawn_workers']=max(peak['peak_spawn_workers'],len(current))
            peak['peak_process_tree_bytes']=max(peak['peak_process_tree_bytes'],rss)
            previous=current
            stopped.wait(.05)
    observer=Thread(target=observe,daemon=True)
    observer.start()
    start=perf_counter()
    try:
        with cpu_allocation_scope(2), execution_scope(options, memory_budget_gib=ram_gib), compact_samples():
            result = run_fresh(solve, args, options, 'double', certified,
                               frequency_workers=workers, recovery=recovery, on_frequency_complete=completed)
    finally:
        stopped.set()
        observer.join()
    data = fields(result, frequencies, incidence, observations)
    execution = result['metadata']['frequency_execution']
    key = str((certified, workers, panels, recover, ram_gib))
    assert set(saved) == set(frequencies), key
    assert result['metadata']['quality_gate']['passed'] is True, key
    assert bool(result['metadata'].get('mesh_convergence_certified', False)) == certified, key
    if recover:
        reopened = RecoveryRun.open(recovery.directory)
        assert reopened.manifest['state'] == 'completed'
        assert reopened.request()['arguments']['observation_angles_deg'] == observations
        assert reopened.request()['arguments']['incidence_angles_deg'] == incidence
        restored = fields(reopened.result(),frequencies,incidence,observations)
        for ch in data: np.testing.assert_array_equal(restored[ch],data[ch])
    stats = {'request':key, 'seconds':round(perf_counter()-start,2), 'execution':execution, 'worker_saved':saved,
             'samples_per_pol':len(data['HH']), **peak}
    if workers == 2:
        assert execution['mode'] == 'parallel' and execution['maximum_active_workers'] == 2, stats
        assert execution['units_lost_to_worker_failure'] == 0 and not execution['units_deferred_for_memory'], stats
        assert execution['peak_reserved_gib'] <= ram_gib, stats
        if recover:
            assert all(saved.values()),stats
    if workers == 1:
        assert execution['mode'] == 'sequential',stats
    print(json.dumps(stats),flush=True)
    return data,stats


def main():
    root,out = [Path(a).resolve() for a in sys.argv[1:3]]
    out.mkdir(exist_ok=True,parents=True)
    all_stats=[]
    for certified in (False,True):
        serial,a=run(root,out,certified,1)
        pooled,b=run(root,out,certified,2,recover=True)
        for pol in serial:
            err = float(np.max(np.abs(serial[pol]-pooled[pol]))/np.max(np.abs(serial[pol])))
            assert err < 1e-10,(certified,pol,err)
            b[pol+'_relative_error']=err
        all_stats += [a,b]
        if not certified:
            memory,c=run(root,out,certified,2)
            for pol in serial:
                np.testing.assert_allclose(memory[pol],serial[pol], atol=1e-12,rtol=1e-10)
            all_stats.append(c)
    # Automatic admission should switch schedules for this same physical problem
    # as its RAM grant changes. 1.5 GiB still funds a serial frequency.
    arrays = []
    for grant in (5,1.5):
        values,stats = run(root,out,False,'auto',recover=True,panels=280,ram_gib=grant)
        arrays.append(values)
        if grant==5:
            assert stats['execution']['mode']=='parallel' and stats['execution']['maximum_active_workers']==2,stats
            assert stats['peak_spawn_workers']==2 and all(stats['worker_saved'].values()),stats
        else:
            assert stats['execution']['mode']=='sequential' and not any(stats['worker_saved'].values()),stats
        all_stats.append(stats)
    for pol in arrays[0]:
        err=float(np.max(np.abs(arrays[0][pol]-arrays[1][pol]))/np.max(np.abs(arrays[1][pol])))
        assert err < 1e-10,(pol,err)
        all_stats[-2][pol+'_relative_error']=err
    (out/'summary.json').write_text(json.dumps(all_stats,indent=2),encoding='utf8')


if __name__ == '__main__':
    main()
