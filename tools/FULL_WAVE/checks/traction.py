"""Translate the exterior Maxwell stress identity to two independent traces."""
from contextlib import contextmanager
from time import perf_counter
from unittest.mock import patch

import numpy as np

from fullwave import solver
from fullwave.assembly import waves
from fullwave.symmetry import fold_looks
from fullwave.topology import normals,norm


def blocks(t,k,n):
    """Normal and tangential vector moments for unit-flux halves."""
    b = t.mean(1,keepdims=True)-t
    area = .5*norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]))
    var = np.sum(b*b,axis=(1,2))/12.
    den = (4.*np.pi*area)[:,None,None]
    mass = (.25*k*k)*(b@b.swapaxes(1,2)+var[:,None,None])/den
    charge = -1./den
    turn = np.cross(n[:,None],b)/(4.*den)
    return mass,charge,turn


def forms(t,k,n,internal):
    """Include the interior stress only for homogeneous penetrable bodies."""
    mass,charge,turn = blocks(t,k,n)
    outer = mass+charge
    elec,mag,live = outer,-outer,np.ones(len(t))
    if internal is not None:
        active,eps,mu = internal
        e,h = eps[:,None,None],mu[:,None,None]
        elec = outer-(mass*h+charge/e)*active[:,None,None]
        mag = -outer+(mass*e+charge/h)*active[:,None,None]
        live[active] = 0.
    return outer,elec,mag,turn,live


def evaluate(t,k,normal,electric,magnetic,x,internal=None):
    """Return g = delta F / (2 j k) in the folded frame.

    Normal keeps only the normal component of the exterior stress on
    each face. Air adds the tangential component. Jump subtracts the
    interior stress on known transmission boundaries.
    """
    assert x.shape[1]%2==0
    result = {a:np.zeros((3,x.shape[1]//2,2,2),complex) for a in ['normal','air','jump']}
    outer,elec,mag,turn,live = forms(t,k,normal,internal)
    n = len(t)
    step = max(1,min(24,150000//n))
    for pos in range(0,x.shape[1]//2,step):
        s = x[:,2*pos:2*(pos+step)]
        j = (electric@s).reshape(n,3,-1,2)
        def bilinear(a,coeff):
            w = (coeff@a.reshape(n,3,-1)).reshape(a.shape)
            return np.einsum('tina,tinb->tnab',a,w)
        def integrate(a):
            return (normal.T@a.reshape(n,-1)).reshape(3,-1,2,2)/(2j*k)
        radial = bilinear(j,outer)
        if magnetic is None:
            air = jump = part = integrate(radial)
        else:
            m = (magnetic@s).reshape(j.shape)
            part = integrate(radial-bilinear(m,outer))
            # Turn is n cross the mean half-velocity, scaled by 1/(8 pi).
            # The corresponding integrated divergence is the half flux.
            def tangent(a,b,mask):
                u = np.einsum('tina,tnb->tinab',a,b.sum(axis=1))
                return ((turn.reshape(3*n,3).T*mask)@u.reshape(3*n,-1)).reshape(3,-1,2,2)
            def both(mask):
                v = tangent(j,m,mask)+tangent(m,j,mask)
                return v+v.swapaxes(-1,-2)
            air = part+both(1.)
            jump = (air if internal is None else
                    integrate(bilinear(j,elec)+bilinear(m,mag))+both(np.repeat(live,3)))
        for label,y in zip(result,[part,air,jump]):
            result[label][:,pos:pos+step] = y
    return result


def xyz(p,r,pol,x,field,internal,threads):
    v,q,unfold = fold_looks(p.symmetry,p.k,r,pol)
    assert x.shape==(p.operator.size,2*len(v))
    def channels(a):
        return unfold(a)[:,[0,1,0,1],[0,1,1,0]]
    # Verify the full currents assembled by sector callbacks independently.
    z = np.empty((len(v),2,2),complex)
    for i in range(0,len(v),12):
        _,w = waves(p.mesh,p.electric,p.k,v[i:i+12],q[i:i+12],
                    magnetic=p.magnetic,threads=threads)
        u = x[:,2*i:2*(i+12)]
        z[i:i+12] = (-1j*p.k/(4.*np.pi))*np.einsum(
            'uia,uib->iab',w.reshape(len(w),-1,2),u.reshape(len(u),-1,2))
    err = float(abs(channels(z)-field).max()/abs(field).max())
    assert err<=1.e-8,err
    t = p.mesh.triangles
    sign = p.probe_sign
    assert np.all(abs(sign)==1)
    tic = perf_counter()
    vec = evaluate(t,p.k,normals(t)*sign[:,None],p.electric,p.magnetic,x,internal)
    values = dict(field=field.copy())
    for label,g in vec.items():
        a = np.einsum('id,diab->iab',v,g)
        b = g-v.T[:,:,None,None]*z[None]
        values[label] = channels(a)
        values[label+'_length'] = np.linalg.norm(np.stack([channels(c) for c in b]),axis=0)
    return values,dict(derivative_s=perf_counter()-tic,reprojection=err,
                       directions=len(v),storage=x.nbytes)


def restore(values,az,el,ghz,detail):
    """Move all complex reactions from the solver frame to the input origin."""
    if 'working_origin_m' not in detail:
        return
    r = solver.frame(az,el)[0]
    k = 2.*np.pi*1.e9*ghz/solver.C0
    phase = np.exp(1j*k*((r+r)@detail['working_origin_m']))[:,None]
    for v in values.values():
        if np.iscomplexobj(v):
            v *= phase


@contextmanager
def collect(media,values,stats,*,observer=xyz):
    """Keep the exact current columns produced by the public driver."""
    current,blocks = solver._current,solver.solve_blocks
    def trial(p,r,pol,tx,opts,cancel,progress,**kw):
        assert tx is None and not opts.chief_points and not p.modes
        assert not {'air_reference','loop_tree'}&p.diagnostics.keys()
        folded = fold_looks(p.symmetry,p.k,r,pol)[0]
        x = np.zeros((p.operator.size,2*len(folded)),complex)
        def receive(*args,observe=None,**opts):
            def callbacks(sl):
                previous = observe(sl) if observe is not None else None
                def add(lift,u):
                    if previous is not None:
                        previous(lift,u)
                    x[:,2*sl.start:2*sl.stop] += lift@u
                return add
            return blocks(*args,observe=callbacks,**opts)
        with patch.object(solver,'solve_blocks',receive):
            f = current(p,r,pol,tx,opts,cancel,progress,**kw)
        if media:
            b = p.mesh.block
            yes = np.array([m is not None for m in media])[b]
            filled = np.asarray([m or (1.,1.) for m in media])
            inner = yes,filled[b,0],filled[b,1]
        else:
            inner = None
        data,meta = observer(p,r,pol,x,f,inner,opts.threads)
        values.append(data)
        stats.append(meta)
        return f
    with patch.object(solver,'_current',trial):
        yield
