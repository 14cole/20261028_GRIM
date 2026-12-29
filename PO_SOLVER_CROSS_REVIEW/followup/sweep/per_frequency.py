"""Standalone prototype for GRIM 91c53fe8c1774ec8b623cfed70f16566618f332d.
One worker only. Everything except the per-frequency state follows the pinned
implementation's geometric and reflection decisions. Set tiles <=16 columns.
"""
import numpy as np
import ctypes as ct
from pathlib import Path
from types import FunctionType, MethodType
from collections import namedtuple
from GRIM_Backend.po.calculation import mesh_estimate as m

class Tubes(namedtuple("Tubes",m._Tubes._fields+("active",))):
    __slots__=()
    def take(self,i):
        return Tubes(*(x[i] for x in self))
    def split(self):
        child=m._Tubes(*self[:-1]).split()
        return Tubes(*child,np.tile(self.active,(4,1)))

def join(parts):
    return Tubes(*(np.concatenate(x) for x in zip(*parts)))

def trace(self, field, pieces, look, k, v, h, cancel, z):
    n=len(pieces);nf=len(k)
    corner=self.corners[pieces];p=self.middle[pieces]
    sides=corner[:,1:]-corner[:,:1]
    send=np.stack([v,h])
    prop=(n,2,3) if z is None else (n,nf,2,3)
    passing=Tubes(self.owner[pieces],p,sides,np.broadcast_to(-look,p.shape),
          np.zeros_like(sides),np.broadcast_to(send,prop),-(p@look),
          np.zeros(n),abs(self.spread[pieces]@look),np.zeros(n),
          np.full(n,m._HALVINGS),np.ones((n,nf),bool))
    count=np.ones(nf,int)
    for b in range(self.limit):
        accepted=[]
        while len(passing.face):
            source,land,size,bend,fan=self._next(passing,look,z,cancel)
            if b==0 and not accepted:
                lit=self._clear(passing.point[source],passing.face[source],look,cancel)
                source,land,size,bend,fan=source[lit],land.take(lit),size[lit],bend[lit],fan[lit]
            divide=(land.halvings[:,None]>0)&((bend[:,None]*k>m._MAX_BEND)|(fan[:,None]>m._MAX_FAN))
            stay=land.active & ~divide
            again=land.active & divide
            kept=stay.any(axis=1)
            split=again.any(axis=1)
            self.forks+=np.count_nonzero(kept&split)
            land=land._replace(active=stay)
            seen=np.flatnonzero(kept & (self.shape.normals[land.face]@look>1e-6))
            seen=seen[self._clear(land.point[seen],land.face[seen],look,cancel)]
            if len(seen):
                targets=land.take(seen)
                if targets.active.all():
                    self._radiate(field,look,k,send,z,targets,size[seen],cancel)
                else:
                    for j in range(nf):
                        indices=np.flatnonzero(targets.active[:,j])
                        if not len(indices):continue
                        take=targets.take(indices)
                        if z is not None:
                            take=take._replace(carried=take.carried[:,j:j+1])
                        self._radiate(field[j:j+1],look,k[j:j+1],send,
                              None if z is None else z[:,j:j+1],take,size[seen[indices]],cancel)
            accepted.append(land.take(kept))
            if not split.any(): break
            passing=passing.take(source[split])._replace(active=again[split]).split()
            if b and len(passing.face):passing=self._put_back(passing,cancel)
        passing=join(accepted)
        if not len(passing.face):
            return count,np.zeros(nf)
        count[passing.active.any(axis=0)]=b+2
    source=self._next(passing,look,z,cancel)[0]
    return count,np.array([passing.start[source[passing.active[source,j]]].sum() for j in range(nf)])

def field(self,look,k,vertical,horizontal,cancel_check,impedance=None):
    if len(k)>16:raise ValueError("use frequency tiles of width <= 16")
    result=np.zeros((len(k),2,2),complex)
    most=np.ones(len(k),int);left=np.zeros(len(k))
    pieces=np.flatnonzero(self.shape.normals[self.owner]@look>1e-6)
    take=max(1,len(pieces)) if impedance is None else m._MAX_CARRIED//len(k)
    for i in range(0,len(pieces),take):
        count,rest=trace(self,result,pieces[i:i+take],look,k,vertical,horizontal,cancel_check,impedance)
        most=np.maximum(most,count)
        left+=rest
    self.detail.append((most,left))
    return result,most.max(),left.max()

def install(obj):
    b=obj._bounces
    b.field=MethodType(field,b)
    b.forks=0;b.detail=[]

def fuse(obj):
    fn=ct.CDLL(str(Path(__file__).with_name("phase.so").resolve())).phase
    fn.argtypes=[ct.c_long]+4*[ct.c_void_p]
    fn.restype=None
    def phase(*args):
        p=[np.ascontiguousarray(x,dtype=float) for x in args]
        assert len(p)==3 and all(x.shape==p[0].shape for x in p)
        r=np.empty_like(p[0],dtype=complex)
        fn(r.size,*[x.ctypes.data for x in p+[r]])
        return r
    def bind(o,original):
        q=FunctionType(original.__code__,dict(original.__globals__,_phase_integral=phase),
                       original.__name__,original.__defaults__,original.__closure__)
        q.__kwdefaults__=original.__kwdefaults__
        setattr(o,q.__name__,MethodType(q,o))
    bind(obj,m.MeshBody._some)
    bind(obj._bounces,m._Bounces._radiate)
