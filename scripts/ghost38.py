"""Disposable GHOST solve. Reproducible angle and mesh probes only."""
import os,sys,time,json,resource,hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from geo38 import text
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.twod.samples import compact_samples
from ghost_backend.execution.options import automatic_options,execution_scope
from ghost_backend.twod.formulations import combined_regions as cr
from ghost_backend.compressed import hmatrix as hm

def setup(form):
    changed=[]
    if form=='base':return changed
    orig=cr.couplings
    def alter(mesh,layout):
        fresh='combined_couplings' not in layout
        out=orig(mesh,layout)
        if fresh:
            assert out and {rid for i,rid in out}=={0,1,2}
            for key in out:
                i,rid=key
                if rid==0:continue
                if form=='core' and rid==2:out[key]*=-1
                if form=='shell' and rid==1:out[key]*=-1
                if form=='both':out[key]*=-1
                if form.startswith('corex') and rid==2:out[key]*=float(form[5:])
                if form.startswith('shellx') and rid==1:out[key]*=float(form[6:])
            changed.append(layout['polarization'])
        return out
    for modname,mod in list(sys.modules.items()):
        if modname.startswith('ghost_backend'):
            for k,v in list(vars(mod).items()):
                if v is orig:setattr(mod,k,alter)
    return changed

def run(path,family,n,p=1,variant='sample',core=400,loss=0,f=1.48,form='base',fit='dense',seed=20261017):
    src=text(family,n,variant,core,loss)
    shape=build_geometry_snapshot(*parse_geometry(src))
    sha=lambda a:hashlib.sha256(a).hexdigest()
    changes=setup(form)
    hm.secrets=SimpleNamespace(randbits=lambda bits:8619)
    os.environ['GHOST_HMATRIX_EXPERIMENT']='weighted' if fit in ('W','Wq','pair') else 'standard'
    events=[]
    if fit in ('Wq','pair'):
        from allocate import change
        events=change(hm,'Wq')
    if fit=='pair':
        from pair38 import focus
        focus(hm)
    if seed!=20261017:
        orig=hm.HMatrixOperator.__init__
        def init(self,*args,**kw):
            kw['seed']=seed
            orig(self,*args,**kw)
        hm.HMatrixOperator.__init__=init
    opts=dict(automatic_options(8.),assembly_threads=1,blas_threads=1,basis_order=p,
              mesh_strategy='global',factorization='dense' if fit=='dense' else 'compressed',angle_batch_size=256,
              rhs_compression='off' if fit=='dense' else 'auto',dense_residual_storage='auto')
    start=time.perf_counter()
    cpu=time.process_time()
    with execution_scope(opts,limit_blas=True),compact_samples():
        res=solve_monostatic_rcs_2d(shape,[f],list(range(361)),geometry_units='meters',strict_quality_gate=False,compute_condition_number=True)
    wall=time.perf_counter()-start
    cpu=time.process_time()-cpu
    m=res['metadata']
    fields=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in res['samples']]).reshape(361,2)
    assert np.isfinite(fields).all() and m['dense_largest_system']==4*n*p
    assert form=='base' or set(changes)=={'TE','TM'},changes
    ops=m.get('compressed_factors',[]) or []
    rec=dict(family=family,n=n,p=p,variant=variant,core=core,loss=loss,f=f,form=form,fit=fit,seed=seed,geom=sha(src.encode()),
             wall=wall,cpu=cpu,rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,backend=m['linear_backend'],
             digest=sha(fields.tobytes()),condition=m['condition_est_max'],gate=bool(m['quality_gate']['passed']),
             stages=m['runtime_profile']['stage_seconds'],events=events,changed=changes,
             retained=sum(op['compressed'].get('retained_bytes',0) for op in ops)/2**20,
             counter=sum(op['compressed'].get('geometry_coefficients',0) for op in ops),
             ranks=[op['compressed'].get('max_rank',0) for op in ops])
    np.save(path,fields)
    print(json.dumps(rec,allow_nan=False))

if __name__=='__main__':run(sys.argv[1],**json.loads(sys.argv[2]))
