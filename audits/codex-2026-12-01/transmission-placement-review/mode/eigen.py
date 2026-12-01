"""Air-filled Dirichlet membrane eigenfrequencies using independent volume elements."""
from pathlib import Path
import json,sys
import numpy as np
from scipy.sparse.linalg import eigsh
from skfem import MeshTri,Basis,ElementTriP2,ElementTriP3,asm
from skfem.models.poisson import laplace,mass
import triangle
import multitrace
C=299792458.
def contour(path):
    edges,_=multitrace.parse(path)
    exterior=[(a,b) for a,b,l,r in edges if l==0 or r==0]
    for i,(_,b) in enumerate(exterior):np.testing.assert_array_equal(b,exterior[(i+1)%len(exterior)][0])
    return np.array([a for a,_ in exterior])
def solve(poly,h,d,p):
    vertices=[]
    for a,b in zip(poly,np.roll(poly,-1,axis=0)):
        n=max(1,int(np.ceil(np.linalg.norm(b-a)/h)))
        frac=np.r_[np.arange(n)/n,2.**(-np.arange(1,d+1))/n,1.-2.**(-np.arange(1,d+1))/n]
        vertices.extend(a+t*(b-a) for t in sorted(set(frac)))
    vertices=np.array(vertices);idx=np.arange(len(vertices))
    tr=triangle.triangulate({'vertices':vertices,'segments':np.c_[idx,np.roll(idx,-1)]},f'pq26a{0.4*h*h:.12f}Q')
    mesh=MeshTri(tr['vertices'].T,tr['triangles'].T);basis=Basis(mesh,{2:ElementTriP2,3:ElementTriP3}[p](),intorder=2*p)
    area=abs(np.sum(poly[:,0]*np.roll(poly[:,1],-1)-poly[:,1]*np.roll(poly[:,0],-1)))*.5
    assert abs(np.sum(basis.dx)-area)<1e-12
    free=basis.complement_dofs(basis.get_dofs(facets=mesh.boundary_facets()))
    K=asm(laplace,basis)[free][:,free].tocsc();M=asm(mass,basis)[free][:,free].tocsc()
    eigs,v=eigsh(K,k=2,M=M,sigma=0.,v0=np.ones(len(free)),tol=1e-12)
    return {'h':h,'grading_depth':d,'p':p,'free':len(free),'triangles':mesh.nelements,
            'frequencies_GHz':(C*np.sqrt(eigs)/(2*np.pi*1.e9)).tolist(),
            'relative_eigen_residuals':[float(np.linalg.norm(K@x-val*(M@x))/np.linalg.norm(K@x)) for x,val in zip(v.T,eigs)]}
if __name__=='__main__':
    root=Path(__file__).resolve().parent
    pts=contour(root/'oblique.geo')
    res={}
    for tag,poly in [('oblique',pts),('rectangle',np.array([[0.,0.],[.073,0.],[.073,.041],[0.,.041]]))]:
        levels=[(.004,5,2),(.003,6,3),(.002,8,3),(.001,9,3)] if tag=='oblique' else [(.004,3,2),(.002,4,3)]
        res[tag]=[solve(poly,*level) for level in levels]
        print(tag,[r['frequencies_GHz'] for r in res[tag]])
    test=sorted([C*np.hypot(p/.073,q/.041)/(2e9) for p in range(1,4) for q in range(1,4)])[:2]
    assert np.max(np.abs(test-np.array(res['rectangle'][-1]['frequencies_GHz'])))<1e-6
    res['rectangle_exact_GHz']=test
    (root/'eigen.json').write_text(json.dumps(res,indent=2)+'\n')
