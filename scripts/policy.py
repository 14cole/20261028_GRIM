"""Fit-only research. No knowledge of test inputs, audit rows or angles."""
import numpy as np
import threading
def install(hm,rule):
    data={}
    orig=hm._truncation_fraction
    if rule=='svd':
        hm._truncation_fraction=lambda ts:orig(ts)*.1
    elif rule=='tight':
        hm.fit_tolerance=lambda oracle:1e-13
    elif rule in ('row','row4','extra'):
        lock=threading.Lock()
        def keep_rank(s,tail,tol,m,mode,source):
            r=int(np.count_nonzero(tail>tol))
            k=r
            if r<len(s) and tol>0 and s[r]>0:
                if rule=='extra':
                    k+=1
                else:
                    # Output rows are right directions of the transposed cross fit.
                    # Bound discarded L2 norm per output row, in the scaled space.
                    # tail[k] globally bounds every row. Only expand needed modes.
                    budget=(4. if rule=='row4' else 1.)*tol/np.sqrt(m)
                    stop=int(np.count_nonzero(tail>budget*.5))
                    if stop>k:
                        with hm._cross_allocation(96*m+16*(stop-k)):
                            sq=np.zeros(m)
                            rem=tail[stop]**2 if stop<len(s) else 0.
                            for j in range(stop-1,k-1,-1):
                                x=mode(j)
                                sq+=np.square(abs(x)*s[j])
                                if sq.max()+rem>budget**2:
                                    k=j+1
                                    break
            with lock:
                d=data.setdefault(source,[0,0,0,0])
                d[0]+=1;d[1]+=int(k>r);d[2]+=k-r;d[3]=max(d[3],k-r)
            return k
        # Research substitution on these two functions only.
        import inspect
        ns=dict(vars(hm),keep_rank=keep_rank)
        for f,a,b in [
          (hm.recompress,'keep = int(np.count_nonzero(tail > tolerance))',
           "keep = keep_rank(s,tail,tolerance,len(qv),lambda j:qv @ zh[j].conj(),'cross')"),
          (hm._compress_exact_list,'rank = int(np.count_nonzero(tail > tail_limit))',
           "rank = keep_rank(sigma,tail,tail_limit,m,lambda j:u[:,j],'direct')")]:
            code=inspect.getsource(f)
            assert code.count(a)==1
            exec(code.replace(a,b),ns)
            setattr(hm,f.__name__,ns[f.__name__])
    else:assert rule in ('base','baseLU')
    return data
