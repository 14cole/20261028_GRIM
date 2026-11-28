"""Public 360-angle solve with limits and an independent residual replay per returned column."""
import argparse
import hashlib
import json
import os
import platform
import resource
import sys
import time
import traceback
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('checkout',type=Path)
p.add_argument('output',type=Path)
p.add_argument('--panels',type=int,default=2048,help='Panels per specified square edge')
p.add_argument('--budget',type=float,default=2.0,help='Public GHOST RAM budget, GiB')
p.add_argument('--address',type=float,default=3.0,help='Linux RLIMIT_AS per process, GiB')
p.add_argument('--ghz',type=float,default=2.0)
p.add_argument('--draw-only',action='store_true',help='Omit audit replays and numerical instrumentation')
args=p.parse_args()
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
limit=int(args.address*1024**3)
resource.setrlimit(resource.RLIMIT_AS,(limit,limit))
import numpy as np
import scipy
sys.path.insert(0,str(args.checkout.resolve()/'tools/GHOST'))
from ghost_backend.compressed.hmatrix_factor import HMatrixFactor
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.execution import memory_budget
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.linalg import sweep
from ghost_backend.twod import solver
geometry=args.checkout/'tools/GHOST/ghost_backend/geometry/geometries/material_examples/type2_pec.geo'
source=geometry.read_text().replace('properties: 2 0 0 0 0',f'properties: 2 {args.panels} 0 0 0')
snap=build_geometry_snapshot(*parse_geometry(source))
out=dict(panels_per_edge=args.panels,budget_gib=args.budget,rlimit_as_bytes=limit,
    geometry_sha256=hashlib.sha256(source.encode()).hexdigest(),ghz=args.ghz,
    instrumented=not args.draw_only,angles='0, 1, ..., 359 deg',threads=1,
    python=platform.python_version(),numpy=np.__version__,scipy=scipy.__version__,
    affinity=sorted(os.sched_getaffinity(0)),cgroup_memory=next((Path(p).read_text().strip() for p in ('/sys/fs/cgroup/memory.max','/sys/fs/cgroup/memory/memory.limit_in_bytes') if Path(p).exists()),'unknown'),
    batches=[])
srcroot=args.checkout/'tools/GHOST/ghost_backend'
out['audited_sources_sha256']={p:hashlib.sha256((srcroot/p).read_bytes()).hexdigest() for p in (
    'linalg/sweep.py','compressed/hmatrix_factor.py','twod/solver.py','twod/geometry.py','twod/operators.py',
    'compressed/regional_coefficients.py')}
checks=[]
arrs={}
def usage():
    status=Path('/proc/self/status').read_text().splitlines()
    return {key:int(next(l for l in status if l.startswith(key+':')).split()[1])*1024 for key in ('VmPeak','VmHWM','VmRSS','VmSize')}
def denomin(norm,x,b):
    return np.maximum(norm*np.max(abs(x),axis=0)+np.max(abs(b),axis=0),1e-300)
def audit_returned(factor,solution,b):
    op=factor.a
    rs=op.compression_rows[op.position]
    cs=op.compression_columns[op.position]
    row=op.order[op.sample_rows]
    entries=[]
    for first in range(0,b.shape[1],16):
        take=slice(first,first+16)
        x=solution[:,take]
        rhs=b[:,take]
        r=op@x-rhs
        exact=op.sample_values@x[op.order]-rhs[row]
        physical=np.max(abs(exact),axis=0)/denomin(op.operator_norm,x,rhs)
        scaled_den=denomin(op.dimensionless_norms[0],x/cs[:,None],rhs*rs[:,None])
        scaled_exact=np.max(abs(exact)*rs[row,None],axis=0)/scaled_den
        scaled_full=np.max(abs(r)*rs[:,None],axis=0)/scaled_den
        bounded=factor.physical_errors(x,rhs,r)
        entries.append(np.vstack([bounded,scaled_full,physical,scaled_exact]))
    return np.concatenate(entries,axis=1)
