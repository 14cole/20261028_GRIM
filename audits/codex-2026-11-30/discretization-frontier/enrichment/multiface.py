"""Transfer the fixed single-screen enrichment to two boundaries."""
import argparse,json,resource,time
from pathlib import Path
import numpy as np
from scipy import linalg,special
from methods import single_layer,edge_basis,nodes
p=argparse.ArgumentParser();p.add_argument('case',type=Path);p.add_argument('out',type=Path)
a=p.parse_args()
tic=time.perf_counter()
s=json.loads(a.case.read_text())
k=s['k']
segments=np.array(s['segments'])
direct=segments[:,1]-segments[:,0]
length=np.linalg.norm(direct,axis=1)
tangent=direct/length[:,None]
normal=np.column_stack((-tangent[:,1],tangent[:,0]))
center=segments.mean(axis=1)
half=length/2
dtheta=np.deg2rad(np.arange(180.0))
dirs=np.vstack([np.cos(dtheta),np.sin(dtheta)])
def points(j,t):
    return center[j]+((half[j]*np.cos(t))[:,None]*tangent[j])
def matrix(obst,srct):
    blocks=[]
    for i in range(2):
        row=[]
        for j in range(2):
            if i==j:
                block=single_layer(k*half[j],obst[i],srct[j])
            else:
                delta=points(i,obst[i])[:,None,:]-points(j,srct[j])[None,:,:]
                arg=k*np.linalg.norm(delta,axis=2)
                block=(np.pi/len(srct[j]))*(-.25*special.y0(arg)+.25j*special.j0(arg))
            row.append(half[j]*block)
        blocks.append(row)
    return np.block(blocks)
ti=[nodes(int(np.ceil(s['qfactor']*k*h))+s['margin']) for h in half]
def inc(j,t):
    return np.exp(1j*k*(points(j,t)@dirs))
if s['method']=='hna':
    tc=[nodes(96)]*2
    bases=[edge_basis(ti[j],k*half[j],15) for j in range(2)]
    b=linalg.block_diag(*bases)
    po=np.vstack([2j*k*np.abs(normal[j]@dirs)*np.sin(ti[j])[:,None]*inc(j,ti[j]) for j in range(2)])
    mat=matrix(tc,ti)
    rhs=-np.vstack([inc(j,tc[j]) for j in range(2)])-mat@po
    coef,_,rank,sv=linalg.lstsq(mat@b,rhs,cond=1e-12,lapack_driver='gelsd')
    density=po+b@coef
    dim=b.shape[1]
else:
    mat=matrix(ti,ti)
    density=linalg.solve(mat,-np.vstack([inc(j,ti[j]) for j in range(2)]))
    rank=dim=mat.shape[1]
f=0
for j,sigma in enumerate(np.split(density,[len(ti[0])],axis=0)):
    f+=half[j]*np.pi/len(ti[j])*np.sum(inc(j,ti[j])*sigma,axis=0)
a.out.parent.mkdir(exist_ok=True,parents=True)
np.savez_compressed(a.out.with_suffix('.npz'),angles_rad=dtheta,field=f)
elapsed=time.perf_counter()-tic
a.out.with_suffix('.json').write_text(json.dumps({**s,'dofs':dim,'rank':int(rank),'geometry_read_to_field_export_s':elapsed,'peak_rss_MiB':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024},indent=2)+'\n')
