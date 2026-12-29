"""L0, L1 with independent real and imaginary channels, all +/- percentage."""
from t2 import *
def run(c):
    assert not c['R']
    def objective(p):
        z=0
        for (d,e,m,l),(t,a,h,b,g) in reversed(list(zip(c['layers'],p.reshape(-1,5,*p.shape[1:])))):
            e=e*(a-1j*l*h); m=m*(b-1j*l*g)
            q=np.sqrt(m/e)
            v=1j*np.tan(2*np.pi*F*1e9*.0254*d*t/C*np.sqrt(e*m))
            z=q*(z+q*v)/(q+z*v)
        return -abs((z-1)/(z+1))
    assert abs(objective(np.ones(5*len(c['layers'])))+abs(response(c,[1]*3,F)))<1e-12
    t,e,m=c['tol']
    bounds=[(1-x,1+x) for x in [t,e,e,m,m]*len(c['layers'])]
    trials=[]
    for seed in range(71249,71258):
        res=differential_evolution(objective,bounds,vectorized=True,updating='deferred',seed=seed,popsize=12,tol=1e-9,maxiter=400)
        trials.append((float(db(res.fun)),res.x.tolist()))
    return dict(name=c['name'],db=max(trials)[0],scales=max(trials)[1],repeats=[x[0] for x in trials])
jobs=json.loads(Path('cases/t2.json').read_text())
Path('cases/t2_per.json').write_text(json.dumps([run(c) for c in jobs if c['name'] in ('L0','L1')],indent=1)+'\n')
