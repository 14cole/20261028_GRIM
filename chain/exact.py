"""Analytic translated PEC cylinder and a line integral in exp(+i omega t)."""
import numpy as np
from scipy import special as sp

C=299792458.
F=np.linspace(8.,12.,9)
AZ=np.arange(0.,360.,3.)
CENTER=np.array([.024,-.013])
R={'small':.001,'large':.0025}
L=.08
MID=np.array([.012,-.009,.030])
CUT=np.arange(15.,171.,15.)
TILT=[0.,30.]
POL=['HH','VV']
K=2*np.pi*F*1.e9/C

def raw(radius,N=16,az=AZ):
    # TM and TE. The circular cylinder surface conditions are E_z = 0 and dH_z/dr = 0.
    n=np.arange(-N,N+1)[:,None]
    x=K*radius
    ch=[]
    for J,H in [(sp.jv,sp.hankel2),(sp.jvp,sp.h2vp)]:
        ch.append(4j*((-1.)**n * J(n,x)/H(n,x)).sum(axis=0))
    a=np.deg2rad(az)
    phase=np.exp(2j*np.outer(CENTER[0]*np.cos(a)+CENTER[1]*np.sin(a),K))
    return phase[...,None]*np.stack(ch,axis=1)

def frame(tilt):
    a=np.deg2rad(tilt)
    t=np.array([0.,np.sin(a),np.cos(a)])
    n=np.array([0.,np.cos(a),-np.sin(a)])
    q=np.deg2rad(CUT)
    d=np.column_stack((-np.cos(q),np.sin(q)*n[1],np.sin(q)*n[2]))
    return t,n,d

def line(tilt):
    # Electric radar basis e_theta,e_phi. For broadside TM=t and TE=t x d.
    t,n,d=frame(tilt)
    p=np.arctan2(d[:,1],d[:,0])
    s=np.sin(p)
    c=np.cos(p)
    V=np.column_stack((d[:,2]*c,d[:,2]*s,-np.hypot(d[:,0],d[:,1])))
    H=np.column_stack((-s,c,np.zeros_like(c)))
    U=np.cross(t,d)
    B=raw(R['large'],az=CUT)-raw(R['small'],az=CUT)
    out=[]
    for a,b in ((V,V),(H,H),(V,H)):
        out.append(-B[:,:,0]*((a@t)*(b@t))[:,None]+B[:,:,1]*((a*U).sum(1)*(b*U).sum(1))[:,None])
    return np.stack(out,axis=-1)*(L/(4*np.pi))*np.exp(2j*np.outer(d@MID,K))[...,None]

def image(radius,x,y,pol):
    # Direct coherent body-frame sum, compensating the known positive monostatic phase.
    # Full-turn uniform angles, uniform frequencies and Hann taper on frequency only.
    s=raw(radius)[:,:,pol]/(2*np.sqrt(K))
    taper=np.hanning(len(K))
    out=np.zeros((len(x),len(y)),complex)
    for a,row in zip(np.deg2rad(AZ),s):
        out+=(np.exp(-2j*np.outer(x,np.cos(a)*K))*(row*taper))@np.exp(-2j*np.outer(K*np.sin(a),y))
    return out/(len(AZ)*taper.sum())

def checks():
    for name,radius in R.items():
        z=raw(radius)
        for N in (4,8,12):
            print(name,N,'max abs B vs 16 harmonics',np.max(abs(raw(radius,N)-z)))
        assert np.max(abs(raw(radius,12)-z))<1.e-12
    # The long-wavelength TE limit has n=0 and both |n|=1 contributions.
    for a in [1.e-5,1.e-6,1.e-7]:
        ratio=raw(a,az=[0.])[0,:,1]/(3*np.pi*(K*a)**2*np.exp(2j*K*CENTER[0]))
        print('TE small-radius limit',a,max(abs(ratio-1)))
    assert max(abs(ratio-1))<1.e-6
    assert np.max(abs(line(0.)[...,2]))<1.e-14

if __name__=='__main__':
    checks()
