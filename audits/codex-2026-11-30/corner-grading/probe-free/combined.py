"""Indirect combined-layer collocation on closed straight-sided dielectric and PEC loops.

Continuous quadratic source densities have two degrees of freedom per panel.
The target field and its normal derivative are collocated inside each panel.
Normals of both supplied CCW curves point out of the enclosed area.
"""
import numpy as np
from numpy.polynomial.legendre import leggauss
from scipy.linalg import lu_factor,lu_solve
from scipy.linalg.lapack import zgecon
from scipy.special import hankel2

C=299792458.

def basis(t):
    return np.stack(((1-t)*(1-2*t),4*t*(1-t),t*(2*t-1)),axis=-1)

def derivative(t):
    return np.stack((4*t-3,4-8*t,4*t-1),axis=-1)

def mesh(vertices,pieces,tau):
    starts=np.vstack([a+(b-a)*t for a,b in zip(vertices,np.roll(vertices,-1,axis=0)) for t in np.asarray(pieces)[:-1]])
    delta=np.roll(starts,-1,axis=0)-starts
    length=np.linalg.norm(delta,axis=1)
    tang=delta/length[:,None]
    normals=np.column_stack((tang[:,1],-tang[:,0]))
    z=(starts[:,None,:]+np.array(tau)[None,:,None]*delta[:,None,:]).reshape(-1,2)
    cols=np.mod(np.arange(0,2*len(starts),2)[:,None]+np.arange(3),2*len(starts))
    interp=np.zeros((len(z),len(z)))
    for j,cc in enumerate(cols):
        interp[np.ix_([2*j,2*j+1],cc)]=basis(np.array(tau))
    return dict(a=starts,d=delta,L=length,tan=tang,nor=normals,z=z,nt=np.repeat(normals,2,axis=0),
                tt=np.repeat(tang,2,axis=0),cols=cols,tau=tau,interp=interp)

def operators(src,dst,k,rule,weak_order=0):
    """Return S, D, K', and the physical normal derivative of D (Maue)."""
    own=src is dst
    if weak_order:
        xobs,wobs=leggauss(weak_order)
        obs=(xobs+1)/2
        z=(dst['a'][:,None,:]+obs[None,:,None]*dst['d'][:,None,:]).reshape(-1,2)
        tn=np.repeat(dst['nor'],weak_order,axis=0)
        tt=np.repeat(dst['tan'],weak_order,axis=0)
        weighted=(dst['L'][:,None]*wobs[None,:]/2).ravel()
    else:
        z,tn,tt=dst['z'],dst['nt'],dst['tt']
        obs=dst['tau']
    n=len(z);m=len(src['z'])
    S,D,Kp,H=(np.zeros((n,m),complex) for _ in range(4))
    if weak_order: Hnormal=np.zeros_like(S)
    x,w=leggauss(rule);g=(x+1)/2;w=w/2
    for i,(a,v,L,sy,cc) in enumerate(zip(src['a'],src['d'],src['L'],src['nor'],src['cols'])):
        along=((z-a)@v)/(L*L)
        signed=(z-a)@sy
        if own:
            self_rows=np.arange(len(obs))*1+i*len(obs)
            along[self_rows]=obs;signed[self_rows]=0.
        t0=np.clip(along,0,1)[:,None]
        near=np.hypot((along-t0[:,0])*L,signed)<1.2*L
        for rows,isnear in [(np.flatnonzero(near),True),(np.flatnonzero(~near),False)]:
            if len(rows)==0:continue
            if isnear:
                z0=t0[rows]
                off=np.concatenate((-z0*g**4,(1-z0)*g**4),axis=1)
                s=z0+off
                wx=L*np.concatenate((z0*4*g**3*w,(1-z0)*4*g**3*w),axis=1)
                proj=(along[rows,None]-z0-off)*L
            else:
                s=np.broadcast_to(g,(len(rows),len(g)))
                wx=np.broadcast_to(L*w,s.shape)
                proj=(along[rows,None]-s)*L
            sig=signed[rows,None]
            rr=np.hypot(proj,sig)
            rr[wx==0]=1
            G=-.25j*hankel2(0,k*rr); T=.25j*k*hankel2(1,k*rr)/rr
            B=basis(s);dB=derivative(s)/L
            def acc(mult,weights=B):
                return np.einsum('pn,pnm->pm',wx*mult,weights,optimize=False)
            sl=acc(G); dl=acc(-T*sig)
            nd=proj*(tn[rows]@src['tan'][i])[:,None]+sig*(tn[rows]@sy)[:,None]
            tg=proj*(tt[rows]@src['tan'][i])[:,None]+sig*(tt[rows]@sy)[:,None]
            ke=acc(T*nd);maue=acc(T*tg,dB)
            if own and isnear and not weak_order:
                select=np.flatnonzero((rows==2*i)|(rows==2*i+1))
                left=along[rows[select]]*L
                gl=-.25j*hankel2(0,k*left)
                gr=-.25j*hankel2(0,k*(L-left))
                maue[select]=((gl[:,None]*derivative(np.array(0.))-gr[:,None]*derivative(np.array(1.)))/L
                              +(wx[select]*G[select]).sum(axis=1)[:,None]*np.array([4.,-8.,4.])/L**2)
            hs=maue + (k*k*(tn[rows]@sy))[:,None]*sl
            ix=np.ix_(rows,cc)
            S[ix]+=sl;D[ix]+=dl;Kp[ix]+=ke
            if weak_order:
                H[ix]+=acc(G,dB)
                Hnormal[ix]+=(tn[rows]@sy)[:,None]*sl
            else:
                H[ix]+=hs
    if weak_order:
        rows=np.arange(len(z)).reshape(-1,weak_order)
        def test(values, differ=False):
            out=np.zeros((len(dst['z']),m),complex)
            for j, indices in enumerate(rows):
                op=(derivative(obs)/dst['L'][j]) if differ else basis(obs)
                out[dst['cols'][j]]+=op.T@(weighted[indices,None]*values[indices])
            return out
        return test(S), test(D), test(Kp), k*k*test(Hnormal)-test(H,True)
    return S,D,Kp,H

