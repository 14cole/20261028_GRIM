"""Independent physical-trace Nyström checks on gap-tip-aligned, nonmatching meshes."""
import sys,os,json,time,resource
from pathlib import Path
import numpy as np
from scipy.linalg import lu_factor,lu_solve
from scipy.linalg.lapack import zgecon
from twin import generate,text,angles,ghz
root=Path(__file__).resolve().parent
survey=Path(os.environ.get('SURVEY',root.parent/'claude/audits/claude-2026-11-30/frontier-review')).resolve()
sys.path.insert(0,str(survey.parents[1]/'claude-2026-11-29/discretization-study/vendor'))
from codex_coated import Mesh,make_mesh,layers
order,depth,ppw,cap=map(int,sys.argv[1:])
start=time.perf_counter()
out=root/'results'/f'trace{order}';out.mkdir(exist_ok=True,parents=True)
loops=generate(order,ppw,depth,.5,cap)
(out/'input.geo').write_text(text(loops))
meshes=[make_mesh(poly[::-1],order,0) for poly in loops]
def col(key):return np.concatenate([getattr(m,key) for m in meshes])
combined=Mesh(*(col(k) for k in ['starts','ends','lengths','panel_normal','z','weights','normal']),meshes[0].t,
              np.r_[meshes[0].owner,meshes[1].owner+len(meshes[0].starts)],order,meshes[0].inv_vander)
k=2*np.pi*ghz*1e9/299792458
D=np.array([np.cos(np.deg2rad(angles)),np.sin(np.deg2rad(angles))])
inc=np.exp(1j*k*(combined.z@D))
S,K=layers(combined,combined.z,k,52,combined.owner,np.tile(combined.t,len(combined.starts)))
meta={};data={}
for pol in ['TE','TM']:
    op=.5*np.eye(len(K))-K if pol=='TE' else k*S
    lu=lu_factor(op);den=lu_solve(lu,inc)
    cond,err=zgecon(lu[0],np.linalg.norm(op,1));assert err==0
    residual=np.max(np.linalg.norm(op@den-inc,axis=0)/np.linalg.norm(inc,axis=0))
    form=-1j*k*(combined.normal@D)*den if pol=='TE' else k*den
    data[pol]=np.sum(combined.weights[:,None]*inc*form,axis=0)
    meta[pol]=dict(residual=float(residual),condition1=float(1/cond))
    assert residual<1e-9 and np.isfinite(data[pol]).all()
np.savez_compressed(out/'fields.npz',angles=angles,**data)
meta.update(order=order,depth=depth,regular_ppw=ppw,facing_h_over_gap=cap,unknowns=len(K),near_order=52,elapsed_s=time.perf_counter()-start,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
(out/'record.json').write_text(json.dumps(meta,indent=2)+'\n')
print(meta)
