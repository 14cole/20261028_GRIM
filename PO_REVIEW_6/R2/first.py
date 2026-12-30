"""External alternatives to Joints._feet in commit 596312f7. Distances in meters."""
from contextlib import contextmanager
from unittest.mock import patch
import numpy as np


def dot(a,b):
    return np.einsum("ij,ij->i",a,b)


def trim(a,b,lo,hi):
    """Intersect [lo,hi] with a + t b >= 0, component by component."""
    at=np.divide(-a,b,out=np.zeros_like(a),where=b!=0)
    np.maximum(lo,at,out=lo,where=b>0)
    np.minimum(hi,at,out=hi,where=b<0)
    hi[(b==0)&(a<0)]=-np.inf


def projected(self,p,d,n,rise,parts,reach,foot,gap):
    """First coverage by an opposing triangle within play, including nonzero gaps.

    At distance t along the face, intersect the local normal line through p+t*d
    with each candidate plane. Distance along this normal and all barycentric
    weights are affine in t. Clip against the allowed separation and triangle.
    """
    shape=self.shape
    end=self.play + rise + shape.sag.max()
    # Ball enclosing the full ribbon. Search a positive length beyond the cutoff
    # to avoid making point contacts at its endpoint depend on the frequency list.
    limit=reach+self.level
    center=p+0.5*limit*d
    radius=0.5*limit*np.linalg.norm(d,axis=1)+end+self.lift
    for ix,face in self.occluder.triangles_near(center,radius,self.cancel_check):
        facing=dot(n[ix],shape.normals[face])
        valid=(parts[ix]!=shape.part[face]) & (facing<=-0.5)
        if not valid.any():
            continue
        i,f=ix[valid],face[valid]
        a,b,c=self.occluder.tris[f].transpose(1,0,2)
        b,c=b-a,c-a
        normal=np.cross(b,c)
        off=p[i]-a
        det=dot(n[i],normal)
        h0=-dot(off,normal)/det
        h1=-dot(d[i],normal)/det
        q0=off+h0[:,None]*n[i]
        q1=d[i]+h1[:,None]*n[i]
        scale=dot(normal,normal)
        u,v=np.cross(c,normal)/scale[:,None],np.cross(normal,b)/scale[:,None]
        u0,v0=dot(q0,u),dot(q0,v)
        u1,v1=dot(q1,u),dot(q1,v)
        lo,hi=np.zeros(len(i)),np.full(len(i),limit)
        trim(u0,u1,lo,hi)
        trim(v0,v1,lo,hi)
        trim(1-u0-v0,-u1-v1,lo,hi)
        sag=rise[i]+shape.sag[f]
        trim(h0+sag+self.lift,h1,lo,hi)
        trim(self.play+sag-h0,-h1,lo,hi)
        # Reject isolated corner grazes. The length test is independent of reach.
        keep=np.flatnonzero((hi-lo>1.e-11*shape.extent)&(lo<=reach)&(lo<foot[i]))
        if not len(keep):
            continue
        at=h0+lo*h1
        order=keep[np.lexsort((abs(at[keep]),lo[keep],i[keep]))]
        take=order[np.diff(i[order],prepend=-1)>0]
        foot[i[take]]=lo[take]
        gap[i[take]]=at[take]


def search(self,points,into,normals,rise,part,farthest,*,ribbon):
    """A ray just outside the face, optionally supplemented by the normal ribbon."""
    many=(*points.shape[:2],2)
    def flat(z):
        return np.broadcast_to(z,(*many,*z.shape[3:])).reshape(-1,*z.shape[3:])
    p,d,n=[flat(z) for z in (points[:,:,None],into[:,None],normals[:,None])]
    r,parts=flat(rise[:,None]),flat(part[:,None,None])
    # Preserve the solver's near-edge test for joints at a corner or in an overlap.
    now,gap=self._covered(p+self.level*d,d,n,r,parts)
    foot=np.where(now,0.0,np.inf)
    left=np.flatnonzero(~now)
    if len(left):
        shape=self.shape
        face,t=self.occluder.nearest(p[left]+self.lift*n[left],d[left],
                                    self.occluder.bias,self.cancel_check)
        got=(face>=0)&(t<=farthest)&shape.closed[face]&(shape.part[face]!=parts[left])
        got&=dot(d[left],shape.normals[face])<0
        foot[left[got]]=t[got]
        if ribbon:
            f,g=foot[left],gap[left]
            projected(self,p[left],d[left],n[left],r[left],parts[left],farthest,f,g)
            foot[left],gap[left]=f,g
    foot[foot<=self.level]=0.
    return foot.reshape(many),gap.reshape(many)


@contextmanager
def trial(mode):
    from GRIM_Backend.po.calculation import joints
    if mode=='base':
        yield
        return
    assert mode in ('ray','ribbon')
    def candidate(self,*args,**kwargs):
        return search(self,*args,**kwargs,ribbon=mode=='ribbon')
    with patch.object(joints.Joints,'_feet',candidate):
        yield
