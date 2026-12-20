"""Construct the matched single-channel reference and 361 adjoints in private scratch."""
import os,sys,time,hashlib,json
from pathlib import Path
import numpy as np
sys.path.insert(0,os.environ["G"]+"/scripts")
import benchmark_twod_asymmetric as b
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_single_polarization as single
from ghost_backend.execution.options import validate_options
from ghost_backend.linalg.refined_lu import linear_precision
import shell,cases,dual
def scene(tag):
    if tag=='ellipse':
        os.environ.update(OFFSET_TEST='1',SLIM='0')
        return shell.geometry(b,400,2208)
    return cases.shape(b,tag)
def execute(tag,compressed):
    s,d,f,u=scene(tag)
    cfg=validate_options(dict(assembly_threads=1,blas_threads=1,basis_order=1,mesh_strategy='global',
        factorization='compressed' if compressed else 'dense',angle_batch_size=256,rhs_compression='off'))
    with b.execution_scope(cfg,limit_blas=True),b.compact_samples(),linear_precision('double'):
        return single(s,[f],list(range(361)),'TM',geometry_units=u,material_base_dir=d,strict_quality_gate=False,compute_condition_number=True,cfie_alpha=0.)
def reference(tag,store,folder="flux"):
    audit=dual.Audit()
    orig=b.sweep.solve
    out=[]
    def hook(f,B,*args,**kw):
        before=B.copy()
        x=orig(f,B,*args,**kw)
        audit.prepare(f,x,before,2+len(out))
        if not out:
            np.save(store/'A.npy',np.asarray(f.a,order='C'))
            np.save(store/'scale.npy',f._condition_scaling[0])
        out.append((x,before,audit.z,audit.L))
        return x
    b.sweep.solve=hook
    now=time.perf_counter()
    v=execute(tag,False)
    x,rhs,z,L=[np.column_stack(p) for p in zip(*out)]
    field=np.array([complex(t['rcs_amp_real'],t['rcs_amp_imag']) for t in v['samples']])
    err=float(abs(np.einsum('ij,ij->j',L,x)-field).max()/abs(field).max())
    assert err<1e-11 and len(out)==2 and x.shape[1]==361
    np.savez(store/'sol.npz',x=x,z=z,b=rhs,field=field)
    data=dict(test=tag,shape=x.shape,seconds=time.perf_counter()-now,closure=err,
              sha=hashlib.sha256(field.tobytes()).hexdigest(),cond=v['metadata']['condition_est_max'],parts=audit.tests)
    print(data,flush=True)
    with open(folder+'/'+tag+'-ref.json','x') as fp:json.dump(data,fp,allow_nan=False)
if __name__=='__main__':reference(sys.argv[1],Path(sys.argv[2]))
