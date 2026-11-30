"""Direct physical traces in the unbounded exterior and one disjoint dielectric region."""
from pathlib import Path
import argparse
import json
import resource
import time
import numpy as np
from scipy.linalg import lu_factor, lu_solve
from scipy.linalg.lapack import zgecon
from quadrature_vendor import make_mesh, layers, C0

HERE=Path(__file__).resolve().parent
ANGLES=np.arange(0.,360.,2.)

def read_pair():
    loops=[]
    mode=None
    for line in (HERE/'near.geo').read_text().splitlines():
        if line.startswith('properties:'):
            mode=int(line.split()[1])
            assert mode in (2,3)
            loops.append((mode, []))
        elif line.lower() in ('ibcs:','dielectrics:'):
            mode=None
        elif mode and len(line.split())==4:
            loops[-1][1].append(np.array(line.split()[:2],float))
        elif mode is None and len(line.split())==5 and line.split()[0]=='1':
            er,ei,mr,mi=map(float,line.split()[1:])
    assert [x[0] for x in loops]==[2,3]
    # Clockwise .geo top-level loops; normals in the layer code are from CCW.
    return [np.array(x[1])[::-1] for x in loops],complex(er,ei),complex(mr,mi)

def solve(order,depth,q):
    start=time.monotonic()
    curves,eps,mu=read_pair()
    m=[make_mesh(v,order,depth) for v in curves]
    n,d=[len(x.z) for x in m]
    k=2*np.pi*5.e9/C0
    source=np.vstack([v.z for v in m])
    normal=np.vstack([v.normal for v in m])
    weights=np.concatenate([v.weights for v in m])
    N=n+d
    def boundaries(mesh, targets, wave, idx=None):
        owner=nodes=None
        if idx is not None:
            begin,end=idx
            owner=np.full(len(targets),-1)
            nodes=np.zeros(len(targets))
            owner[begin:end]=mesh.owner
            nodes[begin:end]=np.tile(mesh.t,len(mesh.starts))
        return layers(mesh,targets,wave,q,owner,nodes)
    eS,eD=boundaries(m[0],source,k,(0,n))
    dS,dD=boundaries(m[1],source,k,(n,N))
    iS,iD=boundaries(m[1],m[1].z,k*np.sqrt(eps*mu),(0,d))
    # Exterior trace: (I/2-D)u + S*q = inc. Last row block imposes
    # (I/2+D_in)u_diel - beta*S_in*q_ext = 0. q variables scaled by k.
    eD=-eD; eD[np.arange(n),np.arange(n)] += 0.5
    dD=-dD;dD[n+np.arange(d),np.arange(d)] += 0.5
    iD[np.diag_indices(d)]+=0.5
    phase=np.deg2rad(ANGLES)
    vec=np.array([np.cos(phase),np.sin(phase)])
    inc=np.exp(1j*k*(source@vec)); normals=normal@vec
    rhs=np.vstack([inc,np.zeros((d,len(ANGLES)),complex)])
    metrics={};out={}
    for pol,beta in [('TE',eps),('TM',mu)]:
        mat=np.zeros((N+d,N+d),complex)
        mat[:N,:n]=eD if pol=='TE' else k*eS
        mat[:N,n:N]=dD
        mat[:N,N:]=k*dS
        mat[N:,n:N]=iD
        mat[N:,N:]=-beta*k*iS
        lu=lu_factor(mat)
        trace=lu_solve(lu,rhs)
        rc,flag=zgecon(lu[0],np.linalg.norm(mat,1))
        assert flag==0
        u=np.zeros_like(inc);dq=np.zeros_like(inc)
        u[n:]=trace[n:N]
        dq[n:]=k*trace[N:]
        if pol=='TE':u[:n]=trace[:n]
        else:dq[:n]=k*trace[:n]
        out[pol]=np.sum(weights[:,None]*inc*(dq-1j*k*normals*u),axis=0)
        metrics[pol]=dict(cond1=float(1/rc),relative_residual=float(np.max(np.linalg.norm(mat@trace-rhs,axis=0)/np.linalg.norm(rhs,axis=0))))
        del mat, lu, trace
    folder=HERE/'results'/f'trace-o{order}-d{depth}-q{q}'
    folder.mkdir(exist_ok=True,parents=True)
    np.savez_compressed(folder/'fields.npz',angles=ANGLES,**out)
    info=dict(unknowns_per_polarization=N+d,boundary_nodes=N,order=order,depth=depth,quad=q,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,elapsed_s=time.monotonic()-start,channels=metrics)
    (folder/'record.json').write_text(json.dumps(info,indent=2)+'\n')
    print(order,depth,info['elapsed_s'],info['peak_MiB'],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('order',type=int);p.add_argument('depth',type=int);p.add_argument('quadrature',type=int)
    x=p.parse_args();solve(x.order,x.depth,x.quadrature)
