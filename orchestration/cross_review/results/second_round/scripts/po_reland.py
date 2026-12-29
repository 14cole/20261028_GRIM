"""A trial outside GRIM: the four parts of a split ray tube are put back on the skin before they go on.

GRIM leaves them in the plane of the triangle on which the middle of the tube landed. On a hollow curved wall that plane
lies behind the neighboring triangles, so their rays meet the wall from behind and are dropped.
"""
import numpy as np
from GRIM_Backend.po.calculation import mesh_estimate as me

def reland(self, tubes, cancel_check=None):
    dot=lambda a,b: np.einsum("ij,ij->i",a,b)
    n=self.shape.normals; ray=tubes.ray
    reach=2.0*np.linalg.norm(tubes.steps,axis=2).max(1)
    eps=self.lift
    face,point,path=tubes.face.copy(),tubes.point.copy(),tubes.path.copy()
    b,tb=self.occluder.nearest(point+eps*ray,-ray,0.0,cancel_check)
    ok=(b>=0)&(tb<reach); ok[ok]=dot(ray[ok],n[b[ok]])<-1e-6
    face[ok]=b[ok]; move=tb[ok]-eps; point[ok]-=move[:,None]*ray[ok]; path[ok]-=move
    rest=np.flatnonzero(~ok)
    f,tf=self.occluder.nearest(point[rest]-eps*ray[rest],ray[rest],0.0,cancel_check)
    ok=(f>=0)&(tf<reach[rest]); ok[ok]=dot(ray[rest][ok],n[f[ok]])<-1e-6
    r=rest[ok]; face[r]=f[ok]; move=tf[ok]-eps; point[r]+=move[:,None]*ray[r]; path[r]+=move
    plane=n[face]; facing=dot(ray,plane); good=facing<-1e-6
    steps=tubes.steps-(np.einsum("nsj,nj->ns",tubes.steps,plane)/np.where(good,facing,-1.0)[:,None])[:,:,None]*ray[:,None]
    return tubes._replace(face=face,point=point,path=path,steps=np.where(good[:,None,None],steps,tubes.steps))

def _follow(self, field, pieces, look, k, vertical, horizontal, cancel_check, impedance):
    # GRIM's own function, with one line added (marked)
    corners, point, count = self.corners[pieces], self.middle[pieces], len(pieces)
    steps = corners[:, 1:] - corners[:, :1]
    sent = np.stack([vertical, horizontal])
    tubes = me._Tubes(self.owner[pieces], point, steps, np.broadcast_to(-look, point.shape), np.zeros_like(steps),
        np.broadcast_to(sent, (count, 2, 3) if impedance is None else (count, len(k), 2, 3)),
        -(point @ look), np.abs(self.spread[pieces] @ look), np.zeros(count), np.full(count, me._HALVINGS))
    for bounce in range(self.limit):
        landed, waiting = [], tubes
        while len(waiting.face):
            source, tubes, size, bend, fan = self._next(waiting, look, impedance, cancel_check)
            if bounce == 0 and not landed:
                lit = self._clear(waiting.point[source], waiting.face[source], look, cancel_check)
                source, tubes, size, bend, fan = (source[lit], tubes.take(lit), size[lit], bend[lit], fan[lit])
            split = ((bend * k.max() > me._MAX_BEND) | (fan > me._MAX_FAN)) & (tubes.halvings > 0)
            seen = np.flatnonzero(~split & (self.shape.normals[tubes.face] @ look > 1e-6))
            seen = seen[self._clear(tubes.point[seen], tubes.face[seen], look, cancel_check)]
            if len(seen):
                self._radiate(field, look, k, sent, impedance, tubes.take(seen), size[seen], cancel_check)
            landed.append(tubes.take(~split))
            waiting = waiting.take(source[split]).split()
            if bounce > 0 and len(waiting.face): waiting = reland(self, waiting, cancel_check)          # <- added
        tubes = me._joined(landed) if landed else tubes
        if not len(tubes.face):
            return bounce + 1, 0.0
    source = self._next(tubes, look, impedance, cancel_check)[0]
    return self.limit + 1, float(tubes.start[source].sum())

ORIGINAL = me._Bounces._follow
def on(): me._Bounces._follow = _follow
def off(): me._Bounces._follow = ORIGINAL
