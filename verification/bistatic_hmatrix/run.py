"""Read-only P1 H-matrix feasibility experiment, one Linux process per solve."""
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = ROOT / 'results'
sys.path.insert(0, str(ROOT / 'tools' / 'GHOST'))
INC = [31., -47., 93., 0., 117., -83.]
OBS = [-156., -93., -72., -19., -3., 11., 35., 56., 67., 87., 114., 144., 173.]
N = 384
FREQ = 3.

def save(obj, name):
    (OUT / name).write_text(json.dumps(obj, indent=2, allow_nan=False) + '\n')

def mesh():
    example = ROOT / 'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type3_bulk_dielectric.geo'
    template = example.read_text()
    assert template.count('properties: 3 0 0 1 0') == 1
    (OUT / 'dielectric.geo').write_text(template.replace('properties: 3 0 0 1 0', f'properties: 3 {N} 0 1 0'))

def observe(run_mode):
    from contextlib import ExitStack
    from unittest.mock import patch
    import numpy as np
    from ghost_backend.execution import options
    from ghost_backend.twod import fields
    from ghost_backend.twod.solver import solve_bistatic_rcs_2d_survey
    from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
    from ghost_backend.runs.inputs import load_geometry_snapshot
    from ghost_backend.linalg.dense import DenseFactor
    cfg = dict(options.automatic_run('bistatic')['execution_options'],
               factorization=run_mode, mesh_grading=False, assembly_threads=1, blas_threads=1)
    valid = options.validate_for_run
    def study_profile(o, method='direct', precision='double', scattering='monostatic', kind='2d', *, certified=False):
        if (o.get('factorization') == 'compressed' and scattering == 'bistatic' and
                o['basis_order'] == 1 and method == 'direct' and o['mesh_strategy'] == 'global'
                and precision == 'double' and kind == '2d' and not certified):
            # Admit exactly this research profile to the existing public execution
            # wrapper; all stock operator, solve, condition and quality gates run.
            valid(dict(o, factorization='dense'), method, precision, scattering, kind, certified=certified)
            return options.validate_options(o)
        return valid(o, method, precision, scattering, kind, certified=certified)
    evidence = []
    factors = []
    original = fields._solve_fields
    def field_probe(mesh, matrix, *args, **kwargs):
        evidence_keys=('operator','unknowns','leaf','eta','tolerance','retained_bytes','near_bytes','far_bytes',
                       'dense_equivalent_bytes','interaction_lists','dense_interaction_lists','near_rows','max_rank',
                       'mean_rank','sampled_row_error','scaled_sampled_row_error','sampled_rows','geometry_coefficients',
                       'coefficient_fraction','tiles','compressed_tiles')
        e=getattr(matrix,'evidence',{})
        item = {key:e[key] for key in evidence_keys if key in e}
        item.update(operator_class=type(matrix).__name__,panels=len(mesh.elements),nodes=len(mesh.nodes),
                    shape=list(matrix.shape),nbytes=int(getattr(matrix,'nbytes',0)))
        evidence.append(item)
        return original(mesh, matrix, *args, **kwargs)
    def observe_constructor(cls):
        ctor=cls.__init__
        def wrapper(factor,*args,**kwargs):
            factors.append(type(factor).__name__)
            return ctor(factor,*args,**kwargs)
        return wrapper
    snap, base=load_geometry_snapshot(str(OUT / 'dielectric.geo'), {})
    settings=dict(geometry_snapshot=snap,material_base_dir=base,geometry_units='meters',
                  frequencies_ghz=[FREQ],incidence_angles_deg=INC,observation_angles_deg=OBS)
    t=time.monotonic()
    result=dict(mode=run_mode,systems=evidence,constructors=factors)
    try:
        with ExitStack() as stack:
            if run_mode=='compressed':
                stack.enter_context(patch.object(options, 'validate_for_run', study_profile))
            stack.enter_context(patch.object(fields,'_solve_fields',field_probe))
            for cls in (DenseFactor,HMatrixFactor):
                stack.enter_context(patch.object(cls,'__init__',observe_constructor(cls)))
            raw=solve_bistatic_rcs_2d_survey(**settings,execution_options=cfg)
        md=raw['metadata']
        result.update(channels={},status='published')
        arrays={}
        for pol in ('VV','HH'):
            m=md['channel_metadata'][pol]
            data=raw['co_solved_samples'][pol]
            assert [(r['theta_inc_deg'],r['theta_scat_deg']) for r in data]==[(i,o) for i in INC for o in OBS]
            arrays[pol]=np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in data]).reshape((len(INC),len(OBS)))
            result['channels'][pol]=dict(linear_backend=m['linear_backend'],passed=bool(m['quality_gate']['passed']),
                condition=m['condition_est_max'],residual=m['residual_norm_max'],panels=m['panel_count'],basis=m['polynomial_degree'])
        np.savez(OUT/(run_mode+'.npz'),incidences=INC,observations=OBS,**arrays)
    except Exception as error:
        result.update(status='refused',exception=type(error).__name__,reason=str(error),traceback=traceback.format_exc())
    finally:
        result.update(solve_seconds=time.monotonic()-t, peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024.)
        save(result,run_mode+'.json')
    print(json.dumps(result),flush=True)

