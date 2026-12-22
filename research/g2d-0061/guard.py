"""Isolate pressure and cancellation in the experimental far fill, one process per test."""
import json,sys,types
import run,radial,panels
from ghost_backend.compressed import nested
mode=sys.argv[2]
trace=dict(scenario=mode,entered=0,callbacks=0,reservations=0)
radial.install()
panels.install()
h=run.h
h.secrets=types.SimpleNamespace(randbits=lambda bits:4100500)
original=nested.fill
def fill(plan,oracle,targets,*args):
    trace['entered']+=1
    first=targets[0]
    if mode=='cancel':
        def interrupt():
            trace['callbacks']+=1
            raise KeyboardInterrupt('injected checkpoint')
        first.checkpoint=interrupt
    elif mode=='reserve':
        ledger=first.ledger
        ledger.budget=ledger.bytes
        before=ledger.reserve
        def refuse(n):
            trace['reservations']+=1
            return before(n)
        ledger.reserve=refuse
    return original(plan,oracle,targets,*args)
nested.fill=fill
s,path,u,f,p=run.specimen('insert')
opt=dict(run.automatic_options(2.),factorization='compressed',basis_order=p,mesh_strategy='global',
         angle_batch_size=256,assembly_threads=1,blas_threads=1)
try:
    with run.execution_scope(opt,limit_blas=True,memory_budget_gib=.01 if mode=='plan' else 2.),run.compact_samples():
        result=run.solver.solve_monostatic_rcs_2d(s,[f],[0.,60.,105.,224.],geometry_units=u,material_base_dir=path,
                   strict_quality_gate=True,compute_condition_number=True)
        import numpy as np
        trace['returned']=result['metadata']['linear_backend']
        angles=[0,60,105,224]
        pols=['VV','HH']
        x=np.full((len(angles),2),np.nan,dtype=complex)
        for v in result['samples']:
            x[angles.index(v['theta_inc_deg']),pols.index(v['polarization'])]=complex(v['rcs_amp_real'],v['rcs_amp_imag'])
        ref=np.load(sys.argv[3],allow_pickle=False)
        assert np.isfinite(x).all() and result['metadata']['quality_gate']['passed']
        trace['peak']=float(np.max(np.abs(x-ref[angles])/np.max(np.abs(ref),axis=0)))
except (KeyboardInterrupt,MemoryError,RuntimeError,ValueError) as exc:
    trace.update(error=type(exc).__name__,reason=str(exc)[:180])
    if isinstance(exc,KeyboardInterrupt) and not trace['callbacks']:raise
print(json.dumps(trace))
