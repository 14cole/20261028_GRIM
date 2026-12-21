"""Second experiment. The partial sum can only nominate rows for exact checking."""
import numpy as np
from ghost_backend.compressed import hmatrix as hm

def score(t,x,y,mult,cols):
    err=abs(x-y)
    p=(err@mult)/t.operator_norm
    q=(err@(mult*t.compression_columns[cols]))*t.compression_rows/t.compression_norm
    assert np.isfinite(p+q).all()
    return np.maximum(p,q)

def screen(oracle,ops,count,state,ev,study=False):
    x=ops[0]
    rows=np.arange(x.n)
    blocked=np.r_[state['cal'],x.sample_rows]
    rng=np.random.default_rng(36091)
    pieces=np.array_split(rows,8)
    cols=np.array([rng.choice(p) for p in pieces])
    sizes=np.array(list(map(len,pieces)),float)
    fetch=hm._Fetcher(oracle,x.order,x.checkpoint,tail_rows=rows)
    values=fetch(rows,cols)
    count((fetch.calls,fetch.entries))
    assert fetch.entries==8*x.n
    ev.update(columns=cols.tolist(),screen_entries=fetch.entries)
    scores=[]
    for t,ref in zip(ops,values):
        base=t._get_positions(rows,cols)
        quality=score(t,base,ref,sizes,cols)
        scores.append(quality)
        if study:
            # Offline. Reconstruct the effect of multiplying one row of one
            # list at each possible position. Eight columns only, masks applied
            # to the affected list and no mutation of the underlying operator.
            stats=ev.setdefault('flag',{}).setdefault(t.oracle.pol,{})
            for b in t.far:
                damaged=base.copy()
                chosen=np.flatnonzero(np.isin(cols,b.columns))
                damaged[b.start:b.stop,chosen]*=1+2.e-6
                values2=score(t,damaged,ref,sizes,cols)
                stats[int(b.row)]=np.flatnonzero((values2>hm.OPERATOR_ERROR_LIMIT)&
                    (rows>=b.start)&(rows<b.stop)).tolist()
    top=np.max(scores,axis=0)
    top[blocked]=0
    ev['projected']=float(top.max())
    ranked=np.argsort(-top,kind='stable')[:8]
    return np.sort(ranked[top[ranked]>hm.OPERATOR_ERROR_LIMIT])
