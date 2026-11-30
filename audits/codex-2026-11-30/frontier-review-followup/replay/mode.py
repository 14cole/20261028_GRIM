"""Independent interior Dirichlet eigenmode check on the outer literal contour alone (P1 triangular FEM)."""
import argparse,json
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import eigsh

def boundary(geo):
    edges={}; take=False
    for line in geo.read_text().splitlines():
        t=line.split()
        if line.startswith('properties:'):
            take=t[1]=='3'
        elif line.startswith(('Segment:','IBCS_','Dielectrics:')):
            take=False
        elif take and len(t)==4:
            edge=tuple(float(i) for i in t); a=tuple(round(v,14) for v in edge[:2]);b=tuple(round(v,14) for v in edge[2:]);assert a not in edges;edges[a]=b
    cur=next(iter(edges));out=[]
    while cur in edges:out.append(cur);cur=edges.pop(cur)
    assert not edges and cur==out[0]
    x=np.array(out);u=x-np.roll(x,1,axis=0);v=np.roll(x,-1,axis=0)-x
    cross=u[:,0]*v[:,1]-u[:,1]*v[:,0]
    return x[np.abs(cross)>1e-14]
def eig(poly,n):
    center=poly.mean(0)
    nodes=[];lu={};tri=[];boundary_indices=set()
    def vid(v):
        k=tuple(np.round(v,14))
        if k not in lu:lu[k]=len(nodes);nodes.append(v)
        return lu[k]
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        z={}
        for i in range(n+1):
            for j in range(n+1-i):
                q=center+(a-center)*(i/n)+(b-center)*(j/n)
                z[i,j]=vid(q)
                if i+j==n:boundary_indices.add(z[i,j])
        for i in range(n):
            for j in range(n-i):
                tri.append([z[i,j],z[i+1,j],z[i,j+1]])
                if i+j<n-1:tri.append([z[i+1,j],z[i+1,j+1],z[i,j+1]])
    ii=np.array(tri);x=np.asarray(nodes)[ii]
    B=np.roll(x,-1,axis=1)-np.roll(x,-2,axis=1)
    det=(x[:,1,0]-x[:,0,0])*(x[:,2,1]-x[:,0,1])-(x[:,1,1]-x[:,0,1])*(x[:,2,0]-x[:,0,0])
    assert np.all(det>0) or np.all(det<0) # fan stays inside every edge
    area=abs(det)/2
    K=np.einsum("tik,tjk->tij",B,B)/(4*area[:,None,None])
    M=area[:,None,None]*(np.ones((3,3))+np.eye(3))/12
    a=np.broadcast_to(ii[:,:,None],K.shape).ravel(); b=np.broadcast_to(ii[:,None,:],K.shape).ravel()
    free=np.asarray(sorted(set(range(len(nodes)))-boundary_indices))
    def matrix(V):return sparse.coo_matrix((V.ravel(),(a,b)),shape=(len(nodes),len(nodes))).tocsr()[free][:,free]
    s=eigsh(matrix(K),k=3,M=matrix(M),sigma=0.,which='LM',v0=np.cos(np.arange(len(free))),return_eigenvectors=False)
    return dict(free=len(free),elements=len(ii),GHz=(np.sqrt(np.sort(s))*299792458/(2*np.pi*1e9)).tolist())
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('geo',type=Path);ap.add_argument('--out',type=Path,default=Path(__file__).parent/'results/eigen.json');args=ap.parse_args()
    shapes={'held':boundary(args.geo),'rectangle':np.array([[0,0],[.060,0],[.060,.040],[0,.040]])}
    allr={}
    for name,p in shapes.items():
        r={n:eig(p,n) for n in (12,24,48,96)};F=np.array(r[96]['GHz']);F2=np.array(r[48]['GHz'])
        x=(4*F-F2)/3
        rec={'polygon_m':p.tolist(),'levels':r,'quadratic_extrapolation':x.tolist(),'previous_quadratic_extrapolation':((4*F2-np.array(r[24]['GHz']))/3).tolist()}
        if name=='rectangle':
            ref=sorted({299792458*np.hypot(m/.060,n/.040)/(2e9) for m in range(1,5) for n in range(1,5)})[:3]
            rec['analytic_GHz']=ref
            assert np.max(abs(x-ref))<5e-5
        allr[name]=rec
    args.out.write_text(json.dumps(allr,indent=2)+'\n');print(allr['held']['quadratic_extrapolation'],allr['held']['previous_quadratic_extrapolation'])
