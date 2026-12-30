"""Four isolated diagnostics for the 153e3a44 estimator. No application writes."""
from evidence8 import *
from unittest.mock import patch
import inspect,textwrap

def align(tri,direction,basis):
    """Choose a rigid basis from face centers. Preserve the radar's VV/HH directions."""
    centers=tri.mean(axis=1)
    q=centers-centers.mean(axis=0)
    def axis(a):
        lengths=np.linalg.norm(a,axis=1)
        i=np.flatnonzero(lengths>lengths.max()*(1.-1.e-10))[0]
        return a[i]/lengths[i]
    x=axis(q)
    y=axis(q-np.outer(q@x,x))
    z=np.cross(x,y)
    h=q@z
    j=np.flatnonzero(abs(h)>abs(h).max()*(1.-1.e-10))[0]
    R=np.array([x,y,z*np.sign(h[j])]).T
    np.testing.assert_allclose(R.T@R,np.eye(3),atol=2e-14,rtol=0)
    world=np.stack(m._pol_unit_vectors(direction),axis=2)@basis
    tri=np.round(tri@R,10)
    # Put the lexicographically smallest corner first. Let MeshShape orient closed parts.
    k=np.lexsort(tuple(tri[:,:,j] for j in [2,1,0]))[:,0]
    tri=tri[np.arange(len(tri))[:,None],(k[:,None]+np.arange(3))%3]
    look=np.round(direction@R,12)
    look=look/np.linalg.norm(look,axis=1)[:,None]
    here=np.stack(m._pol_unit_vectors(look),axis=1)@R.T@world
    np.testing.assert_allclose(here.swapaxes(1,2)@here,np.broadcast_to(np.eye(2),here.shape),rtol=0,atol=3e-12)
    return tri,look,here

def invariants(tri):
    n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    return np.linalg.norm(n,axis=1).sum()/2,(n*tri[:,0]).sum()/6

def canonical(index):
    first=index.argmin(axis=1)
    ids=index[np.arange(len(index))[:,None],(first[:,None]+np.arange(3))%3]
    return ids[np.lexsort(ids.T[::-1])]

def planar(t,stats=None):
    """Local Delaunay flips within planar patches on closed, uniform, bare manifolds."""
    pts,inv=np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
    triangles=canonical(inv.reshape(-1,3))
    extent=np.linalg.norm(np.ptp(pts,axis=0))
    norm=lambda a:np.linalg.norm(a,axis=1)
    dot=lambda a,b:(a*b).sum(1)
    changes=0
    for step in range(80):
        # Each shared edge bc has opposite vertices a and d.
        flat=triangles.reshape(-1)
        sides=np.stack([np.roll(triangles,-1,axis=1),np.roll(triangles,1,axis=1)],axis=2).reshape(-1,2)
        order=np.lexsort(np.sort(sides,axis=1).T[::-1]).reshape(-1,2)
        left,right=order.T
        assert np.array_equal(sides[left],sides[right,::-1])
        a,d=flat[left],flat[right]
        b,c=sides[left].T
        A,B,C,D=pts[a],pts[b],pts[c],pts[d]
        n=np.cross(B-A,C-A)
        m=np.cross(C-D,B-D)
        area=norm(n)
        tol=1e-13*extent
        valid=(abs(dot(n,D-A))<=area*tol)&(abs(dot(m,A-D))<=norm(m)*tol)
        valid&=dot(np.cross(B-A,D-A),n)>extent**2*1.e-9*area
        valid&=dot(np.cross(D-A,C-A),n)>extent**2*1.e-9*area
        cot=dot(B-A,C-A)/area + dot(B-D,C-D)/norm(m)
        prefer=np.minimum(a,d)<np.minimum(b,c)
        chosen=np.flatnonzero(valid&((cot < -1.e-9)|((abs(cot)<=1.e-9)&prefer)))
        if not len(chosen):break
        used=np.zeros(len(triangles),bool)
        for j in chosen:
            l,r=left[j]//3,right[j]//3
            if used[l] or used[r]:continue
            used[l]=used[r]=True
            triangles[l]=a[j],b[j],d[j]
            triangles[r]=a[j],d[j],c[j]
            changes+=1
        triangles=canonical(triangles)
    else:raise ArithmeticError('Unsettled flip queue')
    out=pts[triangles]
    np.testing.assert_allclose(invariants(t),invariants(out),atol=0,rtol=2.e-11)
    if stats is not None:stats.extend([step,changes])
    return out

def protect():
    """Keep an isolated sliver whose other two sides both lead to broad coplanar faces."""
    old=m.MeshShape._straighten
    code=textwrap.dedent(inspect.getsource(old))
    marker='length = np.tile(length, 2)'
    assert code.count(marker)==1
    code=code.replace(marker,'''parallel = np.einsum("ij,ij->i", self.plane_normals[mine], self.plane_normals[theirs]) > 1.-1.e-7
    stays = parallel & ~open_[theirs]
    count = np.bincount(mine[stays], minlength=len(height))
    open_ &= count < 2
    length = np.tile(length, 2)''')
    env=dict(vars(m))
    exec(compile(code,'<external tip trial>','exec'),env)
    return patch.object(m.MeshShape,'_straighten',env['_straighten'])

def partition():
    """Reuse the Round 7 table partition, without touching its prior archives."""
    sys.path.insert(0,str(REPO/'PO_REVIEW_7/R1'))
    from mixed import by_metal
    return patch.object(m.coated_skin.CoatedEdges,'__init__',by_metal)