def combined(src,dst,k,orientation,eta,side,rule,weak_order=0):
    """D oriented by orientation plus i*eta*k*S. Side is the trace approached."""
    S,D,Kp,H=operators(src,dst,k,rule,weak_order)
    if side:
        if weak_order:
            x,w=leggauss(weak_order); b=basis((x+1)/2); M=np.zeros_like(S)
            elem=b.T@((w/2)[:,None]*b)
            for cc,L in zip(src['cols'],src['L']): M[np.ix_(cc,cc)]+=L*elem
        else:
            M=src['interp']
        D+=.5*side*M
        Kp-=.5*side*M
    return orientation*D+1j*eta*k*S,orientation*H+1j*eta*k*Kp

def far(o,k,density,dirs):
    q,qw=leggauss(12);s=(q+1)/2; qw=qw/2
    ans=np.zeros(dirs.shape[1],complex)
    for a,delta,L,normal,cols in zip(o['a'],o['d'],o['L'],o['nor'],o['cols']):
        points=a+s[:,None]*delta
        phi=basis(s)@density[cols]
        ans+=np.sum((L*qw)[:,None]*np.exp(1j*k*points@dirs)*phi,axis=0)*(-1j*k*(normal@dirs+1))
    return ans

def solve(outer,core,freq,eps,mu,angles,outer_breaks,core_breaks,rule=18,eta=1.,tau=(.21,.73),weak_order=0):
    k=2*np.pi*freq*1e9/C; k1=k*np.sqrt(complex(eps)*mu)
    o=mesh(outer,outer_breaks,tau); c=mesh(core,core_breaks,tau)
    X,Xn=combined(o,o,k,1,1,+1,rule,weak_order)
    Y,Yn=combined(o,o,k1,+1,-eta,-1,rule,weak_order)
    Z,Zn=combined(c,o,k1,-1,-eta,0,rule,weak_order)
    Yo,Yon=combined(o,c,k1,+1,-eta,0,rule,weak_order)
    Zc,Zcn=combined(c,c,k1,-1,-eta,+1,rule,weak_order)
    d=np.array([np.cos(np.deg2rad(angles)),np.sin(np.deg2rad(angles))])
    inc=np.exp(1j*k*o['z']@d); incn=1j*(o['nt']@d)*inc
    if weak_order:
        x,w=leggauss(weak_order); t=(x+1)/2; test=basis(t)
        inc=np.zeros((len(o['z']),len(angles)),complex);incn=np.zeros_like(inc)
        for a,v,L,nor,cc in zip(o['a'],o['d'],o['L'],o['nor'],o['cols']):
            phase=np.exp(1j*k*(a[None,:]+t[:,None]*v)@d)
            val=test.T@((L*w/2)[:,None]*phase)
            inc[cc]+=val
            incn[cc]+=1j*val*(nor@d)
    B=np.vstack([-inc,-incn,np.zeros((len(c['z']),len(angles)),complex)])
    zero=np.zeros((len(c['z']),len(o['z'])))
    fields={};diag={}
    for pol,beta in [('TE',eps),('TM',mu)]:
        inner=(Yon/k,Zcn/k) if pol=='TE' else (Yo,Zc)
        A=np.block([[X,-Y,-Z],[Xn/k,-Yn/(beta*k),-Zn/(beta*k)],[zero,*inner]])
        factors=lu_factor(A)
        sol=lu_solve(factors,B)
        rcond,info=zgecon(factors[0],np.linalg.norm(A,1));assert info==0 and rcond>0.
        fields[pol]=far(o,k,sol[:len(o['z'])],d)
        diag[pol]=dict(n=len(A),condition=float(1/rcond),residual=float(np.max(np.linalg.norm(A@sol-B,axis=0)/np.linalg.norm(B,axis=0))))
    return fields,diag