def main():
    import numpy as np
    import scipy
    OUT.mkdir(exist_ok=True)
    mesh()
    environment=dict(source='2bba25b',platform=platform.platform(),python=platform.python_version(),
                     scipy=scipy.__version__,numpy=np.__version__,allowed_cpus=len(os.sched_getaffinity(0)),
                     cpu_model=next(x.split(':',1)[1].strip() for x in Path('/proc/cpuinfo').read_text().splitlines()
                                    if x.startswith('model name')),
                     memory_total_kib=next(int(x.split()[1]) for x in Path('/proc/meminfo').read_text().splitlines()
                                           if x.startswith('MemTotal:')))
    save(environment,'environment.json')
    records={}
    for mode in ('dense','compressed'):
        start=time.monotonic()
        job=subprocess.run([sys.executable,__file__,mode])
        if (OUT/(mode+'.json')).exists():
            record=json.loads((OUT/(mode+'.json')).read_text())
        else:
            record=dict(status='process_failure',returncode=job.returncode)
        record.update(fresh_wall_seconds=time.monotonic()-start)
        records[mode]=record
        save(record,mode+'.json')
    merged=dict(environment=environment,status='refused',records=records,metric='max |complex field diff| / max |Dense complex field| by channel')
    if all(r['status']=='published' for r in records.values()):
        with np.load(OUT/'dense.npz') as d, np.load(OUT/'compressed.npz') as c:
            for k in ('incidences','observations'):
                assert np.array_equal(d[k],c[k])
            merged['field_errors']={k:float(np.max(abs(c[k]-d[k]))/np.max(abs(d[k]))) for k in ('VV','HH')}
        c=records['compressed']
        merged['genuine_hmatrix_both_channels']=(c['constructors']==['HMatrixFactor','HMatrixFactor'] and
            len(c['systems'])==2 and all(s['operator_class']=='HMatrixOperator' and s.get('interaction_lists',0)>0
                and s['far_bytes']>0 and s['max_rank']>0 for s in c['systems']))
        merged['status']='passed' if (merged['genuine_hmatrix_both_channels'] and max(merged['field_errors'].values())<1e-8
            and all(v['passed'] and v['basis']==1 for r in records.values() for v in r['channels'].values())) else 'failed_check'
    save(merged,'summary.json')
    print(json.dumps(merged,indent=2))
    if merged['status']!='passed':
        raise SystemExit(1)

if __name__=='__main__':
    if len(sys.argv)==1:
        main()
    else:
        observe(sys.argv[1])
