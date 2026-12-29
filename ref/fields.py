"""SI lengths, GHz. H is signed and multiplied by eta0."""
import numpy as np
from scipy.integrate import solve_ivp
from scipy.constants import c,physical_constants
eta=physical_constants['characteristic impedance of vacuum'][0]
k=2*np.pi*1e9/c

def air(a,pol):
    t=np.radians(a)
    return np.sin(t)**2, np.cos(t)**(1 if pol=='TE' else -1)

def ab(e,m,s,pol):
    return (m,e-s/m) if pol=='TE' else (m-s/e,e)

def fields(L,f=10,a=0,pol='TE',pec=False):
    # Unknowns: r, forward and backward amplitudes per slab, transmission
    # (or rear surface current for PEC). Anchor waves at opposite ends.
    s,y=air(a,pol)
    n=2+2*sum(d!=0 for d,e,m in L)
    u=np.zeros((2,n+1),complex)
    u[:,0]=[1,-y]
    u[:,-1]=[1,y]
    rows=[]
    i=1
    for d,e,m in L:
        if d==0: # sheet e=Rs
            u[1]-=eta/e*u[0]
            continue
        A,B=ab(e,m,s,pol)
        z=np.sqrt(complex(A*B))
        if z.imag>0:z=-z
        if abs(z*k*f*d)<1e-4:
            # regular limit, including cutoff
            from scipy.linalg import expm
            u=expm(-1j*k*f*d*np.array([[0,A],[B,0]]))@u
            n-=2
            continue
        Y=z/A
        p=np.exp(-1j*k*f*d*z)
        u[:,i:i+2]=[[-1,-p],[-Y,Y*p]]
        rows.extend(u)
        u=np.zeros_like(u)
        u[:,i:i+2]=[[p,1],[Y*p,-Y]]
        i+=2
    u[:,i]=[0,-1] if pec else [-1,-y]
    M=np.array(rows+list(u))
    x=np.linalg.solve(M[:,:n],-M[:,-1])
    return x[0],(0j if pec else x[-1])

def ode(L,f=10,a=0,pol='TE',pec=False):
    s,y=air(a,pol)
    u=np.array([0,1] if pec else [1,y],complex)
    for d,e,m in reversed(L):
        if not d:
            u[1]+=eta/e*u[0]
        else:
            A,B=ab(e,m,s,pol)
            u=solve_ivp(lambda t,v:1j*k*f*np.array([A*v[1],B*v[0]]),
             (0,d),u,rtol=3e-13,atol=1e-14,method='DOP853').y[:,-1]
    return (y*u[0]-u[1])/(y*u[0]+u[1]),(0j if pec else 2*y/(y*u[0]+u[1]))

def results(L,f=10,a=0,pol='TE'):
    r,t=fields(L,f,a,pol)
    b,_=fields(L,f,a,pol,True)
    return np.array([r,t,b,1-abs(r)**2-abs(t)**2,1-abs(b)**2])

def db(z):
    return 20*np.log10(np.maximum(1e-30,np.abs(z)))

def stacks():
    rng=np.random.default_rng(611081)
    for i in range(120):
        L=[]
        for j in range(1+i%5):
            if rng.random()<.23:L.append((0,10**rng.uniform(-1,5),1))
            loss=0 if i%6==0 else 1
            L.append((10**rng.uniform(-6,-1.7), rng.uniform(-4,12)-1j*loss*rng.random(),
                      rng.uniform(.25,3)-.3j*loss*rng.random()))
        yield 'r'+str(i),L,rng.uniform(.3,25),rng.choice([0.,30.,78.,89.9]),['TE','TM'][i%2]
    for name,L in dict(air=[(.002,1,1)],sheet=[(0,eta/2,1)],thin=[(1e-14,5-.1j,1)],
      thick=[(500,3-200j,2-2j)],plasma=[(.1,-1,1)],left=[(.01,-2,-1)],
      neg=[(.01,-2-.0001j,-1)],enz=[(.011,1e-16-1e-17j,1)],
      cut=[(.02,.5,1)],tiny=[(.01,1e-12,1)],quarter=[(np.pi/40/k,4,1)],
      equal=[(.005,3-.1j,1)]*4,sheets=[(0,120,1),(0,240,1),(.001,6,1),(0,70,1)]).items():
        for a in (0,45,89.9999):
            for pol in ('TE','TM'):yield name,L,10.,a,pol

def check():
    errs=[]
    for i,(name,L,f,a,p) in enumerate(stacks()):
        if i<24:
            for pec in [False,True]:
                errs.append(np.max(np.abs(np.subtract(fields(L,f,a,p,pec),ode(L,f,a,p,pec)))))
            assert abs(fields(L,f,a,p)[1]-fields(L[::-1],f,a,p)[1])<1e-9
    print('ODE max',max(errs))
    assert max(errs)<1e-8
    assert np.allclose(results([(0,eta/2,1)]),[-.5,.5,-1,.5,0])
    assert abs(results([(.002,1,1)])[1]-np.exp(-.02j*k))<1e-14
