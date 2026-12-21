"""Post-hoc sampled list experiment, using the two actual sets of oracle coefficients."""
from probe import h,ROOT,sha
import json,numpy as np,sys,time
from collections import Counter
from balance import balanced
ids=np.load(ROOT/'local/map.npz',allow_pickle=False)['ids']
G=np.searchsorted([7241,7262,14206,21150,21629,22108,22451],ids,side='right')
base=ROOT/'local'/'foil-stock'
meta=json.loads((base/'results.json').read_bytes())['details']
M,N=1069,356
T=np.array([item['cut']/.05 for item in meta])
A=[]
for channel in meta:
    x=np.load(base/(channel['pol']+'-private.npz'),allow_pickle=False)
    assert sha(x['ref'])==channel['exact']
    # Restore production scaling, with the row multiplier applied first.
    unit=x['scale'].min()
    allvals=x['scale']
    a=x['ref']*allvals
    A.append(np.ascontiguousarray(a.T))
def replay(rank,seed,policy):
    start=time.perf_counter()
    initial=h._spread(h._initial_count(M,rank),M)
    sample=initial
    if policy in ('local','strata'):
        sample,_=balanced(initial,[356,356,357],G,policy)
    if policy=='jitter':
        rnd=np.random.default_rng((seed,140,3329))
        edges=np.arange(len(sample)+1)*M//len(sample)
        sample=rnd.integers(edges[:-1],edges[1:])
    if policy=='one':
        sample=h._spread(len(initial)+1,M)
    if policy=='two':
        sample=h._spread(len(initial)+2,M)
    if policy=='third':
        sample=sample.copy()
        sample[1:-1:3]+=1
        sample[2:-1:3]-=1
    if policy=='mid':
        sample=((np.arange(len(initial))+.5)*M/len(initial)).astype(int)
    assert np.all(np.diff(sample)>0) and min(sample)>=0 and max(sample)<M
    entries=0
    def rows(ii):
        nonlocal entries
        entries+=len(ii)*N
        return [a[ii] for a in A]
    def sub(ii,jj):
        nonlocal entries
        entries+=len(ii)*len(jj)
        return [a[np.ix_(ii,jj)] for a in A]
    factors,estimate=h.cross_approximation(rows,None,(M,N),T,rank,np.random.default_rng((seed,140)),submatrix=sub,svd_fraction=.05,initial_rows=sample)
    elapsed=time.perf_counter()-start
    ch=[]
    for info,(l,r),a,tol in zip(meta,factors,A,T):
        diff=abs(l@r-a)
        err=diff.sum(axis=0)/info['norm']
        ch.append(dict(pol=info['pol'],rank=l.shape[1],peak=float(err.max()),over=int(sum(err>1e-11)),
                       ratio=float(np.linalg.norm(diff)/tol)))
    return dict(method=policy,guess=rank,seed=seed,initial=len(sample),n0=int(sum((sample<356)&(sample%3==0))),queries=entries,estimate=float(estimate),seconds=elapsed,channels=ch)
if __name__=='__main__':
    res=[]
    for key in ('stock','local','strata','jitter'):
        tests=[replay(j,seed,key) for seed in (20261017,20261018,20261019) for j in range(8,105)]
        bad=[a for a in tests if max(c['peak'] for c in a['channels'])>1.e-11]
        print(key,len(bad),len(tests),np.mean([a['queries'] for a in tests]),max(c['peak']for a in tests for c in a['channels']),flush=True)
        res.extend(tests)
    (base/'sensitivity.json').write_text(json.dumps(res,allow_nan=False)+'\n')
