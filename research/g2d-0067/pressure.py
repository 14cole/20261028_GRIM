"""Measure requested widths under fixed RAM reservations using real compressed admission."""
from pathlib import Path
import sys,time,os,csv,json,warnings
import numpy as np
sys.path.insert(0,'base')
import run,radial,panels
from ghost_backend.compressed import runtime
from ghost_backend.linalg import sweep
from ghost_backend.execution.cpu import configured_batch_size
root,k,mib,w,out=sys.argv[1:]
width=int(w)
budget=int(mib)/1024.
os.environ['GHOST_HMATRIX_EXPERIMENT']='standard'
radial.install()
panels.install()
scene,path,units,f,deg=run.specimen(k)
draws=[]
def seed(bits):
    draws.append(4100500+len(draws))
    return draws[-1]
import types
run.h.secrets=types.SimpleNamespace(randbits=seed)
observed=[]
original=sweep.solve
def capture(factor,b,*a,**kw):
    observed.append(b.shape[1])
    return original(factor,b,*a,**kw)
sweep.solve=capture
opts=dict(run.automatic_options(budget),basis_order=deg,mesh_strategy='global',angle_batch_size=width,
          assembly_threads=1,blas_threads=1,factorization='compressed',rhs_compression='auto')
p=dict(case=k,arm=root,requested=width,cap=int(mib))
start=time.perf_counter()
tick=time.process_time()
with warnings.catch_warnings(record=True) as warn:
    try:
        with run.execution_scope(opts,limit_blas=True,memory_budget_gib=budget),run.compact_samples():
            r=run.solver.solve_monostatic_rcs_2d(scene,[f],list(range(361)),geometry_units=units,
                 material_base_dir=path,strict_quality_gate=True,compute_condition_number=True)
    except MemoryError as exc:
        p['error']=type(exc).__name__
        p['reason']=str(exc).splitlines()[0][:190]
    else:
        md=r['metadata']
        assert md['quality_gate']['passed']
        assert [(x['theta_inc_deg'],x['polarization']) for x in r['samples']]==[(a,t) for a in range(361) for t in ('VV','HH')]
        y=np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in r['samples']],'<c16').reshape(361,2)
        assert np.isfinite(y).all()
        ref=np.load(Path('audit')/k/'ref.npy',allow_pickle=False)
        parts=[v['compressed'] for v in md['compressed_factors']]
        p.update(backend=md['linear_backend'],fields=run.sha(y),paired=max(i['shared_query_targets'] or 1 for i in parts),
            saved=sum(i.get('saved_bytes',0)for i in parts),rhs=md['dense_rhs_column_count'],
            coefficients=sum(i['geometry_coefficients']/max(1,i['shared_query_targets'] or 1)for i in parts),**run.compare(y,ref))
    p.update(issued=observed,warning_count=len(warn))
p.update(seconds=time.perf_counter()-start,cpu=time.process_time()-tick,peak_MiB=run.peak())
with Path(out).open('x') as handle:json.dump(p,handle,allow_nan=False)
print(k,root,mib,w,observed,p.get('error','ok'),p.get('paired'),p.get('saved'),p.get('peak'),flush=True)
