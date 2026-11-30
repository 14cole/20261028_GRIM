"""Scalar multiple scattering by separate PEC and homogeneous or PEC-backed circular cylinders."""
from dataclasses import dataclass
import numpy as np
from scipy import linalg, special as sp

C0=299792458.
@dataclass
class Cylinder:
    center: np.ndarray
    radius: float
    kind: int
    mat: int
    eps: complex
    mu: complex
    sag: float
    core: float = 0.

def recognize(snapshot):
    # Restrictive research recognizer. Segment grouping and literal arcs require
    # explicit geometry semantics before this could be used in an application.
    media={int(r[0]):(complex(float(r[1]),float(r[2])),complex(float(r[3]),float(r[4]))) for r in snapshot['dielectrics']}
    outer=[]; cores=[]
    for seg in snapshot['segments']:
        typ,_,ibc,mat,back=map(int,seg['properties'])
        if typ not in (2,3,4) or ibc or back: raise ValueError('unsupported boundary condition')
        pairs=seg['point_pairs']
        p=np.array([[e['x1'],e['y1']] for e in pairs])
        q=np.array([[e['x2'],e['y2']] for e in pairs])
        if len(p)<8 or not np.array_equal(q,np.roll(p,-1,axis=0)): raise ValueError('expected a closed loop')
        shift=p.mean(axis=0); points=p-shift
        v=np.linalg.lstsq(np.column_stack([2*points,np.ones(len(p))]),(points**2).sum(axis=1),rcond=None)[0]
        center=shift+v[:2]; radii=np.linalg.norm(p-center,axis=1); radius=radii.mean()
        if radius <= 0 or np.ptp(radii)>1e-9*radius: raise ValueError('noncircular vertices')
        theta=np.arctan2((p-center)[:,1],(p-center)[:,0])
        steps=np.remainder(theta-np.roll(theta,-1),2*np.pi)
        if np.any(steps<=0) or steps.max()>=np.pi or abs(steps.sum()-2*np.pi)>1e-10:
            raise ValueError('expected one clockwise traversal')
        sag=radius*(1-np.cos(steps.max()/2))
        if typ!=2 and mat not in media: raise ValueError('missing medium')
        eps,mu=media.get(mat,(1.,1.))
        cyl=Cylinder(center,radius,typ,mat,eps,mu,sag)
        (cores if typ==4 else outer).append(cyl)
    for c in cores:
        parents=[b for b in outer if b.kind==3 and b.mat==c.mat and np.linalg.norm(c.center-b.center)<1e-9*b.radius and c.radius<b.radius]
        if len(parents)!=1 or parents[0].core: raise ValueError('unsupported coating')
        parents[0].core=c.radius
    for i,a in enumerate(outer):
        for b in outer[:i]:
            if np.linalg.norm(a.center-b.center)<=a.radius+b.radius: raise ValueError('intersecting fitted circles')
    return outer

def t_coeff(n,body,k,pol):
    x=body.radius*k
    j,jp,h,hp=sp.jv(n,x),sp.jvp(n,x),sp.hankel2(n,x),sp.h2vp(n,x)
    if body.kind==2:
        return -jp/hp if pol=='TE' else -j/h
    index=np.sqrt(body.eps*body.mu)
    inner=index*x
    f,fp=sp.jv(n,inner),sp.jvp(n,inner)
    if body.core:
        z=k*body.core*index
        # Choose the shell solution that satisfies the PEC condition at its core.
        ratio=-sp.jvp(n,z)/sp.yvp(n,z) if pol=='TE' else -sp.jv(n,z)/sp.yv(n,z)
        f=f+ratio*sp.yv(n,inner)
        fp=fp+ratio*sp.yvp(n,inner)
    adm=index/(body.eps if pol=='TE' else body.mu)
    # Divide out a common scale before multiplying the cylindrical functions.
    scale=np.maximum(np.abs(f),np.abs(fp))
    f=f/scale; fp=fp/scale
    return (adm*fp*j-f*jp)/(f*hp-adm*fp*h)

def solve(bodies,freq,angles,L):
    """Return GHOST's bare amplitude B (exp(+i wt), -4i times series amplitude).
    Unknowns are scaled by exterior Hankel magnitude at each body's radius."""
    k=2*np.pi*freq*1e9/C0; n=np.arange(-L,L+1); width=len(n); count=len(bodies)
    d=np.column_stack([np.cos(np.deg2rad(angles)),np.sin(np.deg2rad(angles))])
    incident=(1j)**n[:,None]*np.exp(-1j*n[:,None]*np.deg2rad(angles))
    far_wave=incident.conj()*((-1.)**n[:,None])
    hsc=[abs(sp.hankel2(n,k*b.radius)) for b in bodies]
    origin=[np.exp(1j*k*(b.center@d.T)) for b in bodies]
    incident_wave=np.vstack([phase*incident for phase in origin])
    delta=n[None,:]-n[:,None]
    interaction=np.zeros((count*width,count*width),complex)
    for i,bi in enumerate(bodies):
        for j,bj in enumerate(bodies):
            if i==j: continue
            dx,dy=bi.center-bj.center
            r=k*np.hypot(dx,dy); angle=np.arctan2(dy,dx)
            # Graf translation from outgoing coefficients at j to regular ones at i
            orders=np.arange(-2*L,2*L+1)
            shifts=sp.hankel2(orders,r)*np.exp(1j*orders*angle)
            block=shifts[delta+2*L]/hsc[j][None,:]
            interaction[i*width:(i+1)*width,j*width:(j+1)*width]=block
    out={}; metrics={}
    for pol in ('TE','TM'):
        scaled=np.concatenate([hscale*t_coeff(n,b,k,pol) for b,hscale in zip(bodies,hsc)])
        a=np.eye(len(scaled),dtype=complex)-scaled[:,None]*interaction
        rhs=scaled[:,None]*incident_wave
        coeff=linalg.solve(a,rhs)
        resid=np.max(abs(a@coeff-rhs))/np.max(abs(rhs))
        amplitudes=np.zeros(len(angles),complex)
        for i in range(count):
            field=coeff[i*width:(i+1)*width]/hsc[i][:,None]
            amplitudes+=origin[i]*(field*far_wave).sum(axis=0)
        out[pol]=-4j*amplitudes
        metrics[pol]={'scaled_matrix_cond2':float(np.linalg.cond(a)),'relative_matrix_residual':float(resid)}
    return out,metrics
