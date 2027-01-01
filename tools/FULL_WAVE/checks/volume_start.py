"""Frequency starts in direct polarization solves. All linear solves still run."""
from argparse import ArgumentParser
from collections import deque
from unittest.mock import patch

import numpy as np

from fullwave import volume
from fullwave.files import frame
from .volume_series import CASES,run


STARTS = dict(carry=(1,False),quadratic=(3,False),rotate=(3,True),quartic=(5,True))


def weights(frequencies,k):
    # Use actual spacings. Bound amplification of old solution errors.
    for j in range(len(frequencies)):
        x = np.array(frequencies[j:])
        a = x[:,None]-x[None,:]
        diagonal = np.arange(len(x))
        a[diagonal,diagonal] = 1.
        w = (k-x[None,:])/a
        w[diagonal,diagonal] = 1.
        w = np.prod(w,axis=1)
        if np.isfinite(w).all() and abs(w).sum()<=32.0001:
            return w
    return np.empty(0)


def pilot(cold,history,order,rotate,points,chi,kd,d,conv,r,pol,transmitter,tolerance,
          cancel,progress=None,conductor=None,info=None):
    starts = info.setdefault('starting_values',[])
    gmres = volume.gmres
    k = kd/d
    send,basis = (r,pol) if transmitter is None else frame(*transmitter)
    records = iter([(u,e) for u,b in zip(send,basis) for e in b])

    def modify(a,rhs,**kw):
        direction,e = next(records)
        key = (d,len(points),len(rhs),*direction,*e)
        store = history.setdefault(key,deque(maxlen=order))
        phase = np.exp(1j*k*(points@direction))[:,None] if rotate else None
        norm = np.linalg.norm(rhs)
        w = weights([v[0] for v in store],k)
        if len(w):
            p = sum(c*y for c,(_,y) in zip(w,list(store)[-len(w):]))
            if rotate:
                p *= phase
            kw['x0'] = p.ravel()
        steps = []
        original = kw['callback']
        def observe(r):
            steps.append(float(r))
            original(r)
        kw['callback'] = observe
        u,status = gmres(a,rhs,**kw)
        assert not status
        active = u.reshape(len(points),-1)
        store.append((k,active/phase if rotate else active))
        starts.append(dict(used=len(w),factor=float(abs(w).sum()),steps=len(steps),norm=float(norm),
                           retained=sum(y.nbytes for h in history.values() for _,y in h)))
        return u,status

    with patch.object(volume,'gmres',modify):
        return cold(points,chi,kd,d,conv,r,pol,transmitter,tolerance,cancel,progress,conductor,info)


def trial(name,label):
    old = volume._fields
    history = {}
    def modified(*args,**kw):
        return pilot(old,history,*STARTS[label],*args,**kw)
    with patch.object(volume,'_fields',modified):
        run(name,label)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=CASES)
    p.add_argument('label',choices=STARTS)
    trial(**vars(p.parse_args()))