if not args.draw_only:
    native_sample=HMatrixFactor.sampled_errors
    def sample(factor,x,b):
        t=time.perf_counter()
        result=native_sample(factor,x,b)
        checks.append(dict(width=b.shape[1],maximum=float(result.max()),seconds=time.perf_counter()-t))
        return result
    HMatrixFactor.sampled_errors=sample
    reconstruction_calls=[]
    if hasattr(HMatrixFactor,'reconstruction_errors'):
        reconstruct=HMatrixFactor.reconstruction_errors
        def check_reconstruction(factor,x,b,r):
            t=time.perf_counter()
            start=len(checks)
            result=reconstruct(factor,x,b,r)
            reconstruction_calls.append(dict(width=b.shape[1],seconds=time.perf_counter()-t,
                exact_row_block_widths=[row['width'] for row in checks[start:]],
                combined_max=float(result[0].max()),sampled_max=float(result[1].max())))
            return result
        HMatrixFactor.reconstruction_errors=check_reconstruction
    original=sweep.solve
    def solve(factor,b,*v,**kw):
        start=len(checks)
        gate_start=len(reconstruction_calls)
        stats=factor.event.get('sweep_compression',{})
        before=stats.get('accepted_batches',0)
        t=time.perf_counter()
        value=original(factor,b,*v,**kw)
        dt=time.perf_counter()-t
        stats=factor.event.get('sweep_compression',{})
        rec=dict(kind=type(factor).__name__,n=len(b),width=b.shape[1],accepted=stats.get('accepted_batches',0)>before,
                 sweep_seconds=dt,sample_calls=checks[start:],reconstruction_calls=reconstruction_calls[gate_start:],usage_pre_replay=usage(),stats=dict(stats))
        if isinstance(factor,HMatrixFactor):
            ledger=memory_budget.current()
            rec['memory_caps']=memory_budget.reservation_caps()
            rec['stable_budget_gib']=ledger.stable() if ledger is not None else None
            if ledger is not None and ledger.plan:
                rec['phase_peak_bytes']=ledger.plan['phase_bytes']
                rec['paired']=ledger.plan.get('hmatrix_pairing')
                rec['storage_budget_bytes']=ledger.plan.get('storage_budget_bytes')
            rec['rows']=len(factor.a.sample_rows)
            t=time.perf_counter()
            errors=audit_returned(factor,value,b)
            rec['replay_seconds']=time.perf_counter()-t
            rec['max_errors']=errors.max(axis=1).tolist()
            arrs['block_'+str(len(out['batches']))]=errors
        out['batches'].append(rec)
        print('batch',rec['n'],rec['width'],rec['kind'],rec['accepted'],rec.get('max_errors'),flush=True)
        return value
    sweep.solve=solve
t=time.perf_counter()
try:
    with cpu_allocation_scope(1):
        result=solver.solve_monostatic_rcs_2d(snap,[args.ghz],list(range(360)),geometry_units='meters',strict_quality_gate=True,
              execution_options=dict(factorization='compressed',assembly_threads=1,blas_threads=1,rhs_compression='auto',
                   basis_order=1,mesh_strategy='global',ram_budget_gib=args.budget))
    out['elapsed_s']=time.perf_counter()-t
    meta=result['metadata']
    out.update(quality=meta['quality_gate']['passed'],linear_backend=meta.get('linear_backend'),
               unknowns=meta.get('dense_largest_system'),panels=meta.get('panel_count_max'))
    numeric={}
    for chan,rows in result['co_solved_samples'].items():
        for k,v in rows[0].items():
            if isinstance(v,(int,float,np.number)):
                a=np.asarray([row[k] for row in rows],dtype='<f8'); assert a.shape==(360,)
                numeric[chan+'_'+k]=a
    assert len(numeric)==18
    np.savez_compressed(args.output.with_suffix('.npz'),**numeric)
    if arrs:
        np.savez_compressed(args.output.with_name(args.output.stem+'-checks.npz'),**arrs)
    out['passed']=True
except Exception:
    out['passed']=False
    out['exception']=traceback.format_exc()
    raise
finally:
    out['usage']=usage()
    out['elapsed_s']=out.get('elapsed_s',time.perf_counter()-t)
    args.output.write_text(json.dumps(out,indent=2,default=str)+'\n')
    print('end',out['passed'],out['elapsed_s'],out['usage'],flush=True)
