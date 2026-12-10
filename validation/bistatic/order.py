"""Physical checks for fixed Dense P2/P3 through public one-frequency and pool entry points."""
import argparse
import json
from itertools import product
from pathlib import Path
from time import perf_counter

import numpy as np
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.execution.options import automatic_run, cpu_allocation_scope, execution_scope
from ghost_backend.execution.recovery import RecoveryRun
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod import solver
from ghost_backend.twod.samples import compact_samples


INCIDENT = [37., -53., 0.]
OBSERVED = [-53., 115., 0., 37., -12., 68., 180.]


def geometry(root, case, panels):
    directory = root / 'tools/GHOST/ghost_backend/geometry/geometries/material_examples'
    source = directory / (case + '.geo')
    snapshot, material_dir = load_geometry_snapshot(str(source), {})
    for segment in snapshot['segments']:
        segment['properties'][1] = str(panels)
    return source, dict(geometry_snapshot=snapshot, material_base_dir=material_dir, geometry_units='meters')


def options(degree):
    return dict(automatic_run('bistatic')['execution_options'], basis_order=degree,
                mesh_grading=False)


def values(result, frequency, mono=False):
    expected = ([(f,i,i) for f in frequency for i in INCIDENT] if mono else
                list(product(frequency, INCIDENT, OBSERVED)))
    values = {}
    for pol in ('VV','HH'):
        rows = result['co_solved_samples'][pol]
        assert [(r['frequency_ghz'],r['theta_inc_deg'],r['theta_scat_deg']) for r in rows] == expected
        samples = np.asarray([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in rows])
        assert np.isfinite(samples).all() and np.max(np.abs(samples))>0
        values[pol] = samples.reshape((len(frequency), len(INCIDENT)) + (() if mono else (len(OBSERVED),)))
    return values


def error(actual, ref):
    return float(np.max(np.abs(actual-ref)) / np.max(np.abs(ref)))


def verified(result, order):
    md = result['metadata']
    assert md['quality_gate']['passed'] and not md['mesh_convergence_certified'], md.keys()
    records = md.get('frequency_metadata') or [md]
    for r in records:
        m = r.get('metadata', r)
        assert m['polynomial_degree'] == order, (order, sorted(m))
        assert m['execution_options']['factorization'] == 'dense', m['execution_options']


def once(geom, frequencies, degree, mono=False):
    args = dict(geom, frequencies_ghz=frequencies)
    if mono:
        func = solver.solve_monostatic_rcs_2d_survey
        args.update(elevations_deg=INCIDENT, solver_method='direct')
    else:
        func = solver.solve_bistatic_rcs_2d_survey
        args.update(incidence_angles_deg=INCIDENT, observation_angles_deg=OBSERVED)
    with cpu_allocation_scope(2), execution_scope(options(degree), memory_budget_gib=5), compact_samples():
        result = func(**args)
    verified(result, degree)
    return values(result, frequencies, mono)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    parser.add_argument('output', type=Path)
    a = parser.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    stats = []
    _, layer = geometry(a.candidate, 'type1_thin_dielectric', 80)
    once(layer, [1.0], 1)
    for degree in (2, 3):
        with np.testing.assert_raises_regex(ValueError, r'Select P1\.'):
            once(layer, [1.0], degree)
    for case in ('type2_pec', 'type3_bulk_dielectric'):
        _, geom = geometry(a.candidate, case, 9)
        _, finer = geometry(a.candidate, case, 64)
        reference = once(finer,[1.05],1)
        for degree in (1,2,3):
            start = perf_counter()
            fields = once(geom,[1.05],degree)
            mono = once(geom,[1.05],degree,True)
            diagonal = {k: np.column_stack([v[:,j,OBSERVED.index(i)] for j,i in enumerate(INCIDENT)]) for k,v in fields.items()}
            diffs = {k: error(v,mono[k]) for k,v in diagonal.items()}
            grid_diffs = {k: error(v,reference[k]) for k,v in fields.items()}
            assert max(diffs.values()) < 1e-10, (case,degree,diffs)
            # Fine P1 provides a separate discretization for all receiver directions, not just the diagonal.
            assert max(grid_diffs.values()) < 0.02, (case,degree,grid_diffs)
            stats.append(dict(case=case,degree=degree,mono_diagonal=diffs,refined_P1=grid_diffs,seconds=perf_counter()-start))
    freqs=[1.2,.9,1.05]
    source, geom = geometry(a.candidate,'type3_bulk_dielectric',16)
    for degree in (2,3):
        previous = None
        for count in (1,2):
            args = dict(geom, frequencies_ghz=freqs, incidence_angles_deg=INCIDENT, observation_angles_deg=OBSERVED)
            opt=options(degree)
            run=RecoveryRun.create(a.output, args, opt, 'double', False, source_path=str(source)) if count>1 else None
            callbacks={}
            with cpu_allocation_scope(2), execution_scope(opt,memory_budget_gib=5), compact_samples():
                result=run_fresh(solver.solve_bistatic_rcs_2d_survey,args,opt,'double',False,
                                 frequency_workers=count,recovery=run,
                                 on_frequency_complete=lambda f,r:callbacks.update({f:r is None}))
            verified(result,degree)
            actual=values(result,freqs)
            execution=result['metadata']['frequency_execution']
            assert set(callbacks)==set(freqs)
            if count==1:
                assert execution['mode']=='sequential'
                previous=actual
                continue
            assert execution['mode']=='parallel' and execution['maximum_active_workers']==2,execution
            assert execution['units_lost_to_worker_failure']==0 and not execution['units_deferred_for_memory'], execution
            assert all(callbacks.values()), callbacks
            restored=RecoveryRun.open(run.directory)
            assert restored.manifest['state']=='completed'
            assert restored.request()['arguments']['observation_angles_deg']==OBSERVED
            saved=values(restored.result(),freqs)
            errs={k:error(v,previous[k]) for k,v in actual.items()}
            assert max(errs.values())<1e-10,errs
            for k,v in actual.items():
                np.testing.assert_array_equal(v,saved[k])
            stats.append(dict(case='pool',degree=degree,frequencies=freqs,workers=execution['maximum_active_workers'],worker_saved=callbacks,peak_normalized_error=errs))
    (a.output/'summary.json').write_text(json.dumps(stats,indent=2))
    print(json.dumps(stats,indent=2),flush=True)


if __name__ == '__main__':
    main()
