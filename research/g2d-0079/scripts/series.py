"""Exact monostatic fields of any arrangement of circular cylinders, derived for G2D-0079 without GHOST or FMM code.

exp(+jwt). The wave comes from direction phi: u = exp(+jk d.r), d = (cos phi, sin phi). u is Ez (HH) or Hz (VV).
Across an interface u and (1/beta) du/dn are continuous, beta = mu for Ez and eps for Hz.

A body is a dict: c (centre), a (radius), and either kind='pec', kind='ibc' with zs in ohms, or eps, mu and a list
`inside` of further bodies, whose centres are absolute. Bodies must not touch.

Outside a body with centre p the field is sum_n (e_n J_n + s_n H_n) exp(in theta_p) with H = H^(2) and s = T e.
Graf's theorem, for q -> p with p - q = (R, beta), Z = J or H and rho < R when Z = H:
    Z_n(k|x-q|) exp(in theta_q) = sum_m Z_{n-m}(kR) exp(i(n-m)beta) J_m(k rho_p) exp(im theta_p)
and, for rho > R, H_n(k|x-q|) exp(in theta_q) = sum_m J_{n-m}(kR) exp(i(n-m)beta) H_m(k rho_p) exp(im theta_p).

Unknowns are kept as traces, e_n J_n(ka) and s_n H_n(ka), so every number stays near one for any order.
"""
import numpy as np
from scipy import special as sp
C0=299792458.;ETA=376.730313668
J=lambda n,z:sp.jv(n,z)
H=lambda n,z:sp.hankel2(n,z)
def dJ(n,z):return .5*(J(n-1,z)-J(n+1,z))
def dH(n,z):return .5*(H(n-1,z)-H(n+1,z))
def order(k,a,extra):return int(np.ceil(abs(k)*a+extra+4*(abs(k)*a)**(1/3)))
def shift(Z,k,frm,to,rows,cols):
    """S[m, n] with field coefficients about `to` (orders rows) from those about `frm` (orders cols)."""
    v=np.asarray(to,float)-np.asarray(frm,float);R=np.hypot(*v);beta=np.arctan2(v[1],v[0])
    d=cols[None,:]-rows[:,None]
    if R==0:return (d==0).astype(complex)
    return Z(d,k*R)*np.exp(1j*d*beta)
def multiple(bodies,k,k0,pol,surround,extra):
    """Interaction of several bodies in one medium: list of (body, orders, T in trace form), and the solved coupling matrix."""
    parts=[(b,)+tmatrix(b,k,k0,pol,surround,extra) for b in bodies]
    sizes=[len(n) for _,n,_ in parts];at=np.r_[0,np.cumsum(sizes)]
    A=np.eye(at[-1],dtype=complex)
    # s_p/H-trace = T_p (incoming + sum_q shift s_q); incoming and s are stored as traces on each body's own circle
    for i,(p,np_,T) in enumerate(parts):
        for j,(q,nq,_) in enumerate(parts):
            if i!=j:
                S=shift(H,k,q['c'],p['c'],np_,nq)*J(np_,k*p['a'])[:,None]/H(nq,k*q['a'])[None,:]
                A[at[i]:at[i+1],at[j]:at[j+1]]=-T@S
    return parts,at,A
def tmatrix(b,k,k0,pol,surround,extra):
    """(orders, T) with s_n H_n(ka) = sum T[n,m] e_m J_m(ka)."""
    a=b['a'];n=np.arange(-(M:=order(k,a,extra)),M+1);z=k*a
    beta0=surround[1] if pol=='HH' else surround[0]
    dj,dh=k*dJ(n,z)/J(n,z)/beta0,k*dH(n,z)/H(n,z)/beta0      # normal flux per unit trace
    if b.get('kind')=='pec':
        return n,np.diag(-np.ones(len(n),complex)) if pol=='HH' else np.diag(-dj/dh)
    if b.get('kind')=='ibc':
        # Ez = Zs dEz/dr/(jw mu);  dHz/dr/(jw eps) = Zs Hz.  du/dr/beta = Y u with k0 in place of w.
        Y=1j*k0*ETA/b['zs'] if pol=='HH' else 1j*k0*b['zs']/ETA
        return n,np.diag(-(dj-Y)/(dh-Y))
    eps,mu=complex(b['eps']),complex(b.get('mu',1.));beta1=mu if pol=='HH' else eps
    k1=k0*np.sqrt(eps*mu);k1=k1 if k1.imag<=0 else -k1;z1=k1*a
    inside=b.get('inside') or []
    # Inner regular trace c on this circle; children answer with an outgoing trace W c about this centre.
    W=np.zeros((len(n),)*2,complex)
    if inside:
        parts,at,A=multiple(inside,k1,k0,pol,(eps,mu),extra)
        rhs=np.concatenate([T@(shift(J,k1,b['c'],q['c'],nq,n)*J(nq,k1*q['a'])[:,None]/J(n,z1)[None,:]) for q,nq,T in parts])
        s=np.linalg.solve(A,rhs)
        for i,(q,nq,_) in enumerate(parts):
            W+=(shift(J,k1,q['c'],b['c'],n,nq)*H(n,z1)[:,None]/H(nq,k1*q['a'])[None,:])@s[at[i]:at[i+1]]
    d1=np.diag(k1*dJ(n,z1)/J(n,z1)/beta1);e1=np.diag(k1*dH(n,z1)/H(n,z1)/beta1);I=np.eye(len(n))
    # e + s = (I+W)c ;  dj e + dh s = (d1 + e1 W) c
    flux=d1+e1@W;K=np.linalg.solve((I+W).T,flux.T).T            # interior flux per unit trace
    return n,np.linalg.solve(np.diag(dh)-K,K-np.diag(dj))
def fields(bodies,ghz,angles,pol,extra=26,observe=None):
    """GHOST's complex amplitude at each incidence angle in degrees; observe=None is backscatter."""
    k=2*np.pi*ghz*1e9/C0;phi=np.radians(np.atleast_1d(angles).astype(float));d=np.array([np.cos(phi),np.sin(phi)])
    parts,at,A=multiple(bodies,k,k,pol,(1.,1.),extra)
    inc=np.concatenate([T@(J(n,k*b['a'])[:,None]*1j**(n%4)[:,None]*np.exp(-1j*n[:,None]*phi)*np.exp(1j*k*(np.asarray(b['c'])@d))) for b,n,T in parts])
    s=np.linalg.solve(A,inc);psi=phi if observe is None else np.radians(np.broadcast_to(observe,phi.shape));o=np.array([np.cos(psi),np.sin(psi)])
    F=0
    for i,(b,n,_) in enumerate(parts):
        F=F+np.exp(1j*k*(np.asarray(b['c'])@o))*np.sum(s[at[i]:at[i+1]]/H(n,k*b['a'])[:,None]*1j**(n%4)[:,None]*np.exp(1j*n[:,None]*psi),axis=0)
    return -4j*F
def extinction_balance(bodies,ghz,phi,pol,extra=26,m=4096):
    """scattered/extinguished power; one when lossless, below one with loss."""
    psi=np.arange(m)*360/m;F=fields(bodies,ghz,np.full(m,phi),pol,extra,observe=psi)/(-4j)
    fwd=fields(bodies,ghz,[phi],pol,extra,observe=[phi+180.])[0]/(-4j)
    return float(np.mean(abs(F)**2)/(-fwd.real))
