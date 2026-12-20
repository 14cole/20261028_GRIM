"""Probe the real spatial permutation without assembling coefficients."""
import csv,numpy as np,sys,os,runpy
from pathlib import Path
import repair,coverage_fit,trace_fit
class Stop(BaseException):pass
def audit(hm,rec,t):
    tree=t.tree
    leaves=np.flatnonzero(tree.left<0)
    total=max(1,min(max(hm.SAMPLE_MIN_ROWS,len(leaves)),hm.SAMPLE_BYTES//(16*t.n),t.n))
    centers=(tree.start[leaves]+tree.stop[leaves])//2
    guarded=coverage_fit.choices(t,centers,leaves)[0] if len(centers)<=total else centers
    _,ends=repair.blocks(t)
    def sample(r,k):
        used=np.zeros(t.n,bool)
        if len(r)>total:r=r[hm._spread(total,len(r))]
        used[r]=True
        return np.sort(np.r_[r,hm._fresh(used,total-len(r),np.random.default_rng(k))])
    def cover(x):return set(np.searchsorted(ends,t.order[x],side='right'))
    def loc(x):return set(np.searchsorted(tree.stop[leaves],x,side='right'))
    span=len(loc(t.position[np.arange(ends[-3],ends[-1])])) if len(ends)==6 else 0
    import bound
    bound.certificate(rec["case"],t,leaves,ends,total)
    rows=[]
    for seed in range(256):
        a=sample(centers,seed);b=sample(guarded,seed);c=repair.plan(t,b)
        assert len(c)==len(b)==len(set(c))==total and np.all((0<=c)&(c<t.n))
        assert cover(c)>=cover(b) and loc(c)>=loc(b)
        rows.append(dict(case=rec['case'],unknowns=t.n,groups=len(ends),leaves=len(leaves),small_span=span,samples=total,seed=seed,original=len(cover(a)),guarded=len(cover(b)),lost=len(cover(a)-cover(b)),repaired=len(cover(c)),exchanges=len(set(c)-set(b))))
    with open(rec['case']+'.csv','x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        w.writeheader();w.writerows(rows)
    print(rec['case'],t.n,len(ends),[(k,sum(r[k]<len(ends) for r in rows)) for k in ('original','guarded','repaired')],sum(r['lost']>0 for r in rows),flush=True)
def install(hm,rec):
    def measure(oracle,targets):
        assert hm._paired_densities(targets)
        audit(hm,rec,targets[0]);raise Stop()
    hm._assemble=measure
trace_fit.install=install
os.environ['TRACES']='{}'
root,*cases=sys.argv[1:]
for case in cases:
    sys.argv=['run.py',root,case,'weighted','layout','variant=x2_1','nested_flux=1','fitseed=43']
    try:runpy.run_path(str(Path(__file__).resolve().with_name('run.py')),run_name='__main__')
    except Stop:pass
    else:raise ValueError('probe failed')
