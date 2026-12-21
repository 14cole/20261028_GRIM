"""Fixed Linux feasibility panel. No geometry-specific selection in the algorithms."""
from pathlib import Path
import os, hashlib, json, numpy as np
from shapes import geometry,FREQ
from ghost_backend.twod import solver
from ghost_backend.twod.samples import compact_samples
from ghost_backend.execution.options import execution_scope

CASES=('notch','shield','ramp','prism','backed','offset','gap','bridge',
       'fin','lip','strips','magnet','foil','insert','islands','loose')
def problem(name,scale):
    assert name in CASES
    s,folder,units=geometry(Path(os.environ['G']),name)
    for seg in s['segments']:
        k=int(seg['properties'][1])
        if k>0:seg['properties'][1]=str(max(8,round(k*scale)))
    f=FREQ[name] if name!='foil' else .31*scale
    return s,folder,units,f

def call(name,scale,mode,angles):
    s,folder,units,f=problem(name,scale)
    sha=hashlib.sha256(json.dumps(({k:v for k,v in s.items() if k!='source_path'},units),sort_keys=True).encode()).hexdigest()
    opt=dict(basis_order=1,mesh_strategy='global',assembly_threads=1,blas_threads=1,
        factorization=mode,angle_batch_size=256,dense_residual_storage='memory',
        rhs_compression='off' if mode=='dense' else 'auto')
    with execution_scope(opt,limit_blas=True,memory_budget_gib=5.5),compact_samples():
        result=solver.solve_monostatic_rcs_2d(s,[f],angles,geometry_units=units,material_base_dir=folder,
                    strict_quality_gate=True,compute_condition_number=True)
    m=result['metadata']
    assert m['quality_gate']['passed'] and m['condition_est_max']<=1e6
    assert m['linear_backend']==('cpu' if mode=='dense' else 'cpu_hmatrix'),m['linear_backend']
    z=result['samples']
    assert [(t['frequency_ghz'],t['theta_inc_deg'],t['polarization']) for t in z]==[(f,i,p) for i in angles for p in ('VV','HH')]
    fields=np.array([complex(a['rcs_amp_real'],a['rcs_amp_imag']) for a in z]).reshape(len(angles),2)
    assert np.isfinite(fields).all()
    return fields,m,f,sha
