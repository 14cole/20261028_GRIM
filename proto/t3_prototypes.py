"""P5, exact feasible witness for linear mixture, and quarter-wave sentinels. Review only."""
from t3_common import *
from itertools import combinations
from scipy.optimize import root
from time import perf_counter
more=json.loads(Path('cases/t3_follow.json').read_text())
def paired(r,t,u,v,q,max_turns):
    """q = thickness2 / thickness1. Both slabs must be passive, symmetric and same material.
    Assume attenuation resolvable and within-band phase unwrapped at first thickness."""
    def logp(s11,s21):
        a=(1-s11**2+s21**2)/(2*s21)
        disc=np.sqrt(a*a-1)
        p=np.where(np.abs(a+disc)<1,a+disc,a-disc)
        return np.log(np.abs(p))+1j*np.unwrap(np.angle(p))
    P,Q=logp(r,t),logp(u,v)
    delta=[float(np.median(abs(np.exp(q*(P-2j*np.pi*m))-np.exp(Q)))) for m in range(max_turns+1)]
    idx=np.argsort(delta)
    if delta[idx[0]]>.02 or delta[idx[1]]-delta[idx[0]]<.05:return None
    return int(idx[0])
def witness(f,d,p):
    """Single frequency, PEC, mu=1, linear materials, simplex.
    Finding a witness proves feasibility. Failure to find one proves nothing."""
    def residual(x):
        n=np.sqrt(complex(*x))
        z=1j*np.tan(2*np.pi*f*1e9*d*.0254*n/299792458)/n
        return z.real-1,z.imag
    target=root(residual,[8.,-4.],tol=1e-12)
    if np.linalg.norm(residual(target.x))>1e-10:return
    for ix in combinations(range(len(p)),3):
        a=p[list(ix)]
        mat=np.stack([np.ones(3),a.real,a.imag])
        if np.linalg.det(mat)==0:continue
        w=np.linalg.solve(mat,np.r_[1.,target.x])
        if min(w)>=0:
            out=np.zeros(len(p))
            out[list(ix)]=w
            return out
def sentinel(lo,hi,l):
    """Feature probes for quarter-wave stacks only. Retain the normal test points."""
    layers=L(l)
    nodes=set(ir.stack_test_points([lo,hi],layers))
    for d,e,m in l:
        if d==0:continue
        n=np.sqrt(complex(e)*complex(m)).real
        if n==0:continue
        f0=299792458/(4*.0254*d*1e9*n)
        nodes.update(x for x in np.arange(f0,hi,2*f0) if lo<x<hi)
    return ir.refine_impedance_rows([lo,hi],lambda f:c.compute_stack_impedance_many(f,layers,'pec'),test_points=sorted(nodes))
if __name__=="__main__":
    rng=np.random.default_rng(527987)
    for tag,branch in more['phase'].items():
        D=np.load('cases/t3_lorentz'+tag+'.npz')
        t,u=D['t'],D['u']
        data=sp.SParameters(D['f'],t*0,t)
        z=lambda:rng.normal(size=t.size)+1j*rng.normal(size=t.size)
        m=paired(0*t,t,0*t,u,.81,8)
        noisy=paired(z()*.0003,t+z()*.0003,z()*.0003,u+z()*.0003,.81,8)
        alias=paired(0*t,t,0*t,u,.81,200)
        a=sp.extract(data,sp.SampleSetup(float(tag)*.0254,branch=m))
        print('P5',tag,branch,m,noisy,alias,np.max(abs(a.eps-D['e'])))
    for tag,(f,d,w,v,E,_) in json.loads(Path('cases/t3_challenge.json').read_text())['mix'].items():
        p=np.array(v,dtype=complex)
        start=perf_counter()
        y=witness(f,d,p)
        seconds=perf_counter()-start
        print('P4',tag,y,abs(y@p-complex(E)),c.compute_metal_loss_db_many([f],0,L([(d,y@p,1)]),'te'),seconds)
    for tag,(lo,hi,(f,l,r,rc)) in more['mirror'].items():
        if not tag.startswith('5-'):continue
        start=perf_counter()
        a=sentinel(lo,hi,l)
        z=np.interp(f,a.frequencies,a.impedance)
        print('sentinel',tag,len(a.impedance),a.unresolved,a.after,abs((z-c.ETA0)/(z+c.ETA0)-complex(rc)),perf_counter()-start)
