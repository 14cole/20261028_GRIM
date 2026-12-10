"""Cross-platform fixed-order bistatic comparison on the shipped dielectric square."""
import argparse
from contextlib import ExitStack
import json
from itertools import product
from pathlib import Path
import platform
import sys
from time import perf_counter
from unittest.mock import patch

import numpy as np


INCIDENT = [41., -93., 19., 113., -27., 3., 155.]
RECEIVERS = [121., -171., 86., -21., 0., 49., 15., 132., -84., 67., -2., 173., 108.]


def fields(result, frequencies, incident=INCIDENT, receivers=RECEIVERS):
    ordered = list(product(frequencies, incident, receivers))
    out = {}
    for pol in ('VV', 'HH'):
        rows = result['co_solved_samples'][pol]
        assert [(r['frequency_ghz'], r['theta_inc_deg'], r['theta_scat_deg']) for r in rows] == ordered
        arr = np.array([complex(r['rcs_amp_real'], r['rcs_amp_imag']) for r in rows])
        assert np.all(np.isfinite(arr)) and np.max(np.abs(arr)) > 0
        out[pol] = arr
    return out


def compare(actual, reference):
    return {p: float(np.max(abs(actual[p] - ref)) / np.max(abs(ref)))
            for p, ref in reference.items()}


def run(candidate, output):
    sys.path.insert(0, str(candidate / 'tools' / 'GHOST'))
    from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
    from ghost_backend.execution.fresh_sweep import run_fresh
    from ghost_backend.execution.options import automatic_run
    from ghost_backend.execution.recovery import RecoveryRun
    from ghost_backend.linalg.dense import DenseFactor
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.twod import fields as projection
    from ghost_backend.twod.solver import solve_bistatic_rcs_2d_survey as survey
    from ghost_backend.twod.samples import compact_samples

    path = candidate / 'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type3_bulk_dielectric.geo'
    snap, materials = load_geometry_snapshot(str(path), {})
    def arguments(panels, frequencies):
        from copy import deepcopy
        geom = deepcopy(snap)
        for segment in geom['segments']:
            segment['properties'][1] = str(panels)
        return dict(geometry_snapshot=geom, material_base_dir=materials, geometry_units='meters',
                    frequencies_ghz=frequencies, incidence_angles_deg=INCIDENT,
                    observation_angles_deg=RECEIVERS)

    def options(mode):
        return dict(automatic_run('bistatic')['execution_options'], factorization=mode,
                    basis_order=2, mesh_grading=False, angle_batch_size=3,
                    assembly_threads=1, blas_threads=1, ram_budget_gib=6.)

    details = {}
    def solve_logged(mode):
        systems = []
        factors = []
        original = projection._solve_fields
        def traced(mesh, matrix, *args, **kw):
            e = getattr(matrix, 'evidence', {})
            systems.append(dict(kind=type(matrix).__name__, order=len(mesh.elements[0].node_ids)-1,
                                unknowns=matrix.shape[0], bytes=int(matrix.nbytes),
                                lists=e.get('interaction_lists', 0), far_bytes=e.get('far_bytes', 0)))
            return original(mesh, matrix, *args, **kw)
        def spy(cls):
            construct = cls.__init__
            def init(obj, matrix, *args, **kw):
                factors.append(type(obj).__name__)
                return construct(obj, matrix, *args, **kw)
            return init
        with ExitStack() as stack:
            stack.enter_context(patch.object(projection, '_solve_fields', traced))
            for cls in (HMatrixFactor, DenseFactor):
                stack.enter_context(patch.object(cls, '__init__', spy(cls)))
            start = perf_counter()
            result = run_fresh(survey, arguments(160, [3.]), options(mode), 'double', False,
                               frequency_workers=1)
        details[mode] = dict(systems=systems, factors=factors, elapsed_s=perf_counter()-start)
        for pol in ('VV', 'HH'):
            meta=result['metadata']['channel_metadata'][pol]
            assert meta['quality_gate']['passed'] and meta['polynomial_degree']==2, meta['quality_gate']
            details[mode][pol]=dict(backend=meta['linear_backend'], residual=meta['residual_norm_max'])
        print(mode, details[mode], flush=True)
        assert len(systems)==2 and all(s['unknowns']==2560 and s['order']==2 for s in systems), systems
        if mode=='compressed':
            assert factors==['HMatrixFactor','HMatrixFactor'], factors
            assert all(s['kind']=='HMatrixOperator' and s['lists']>0 and s['far_bytes']>0 for s in systems), systems
        else:
            assert factors==['DenseFactor','DenseFactor'], factors
        return fields(result, [3.])
    with compact_samples():
        reference = solve_logged('dense')
        comp = solve_logged('compressed')
        details['complex_error'] = compare(comp, reference)
        assert max(details['complex_error'].values())<1e-8, details['complex_error']
        # A small two-frequency run also prices workers, saves in the pool, and opens results in the parent.
        freqs=[1.2, .9]
        args=arguments(30, freqs)
        opt=options('compressed')
        solo=run_fresh(survey, args, opt, 'double', False, frequency_workers=1)
        directory=RecoveryRun.create(output, args, opt, 'double', False, source_path=str(path))
        saved=[]
        concurrent=run_fresh(survey, args, opt, 'double', False, frequency_workers=2, recovery=directory,
                             on_frequency_complete=lambda f,r:saved.append([f,r is None]))
        result=fields(concurrent, freqs)
        details['pool_error']=compare(result, fields(solo, freqs))
        assert max(details['pool_error'].values())<1e-8, details['pool_error']
        reopened=RecoveryRun.open(directory.directory)
        assert reopened.manifest['state']=='completed'
        for p,v in fields(reopened.result(),freqs).items():
            np.testing.assert_array_equal(v,result[p])
        ex=concurrent['metadata']['frequency_execution']
        details['pool']=dict(mode=ex['mode'], workers=ex.get('maximum_active_workers',0),
                             callbacks=saved, deferred=ex.get('units_deferred_for_memory',0))
        print('pool',details['pool'],flush=True)
        assert ex['mode']=='parallel' and details['pool']['workers']==2 and len(saved)==2 and all(v for _,v in saved)
    # Plain Python row results, one and two frequencies; keep the public default
    # with neither a callback nor a recovery directory. Compare every grid cell.
    receiver_grid = np.random.default_rng(941).permutation(np.linspace(-179.,179.,769)).tolist()
    transmit = [-52.,33.]
    details['plain'] = []
    for frequencies in ([.9], [1.2,.9]):
        args = arguments(24, frequencies)
        args.update(incidence_angles_deg=transmit, observation_angles_deg=receiver_grid)
        refs = {}
        for mode in ('dense','compressed'):
            result = run_fresh(survey, args, options(mode), 'double', False, frequency_workers=1)
            assert result['metadata']['frequency_execution']['mode']=='sequential'
            assert all(isinstance(rows,list) for rows in result['co_solved_samples'].values())
            refs[mode]=fields(result, frequencies, transmit, receiver_grid)
        errors=compare(refs['compressed'],refs['dense'])
        assert max(errors.values())<1e-8, errors
        details['plain'].append(dict(frequencies=frequencies, receivers=len(receiver_grid),
                                     rows_per_polarization=len(refs['compressed']['VV']), errors=errors))
    details['host']=platform.platform()
    (output/'summary.json').write_text(json.dumps(details,indent=2)+'\n')
    print(json.dumps(details), flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('candidate',type=Path)
    parser.add_argument('out',type=Path)
    a=parser.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    run(a.candidate.resolve(), a.out)
