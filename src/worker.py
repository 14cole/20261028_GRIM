"""One timed solve in a new, isolated Python process."""
import sys, os, time, json, hashlib, platform
from pathlib import Path
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import numpy as np
import scipy, psutil
from scenes import geometry

def main(root, case, freq, mode, threads, out):
    sys.path.insert(0,str(root))
    from ghost_backend.execution.options import execution_scope
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.twod.samples import compact_samples
    from ghost_backend.twod import solver
    from ghost_backend.linalg.refined_lu import linear_precision
    if root not in Path(solver.__file__).resolve().parents:
        raise ValueError('unexpected source')
    if case in ('sheet','gap','airfoil'):
        p=root/'ghost_backend/airfoil.geo' if case=='airfoil' else HERE.parent/'fixtures'/(case+'.geo')
        snap=build_geometry_snapshot(*parse_geometry(p.read_text(encoding='utf-8-sig')))
    else:
        n=dict(metal=1080,magnet=500,pair=260,coat=344,grain=260,dielectric=512)[case]
        snap=geometry(SimpleNamespace(build_geometry_snapshot=build_geometry_snapshot,parse_geometry=parse_geometry),case,n)
    src=json.dumps(snap,sort_keys=True,default=str).encode()
    opts=dict(assembly_threads=threads,blas_threads=threads,basis_order=1,mesh_strategy='global',
              factorization=mode,angle_batch_size=256,rhs_compression='auto',dense_residual_storage='auto')
    t=time.perf_counter()
    c=time.process_time()
    with execution_scope(opts,limit_blas=True),compact_samples(),linear_precision('double'):
        res=solver.solve_monostatic_rcs_2d(snap,[freq],list(range(361)),geometry_units='inches' if case=='airfoil' else 'meters',
               material_base_dir=str(root),strict_quality_gate=False,compute_condition_number=True)
    elapsed=time.perf_counter()-t
    cpu=time.process_time()-c
    if sys.platform=='win32':
        mem=psutil.Process().memory_info()
        rss=mem.peak_wset/1048576
        commit=mem.peak_pagefile/1048576
    else:
        import resource
        rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
        commit=None
    meta=res['metadata']
    fields=np.full((361,2),np.nan,complex)
    for v in res['samples']:
        angle=v['theta_inc_deg']
        if int(angle)!=angle or not 0<=angle<=360 or v['frequency_ghz']!=freq:
            raise ValueError('bad sample key')
        i,j=int(angle),('VV','HH').index(v['polarization'])
        if np.isfinite(fields[i,j]):raise ValueError('duplicate sample')
        fields[i,j]=complex(v['rcs_amp_real'],v['rcs_amp_imag'])
    if len(res['samples'])!=722 or not np.isfinite(fields).all():raise ValueError('missing field')
    cs=meta.get('compressed_factors',[]) or []
    record=dict(case=case,frequency=freq,threads=threads,mode=mode,seconds=elapsed,cpu=cpu,peak=rss,commit=commit,
                os=platform.system(),python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,
                input_sha=hashlib.sha256(src).hexdigest(),field_sha=hashlib.sha256(fields.tobytes()).hexdigest(),
                unknowns=meta['dense_largest_system'],backend=meta['linear_backend'],cond=meta['condition_est_max'],
                gate=bool(meta['quality_gate']['passed']),stages=meta['runtime_profile']['stage_seconds'],
                operators=[{k:op['compressed'][k] for k in ('max_rank','retained_bytes','geometry_coefficients','compact_sampling') if k in op.get('compressed',{})} for op in cs],
                irank=max([q['max_rank'] for op in cs for q in op.get('preconditioners',[])]+[0]),
                values=fields.view(np.float64).tolist())
    out.write_text(json.dumps(record,allow_nan=False),encoding='utf8')

if __name__=='__main__':
    root,case,freq,method,threads,out=sys.argv[1:]
    main(Path(root).resolve(),case,float(freq),method,int(threads),Path(out))
