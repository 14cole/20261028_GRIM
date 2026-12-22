"""Isolated faults. Use one process per scenario and a previously audited dense field."""
import contextlib,sys,os,time,json,types,warnings
from pathlib import Path
import numpy as np
sys.path.insert(0,'base')
import run,radial,panels
from ghost_backend.compressed import nested,runtime
from ghost_backend.compressed.hmatrix_factor import HMatrixFactor as Factor
from ghost_backend.execution.selection import batch_selection_scope
from ghost_backend.execution.errors import OperatorIntegrityError
root,mode,k,out=sys.argv[1:]
radial.install()
panels.install()
h=run.h
h.secrets=types.SimpleNamespace(randbits=lambda bits:4100500)
if mode=='projection':os.environ['GHOST_HMATRIX_PROJECTION_CHECK']='1'
automatic=mode.startswith('auto')
trace=dict(mode=mode,key=k,fills=0,checks=0,projection=0,damage=0,admit=0,corrected=0,reservations=0)
origfill=nested.fill
def fill(plan,oracle,targets,*args):
    trace['fills']+=1
    first=targets[0]
    if mode=='cancel':
        def interrupt(): raise KeyboardInterrupt('cancel fill')
        first.checkpoint=interrupt
    if mode=='reserve':
        ledger=first.ledger
        ledger.budget=ledger.bytes
        prior=ledger.reserve
        def refuse(n):
            trace['reservations']+=1
            return prior(n)
        ledger.reserve=refuse
    if mode=='fit':
        raise h.HMatrixRejected('injected bad fit')
    result=origfill(plan,oracle,targets,*args)
    if mode in {'auto_tear','auto_dual','auto_dense','tear'}:
        target=targets[0]
        block=(target.far or target.near)[0]
        block.u[0,0]+=0.1
        trace['damage']+=1
    return result
nested.fill=fill
admit=runtime.admit_tile_fallback
def tile(*a,**kw):
    trace['admit']+=1
    if mode=='auto_dual': raise MemoryError('injected tile refusal')
    return admit(*a,**kw)
runtime.admit_tile_fallback=tile
project=h._verify_list_action
def projection(*a,**kw):
    trace['projection']+=1
    return project(*a,**kw)
h._verify_list_action=projection
if hasattr(Factor,'_transmission_refine'):
    correct=Factor._transmission_refine
    def measure(self,x,b,residual):
        trace['checks']+=1
        old=self.event.get('transmission_corrected_columns',0)
        if mode=='nan':residual[0,0]=np.nan
        if mode in ('auto_bad','bad','fix'):
            x[0,0]+=1e-5
            np.subtract(self.a.matmul(x),b,out=residual)
        if mode in ('bad','auto_bad'):
            orig=self.factor.apply
            def broken(*args,**kw):
                return np.zeros_like(args[0])
            self.factor.apply=broken
        try:correct(self,x,b,residual)
        finally:
            if mode in ('bad','auto_bad'):self.factor.apply=orig
        trace['corrected']+=self.event.get('transmission_corrected_columns',0)-old
    Factor._transmission_refine=measure
s,path,u,f,p=run.specimen(k)
plan=dict(requested='adaptive',selected='compressed',retry_order=['dense'] if mode in ('auto_dense','auto_bad') else [])
opt=dict(run.automatic_options(2.),factorization='automatic' if automatic else 'compressed',basis_order=p,mesh_strategy='global',
        angle_batch_size=256,assembly_threads=1,blas_threads=1,rhs_compression='off' if mode in ('nan','fix','bad','auto_bad') else 'auto')
start=time.perf_counter()
caught=None
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter('always')
    try:
        with run.execution_scope(opt,limit_blas=True,memory_budget_gib=.01 if mode=='plan' else 2.),run.compact_samples(),(batch_selection_scope(plan) if automatic else contextlib.nullcontext()):
            r=run.solver.solve_monostatic_rcs_2d(s,[f],list(range(361)),geometry_units=u,material_base_dir=path,
                   strict_quality_gate=True,compute_condition_number=True)
    except (KeyboardInterrupt,MemoryError,RuntimeError,ValueError) as e:
        caught=type(e).__name__
        trace.update(error=caught,cause=type(e.__cause__).__name__ if e.__cause__ else None)
    else:
        md=r['metadata']
        assert [(v['theta_inc_deg'],v['polarization']) for v in r['samples']]==[(a,pol) for a in range(361) for pol in ('VV','HH')]
        y=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag'])for v in r['samples']]).reshape(361,2)
        ref=np.load(Path('audits')/k/'ref.npy',allow_pickle=False)
        trace.update(backend=md['linear_backend'],quality=md['quality_gate']['passed'],**run.compare(y,ref))
    trace['warnings']=[q.category.__name__ for q in w]
trace.update(seconds=time.perf_counter()-start,peak_mib=run.peak())
expected={'nan':'TransmissionCorrectionRejected','bad':'TransmissionCorrectionRejected','auto_dual':'MemoryError',
          'cancel':'KeyboardInterrupt','plan':'MemoryError','tear':'OperatorIntegrityError'}.get(mode)
passed=(caught==expected and (caught is not None or (trace['quality'] and trace['misses']==0)))
if mode=='auto_dual':passed &= trace['cause']=='OperatorIntegrityError' and trace['admit']==1
if mode in ('auto_tear','reserve','fit'):passed &= trace['admit']>0
if mode in ('auto_dense','auto_bad'):passed &= trace['admit']==0 and trace.get('backend')=='cpu'
if mode in ('auto_dense','auto_tear','tear','auto_dual'):passed &= trace['damage']==1
if mode=='projection':passed &= trace['projection']>0 and trace['fills']==0
if mode=='fix':passed &= trace['corrected']==722
if mode=='plan':passed &= trace['fills']==0
if mode=='cancel':passed &= trace['fills']==1
if mode=='reserve':passed &= trace['reservations']>0
trace['pass']=passed
print(json.dumps(trace,allow_nan=False),flush=True)
Path(out).write_text(json.dumps(trace,indent=2,allow_nan=False)+'\n')
assert passed
