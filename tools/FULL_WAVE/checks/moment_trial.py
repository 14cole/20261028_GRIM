"""Small direction matrices for Cartesian Taylor coefficients of an incident wave."""
import math
from unittest.mock import patch

import numpy as np
from scipy.linalg import qr,solve_triangular

from fullwave import volume


def degree(radius,tol):
    tail = 1.
    for p in range(10):
        tail *= radius/(p+1.)
        if tail<tol*.005:
            return p


def model(direction,polarization,magnetic,p):
    # Remove i^order and common powers of wave number. Balance the
    # symmetric tensor power of a unit direction to have unit norm.
    q = polarization
    if magnetic:
        q = np.concatenate((q,np.cross(q,direction[:,None])),axis=2)
    q = q.reshape(len(direction),-1)
    powers = direction[:,None,:]**np.arange(p+1)[None,:,None]
    basis = []
    for n in range(p+1):
        for i in range(n+1):
            for j in range(n-i+1):
                k = n-i-j
                factor = math.sqrt(math.comb(n,i)*math.comb(n-i,j))
                basis.append(factor*powers[:,i,0]*powers[:,j,1]*powers[:,k,2])
    columns = q[:,:,None]*np.stack(basis,axis=1)[:,None,:]
    return columns.reshape(len(q),-1).T


def rule(points,magnetic,k,d,directions,pol,tol):
    if len(directions)<8:
        return
    # Center on the active cells. The incident phase of this point and
    # the exact cell-average sinc factor are put back per column.
    lo,hi = points.min(axis=0),points.max(axis=0)
    p = degree(.5*k*np.linalg.norm(hi-lo),tol)
    if p is None:
        return
    design = model(directions,pol,magnetic,p)
    r,indices = qr(design,pivoting=True,mode='r',check_finite=False,overwrite_a=True)
    diag = abs(np.diag(r))
    rank = int(np.count_nonzero(diag>diag[0]*1.e-12))
    if rank==0 or 4*rank>3*len(directions):
        return
    mix = solve_triangular(r[:rank,:rank],r[:rank,rank:],check_finite=False)
    s = directions[indices]
    a = np.exp(1j*k*(s@((lo+hi)*.5)))*np.prod(np.sinc(k*d*s/(2*np.pi)),axis=1)
    if np.min(abs(a))<.1:
        return
    mix = mix*(a[None,rank:]/a[:rank,None])
    gain = float(np.sum(abs(mix),axis=0).max())
    if not gain<=16.:
        return
    return indices,np.asfortranarray(mix),dict(degree=p,looks=len(s),rank=rank,gain=gain)


def attempt(mode,original,history):
    def run(points,chi,kd,d,conv,r,pol,tx,tol,cancel,progress,conductor,info,**kwargs):
        assert tx is None and conductor is None and not info.get('power_plan')
        s = rule(points,chi.shape[1]==2,kd/d,d,r,pol,tol)
        if s is None:
            return original(points,chi,kd,d,conv,r,pol,tx,tol,cancel,progress,conductor,info,**kwargs)
        index,mix,stats = s
        history.setdefault('batches',[]).append(stats)
        rank = stats['rank']
        gmres = volume.gmres
        count = 0
        saved = []
        stats.update(installed=0,solves=0)
        def apply(a,b,**kw):
            nonlocal count
            i,j = divmod(count,2)
            count += 1
            if i<rank:
                if mode=='basis':
                    kw[volume._GMRES_RELATIVE] /= max(2.,2.*stats['gain'])
                u,code = gmres(a,b,**kw)
                assert code==0
                saved.append(u)
                return u,code
            x = sum(w*v for w,v in zip(mix[:,i-rank],saved[j::2],strict=True))
            kw['x0'] = x
            callback = kw['callback']
            first = True
            def detect(value):
                nonlocal first
                if first:
                    stats['solves'] += 1
                    first = False
                callback(value)
            kw['callback'] = detect
            stats['installed'] += 1
            return gmres(a,b,**kw)
        with patch.object(volume,'gmres',apply):
            f,n,res = original(points,chi,kd,d,conv,r[index],pol[index],tx,tol,cancel,
                               progress,conductor,info,**kwargs)
        assert count==2*len(r)
        return f[np.argsort(index)],n,res
    return run


def one_image(original,history):
    """Pilot for checking a guessed current before entering the iteration.

    Retain just the image of an unmodified starting vector for the
    independent residual. Invalidate on any further matvec or on a
    changed vector. No reuse between incident columns or frequencies.
    """
    def run(points,chi,kd,d,conv,r,pol,tx,tol,cancel,progress,conductor,info,**kwargs):
        gmres = volume.gmres
        apply = conv.apply
        match = None
        def consume(x):
            nonlocal match
            if match is not None:
                previous,y = match
                match = None
                if np.array_equal(previous,x):
                    history['no_step'] = history.get('no_step',0)+1
                    return y
            return apply(x)
        def checked(a,b,**kw):
            nonlocal match
            match = None
            if kw.get('x0') is None:
                return gmres(a,b,**kw)
            products = 0
            def remember(x):
                nonlocal match,products
                y = apply(x)
                products += 1
                if products==1:
                    match = x.copy(),y
                else:
                    match = None
                return y
            with patch.object(conv,'apply',remember):
                value,status = gmres(a,b,**kw)
            if status or match is None or not np.array_equal(value,match[0].ravel()):
                match = None
            return value,status
        with patch.object(conv,'apply',consume),patch.object(volume,'gmres',checked):
            return original(points,chi,kd,d,conv,r,pol,tx,tol,cancel,progress,
                            conductor,info,**kwargs)
    return run
