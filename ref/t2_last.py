from t2 import *
def run():
    n=5
    s=.97193
    t=.055
    layers=mirror(n,1.,4)
    layers[-1][0]/=s
    j=dict(name='L4',independent=True,layers=layers,R=375.,GHz=[F],tol=[t,0,0],last_only=True,root_center=s)
    def objective(p):
        x=np.ones((6*n,*p.shape[1:]))
        x[-3]=p[0]
        return -abs(response(j,x,F))
    trials=[]
    for seed in range(71249,71258):
        r=differential_evolution(objective,[(1-t,1+t)],vectorized=True,updating='deferred',seed=seed,tol=1e-10,maxiter=150)
        trials.append([float(db(r.fun)),float(r.x[0])])
    # Transfer the last-scale perturbation to input d and prove a
    # bracket by two real interval evaluations of the imaginary voltage.
    def sign(h):
        u,v=I(0),I(1)
        for i,(d,e,m,l) in enumerate(reversed(layers)):
            z=iv.sqrt(I(m)/I(e))
            a=2*iv.pi*I(F)*10**9*I('0.0254')/C*I(d)*(h if i==0 else 1)*iv.sqrt(I(e)*I(m))
            u,v=u*iv.cos(a)+z*v*iv.sin(a),v*iv.cos(a)-u/z*iv.sin(a)
        return u
    assert sign(s-1e-8)*sign(s+1e-8)<0
    j.update(db=0.,trials=trials)
    print(trials)
    return j
if __name__=='__main__':
    Path('cases/t2_last.json').write_text(json.dumps([run()],indent=1)+'\n')
