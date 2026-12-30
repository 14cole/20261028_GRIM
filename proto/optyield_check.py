"""Exhaustive rankings including trial-rescoring and known exact optima."""
from optyield import *
from time import process_time
A=json.load(open("cases/optyield_trials.json"))
def ix(j,x):
    return next(i for i,q in enumerate(j['rows']) if (q['r'],q['t'])==pair(x))
def expectations(j,seed,n):
    return np.array(next(q['fail'] for q in A if q['plan']==j['name'] and q['seed']==seed and q['n']==n))
def check(j,mode,n,seed,keep=15,ds=d):
    xs=search(j,mode,n,seed,keep,ds=ds)
    robust=mode==INVERSE_SCORE_ROBUST
    ref=np.array([q['gap' if robust else 'fail'] for q in j['rows']])
    exp=ref if robust else expectations(j,seed,n)
    order=[ix(j,x) for x in xs]
    assert order==np.argsort(exp,kind='stable')[:keep].tolist(),(order,np.argsort(exp,kind='stable').tolist())
    err=float(np.max(abs(exp[order]-[x.score_db for x in xs])))
    assert err < (1.e-6 if robust else 1.e-10),err
    return dict(plan=j['name'],robust=robust,n=n,seed=seed,keep=keep,error=err,first=pair(xs[0]),expected=ref[order[0]],regret=ref[order[0]]-min(ref),tied=int(sum(exp==min(exp))))
if __name__=='__main__':
    tic=process_time()
    subset=sys.argv[1] if len(sys.argv)>1 else 'all'
    for j in fdata['plans']:
        if subset!='all' and j['name']!=subset:continue
        for mode in [INVERSE_SCORE_ROBUST,INVERSE_SCORE_YIELD]:
            for n in [64] if mode==INVERSE_SCORE_ROBUST else [64,16,256,1024]:
                choices=[81107]
                if mode==INVERSE_SCORE_YIELD:
                    if n in (16,64):choices=fdata['seeds']
                    elif j['name']=='tm':choices.extend([81114])
                for seed in choices:
                    for keep in ([15,1] if n==64 and seed==81107 else [15]):
                        result=check(j,mode,n,seed,keep)
                        print(json.dumps(dict(**result,time=round(process_time()-tic,2))),flush=True)
