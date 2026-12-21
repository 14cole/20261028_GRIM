"""Freeze the prior rule. Only the calibration sample determines the top leaf."""
import json,sys
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from ghost_backend.compressed import hmatrix as hm
from probe import errors
from cases import cases,driver
SAMPLE=hm._sample
LIMIT=hm.OPERATOR_ERROR_LIMIT

def rank(ops):
    x=ops[0]
    ids=x.sample_rows.copy()
    values=[]
    assert len(ops)==2
    for t in ops:
        assert np.array_equal(ids,t.sample_rows) and np.array_equal(x.order,t.order)
        step=max(1,hm.VALIDATION_CHUNK_BYTES//(16*t.n))
        e=np.vstack([errors(t,ids[k:k+step], t.sample_values[k:k+step],
                            t.sample_tail[k:k+step]) for k in range(0,len(ids),step)])
        assert np.allclose(e.max(axis=0), [t.calibration_error,t.scaled_calibration_error],
                           rtol=1e-7,atol=1e-19)
        values.append(e)
    scores=np.stack(values).max(axis=(0,2))
    winner=int(ids[scores.argmax()])
    tree=x.tree
    leaves=np.where(tree.left<0)[0]
    ranges=[(int(tree.start[i]),int(tree.stop[i])) for i in leaves]
    selected,=[i for i,(a,b) in enumerate(ranges) if a<=winner<b]
    return dict(leaf=selected,ranges=ranges,top=float(scores.max()),winner=winner,cal=ids.tolist())

def positions(state,hold):
    a,b=state['ranges'][state['leaf']]
    pool=np.setdiff1d(np.arange(a,b),np.r_[state['cal'],hold])
    assert len(pool)>=8
    rng=np.random.default_rng(34001)
    return np.array([rng.choice(p) for p in np.array_split(pool,8)],dtype=np.int64)

def census(oracle,ops,state):
    x=ops[0]
    state.update(n=x.n,hold=x.sample_rows.tolist())
    extra=positions(state,x.sample_rows)
    state['extra']=extra.tolist()
    state['channels']={}
    columns=np.arange(x.n)
    mats=[np.empty((t.n,2)) for t in ops]
    # Extra diagnostics of candidate masks. Record where a 2e-6 list-row
    # perturbation would genuinely exceed the operator limit. No solver mutation.
    blocks=[{int(b.row):[int(b.start),int(b.stop),int(len(b.columns)),[]] for b in t.far} for t in ops]
    for k in range(0,x.n,48):
        rows=columns[k:k+48]
        fetch=hm._Fetcher(oracle,x.order,x.checkpoint,tail_rows=rows)
        vals=fetch(rows,columns)
        for t,data,tail,mat,lists in zip(ops,vals,fetch.tails,mats,blocks):
            ref=t._get_positions(rows,columns)
            c=t.compression_columns
            err=abs(ref-data)
            mat[rows,0]=(err.sum(1)+tail)/t.operator_norm
            mat[rows,1]=((err*c).sum(1)+tail*c.max())*t.compression_rows[rows]/t.compression_norm
            for b in t.far:
                u=np.flatnonzero((rows>=b.start)&(rows<b.stop))
                if not u.size:continue
                w=np.ix_(u,b.columns)
                delta=abs(ref[w]*(1+2e-6)-data[w])-err[w]
                p=mat[rows[u],0]+delta.sum(1)/t.operator_norm
                q=mat[rows[u],1]+(delta*c[b.columns]).sum(1)*t.compression_rows[rows[u]]/t.compression_norm
                lists[int(b.row)][3].extend(rows[u][np.maximum(p,q)>LIMIT].tolist())
    for t,m,lists in zip(ops,mats,blocks):
        t.verify_integrity('after census')
        assert np.isfinite(m).all()
        bad=np.flatnonzero(m.max(1)>LIMIT)
        state['channels'][t.oracle.pol]=dict(maxima=m.max(0).tolist(),bad=bad.tolist(),
            stock=float(m[t.sample_rows].max()),probe=float(m[extra].max()),blocks=lists)

def run(case,arm,ref,path):
    def install(lib,rule,seed):
        if arm=='dense':return []
        hm.secrets=SimpleNamespace(randbits=lambda n:seed)
        def sample(oracle,ops,count,*,validation=False):
            if not validation:return SAMPLE(oracle,ops,count)
            state=rank(ops)
            SAMPLE(oracle,ops,count,validation=True)
            census(oracle,ops,state)
            path.write_text(json.dumps(state,allow_nan=False,separators=(',',':'))+'\n')
        hm._sample=sample
        return []
    driver.install=install
    driver.run(cases[case],arm,'audit',case,ref,'36')

if __name__=='__main__':run(*sys.argv[1:4],Path(sys.argv[4]))
