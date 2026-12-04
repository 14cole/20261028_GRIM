from pathlib import Path
import argparse, hashlib, json, os, math, platform, sys, time
try:
    import resource
except ImportError:
    resource=None
import numpy as np
import scipy
from types import FunctionType
p=argparse.ArgumentParser()
p.add_argument('root'); p.add_argument('geo'); p.add_argument('out'); p.add_argument('--cores',type=int,default=4); p.add_argument('--angle',type=float,default=30.)
p.add_argument('--mesh-check',action='store_true'); p.add_argument('--reference'); a=p.parse_args(); out=Path(a.out)
sys.path.insert(0,str(Path(a.root)/'tools/GHOST'))
from ghost_backend.execution import options as op
from ghost_backend.compressed import hmatrix as hm, hmatrix_factor as hf
from ghost_backend.compressed import factor as cf
from ghost_backend.linalg import hierarchical as hierarchy
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.linalg.refined_lu import linear_precision
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey
from threadpoolctl import threadpool_info
start=time.monotonic()
f=out.with_suffix('.jsonl').open('w')
def emit(kind,**values):
    print(json.dumps(dict(kind=kind,**values),default=str),file=f,flush=True)
def dig(x):
    if x is None:return None
    x=np.ascontiguousarray(x)
    return hashlib.sha256(memoryview(x).cast('B')).hexdigest()[:24]
emit('host',python=sys.version,platform=platform.platform(),numpy=np.__version__,scipy=scipy.__version__,cores=a.cores,cpu_affinity=sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None,blas=threadpool_info())
if a.angle:
    old=hierarchy.spatial_order; g=dict(old.__globals__)
    split=FunctionType(old.__code__,g,old.__name__,old.__defaults__,old.__closure__);g['spatial_order']=split
    def rotated(coords,ids,leaf=128):
        xy=np.array(coords,copy=True);theta=math.radians(a.angle);c,s=math.cos(theta),math.sin(theta)
        xy[:,:2]=xy[:,:2]@np.array([[c,s],[-s,c]])
        return split(xy,ids,leaf)
    hierarchy.spatial_order=hm.spatial_order=rotated
prior=hm.HMatrixOperator._evidence
def evidence(self,n):
    prior(self,n)
    key=dict(n=self.n,pol=getattr(self.oracle,'pol',None),tol=self.tolerance)
    emit('assembly',**key,order=dig(self.order),sampleids=dig(self.sample_rows),samples=dig(self.sample_values),norm=self.compression_norm)
    for kind,rows in [('near',self.near),('far',self.far),('dense_far',self.dense_far)]:
        for b in rows:
            emit(kind,**key,row=b.row,start=b.start,stop=b.stop,columns=dig(b.columns),u=dig(b.u),v=dig(b.v))
hm.HMatrixOperator._evidence=evidence
build=hf.HMatrixSystem.build
def build_trace(self,oracle,ids):
    node=build(self,oracle,ids)
    emit('inverse_node',n=len(ids),start=int(self.operator.position[ids[0]]),tol=self.tolerance,pol=getattr(self.operator.oracle,'pol',None),lu=dig(node.lu[0]) if node.lu else None,piv=dig(node.lu[1]) if node.lu else None)
    return node
hf.HMatrixSystem.build=build_trace
gmres=cf.CompressedFactor._gmres
def gmres_trace(self,b,x,trans):
    emit('gmres',rhs=dig(b),x=dig(x),cols=b.shape[1],trans=trans,tol=self.tolerance)
    return gmres(self,b,x,trans)
cf.CompressedFactor._gmres=gmres_trace
# Once the count matches, record the ordinary 6-GiB construction path and
# the memory-dependent choice of inverse, independently of any field comparison.
old_asm=hm._assemble
def observe_assembly(oracle,targets):
    for t in targets:
        emit('before_assembly',size=t.n,order=dig(t.order),coordinates=dig(t.coordinates),tol=t.tolerance,pol=getattr(t.oracle,'pol',None))
        if t.n != 20079: raise RuntimeError('Expected 20,079 controller unknowns, got '+str(t.n))
    if a.mesh_check: raise SystemExit(0)
    return old_asm(oracle,targets)
hm._assemble=observe_assembly
upgrade=cf.CompressedFactor._upgrade_preconditioner
def observe_upgrade(self):
    value=upgrade(self)
    emit('upgrade',accepted=bool(value),tolerance=self.tolerance,pol=getattr(self.a.oracle,'pol',None),event=self.event.get('preconditioner_upgrade'))
    return value
cf.CompressedFactor._upgrade_preconditioner=observe_upgrade
fresh=cf.CompressedFactor._fresh_build
def observe_build(self,*args,**kwargs):
    try:return fresh(self,*args,**kwargs)
    finally: emit('fresh_inverse',tol=getattr(self,'tolerance',None),evidence={k:v for k,v in self.event.items() if k in ('coarse_rejection','compact_preconditioner','preconditioner_hint')})
cf.CompressedFactor._fresh_build=observe_build
# Consecutive hashes of admitted backward-error probes distinguish a changed
# input RHS, inverse result, and the GMRES stop on otherwise identical inputs.
back=hf.HMatrixFactor._backward_errors
def observe_residual(self,x,b,r,trans):
    out=back(self,x,b,r,trans)
    if self.event.get('rhs_batches',0)==0:
        emit('probe_error',tol=self.tolerance,trans=trans,rhs=dig(b),x=dig(x),residual=dig(r),error=float(np.max(out[0])))
    return out
hf.HMatrixFactor._backward_errors=observe_residual
opts=op.validate_options(dict(op.EFFICIENT_DEFAULTS,factorization='compressed',mesh_strategy='local',basis_order=3,ram_budget_gib=6.))
snapshot=build_geometry_snapshot(*parse_geometry(Path(a.geo).read_text()))
snapshot.update(_2d_hp_coarsening=4.,_2d_hp_refinements={})
kwargs=dict(geometry_snapshot=snapshot,frequencies_ghz=[500.],elevations_deg=list(range(0,360,2)),geometry_units='meters')
try:
    with op.cpu_allocation_scope(a.cores), op.execution_scope(opts,limit_blas=True),linear_precision('double'),compact_samples():
        result=run_fresh(solve_monostatic_rcs_2d_survey,kwargs,opts,'double',False,frequency_workers=1)
    fields={p:np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in result['co_solved_samples'][c]]) for p,c in [('TE','VV'),('TM','HH')]}
    np.savez(out.with_suffix('.npz'),**fields)
    err=None
    if a.reference:
        with np.load(a.reference) as ref:
            err={k:float(np.max(abs(v-ref[k]))/np.max(abs(ref[k]))) for k,v in fields.items()}
    emit('outcome',outcome='published',max_field_err=err,peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024 if resource else None,wall=time.monotonic()-start)
except Exception as e:
    import traceback
    emit('outcome',outcome='exception',error=repr(e),stack=traceback.format_exc(),wall=time.monotonic()-start)
f.close()
