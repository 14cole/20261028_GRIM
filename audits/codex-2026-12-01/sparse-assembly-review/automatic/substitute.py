"""Use the previously audited list IDs for a post-hoc causal replacement, with exact dense list storage."""
import numpy as np
import json
from pathlib import Path

def replace(blocks, oracle, targets, hm, exact_call):
    first=targets[0]
    chosen=[b['cluster'] for b in blocks if max(max(x) for x in b['max_error'])>1e-11]
    ferr=hm._Fetcher(oracle,first.order,lambda:None)
    ids={b.row:b for b in first.far+first.dense_far}
    screens=[]
    for k,r in ids.items():
        w=len(r.columns); rows=np.arange(r.start,r.stop)
        for num in (8,32):
            cc=np.floor((np.arange(num)+.5)*w/num).astype(int)
            assert num<=w
            vs=exact_call(ferr,rows,r.columns[cc])
            vals=[]
            for t,v in zip(targets,vs):
                old=next(b for b in t.far+t.dense_far if b.row==k)
                pred=old.u[:,cc] if old.v is None else old.u@old.v[:,cc]
                err=abs(pred-v).sum(axis=1).max()/(1e-11*t.operator_norm)
                vals.append([float(err),float(err*w/num)])
            screens.append(dict(cluster=k,w=w,m=len(rows),k=num,statistics=vals))
    p=Path(__file__).resolve().parent/'results'/f'prospective-{first.n}.json'
    p.write_text(json.dumps(screens,indent=1)+'\n')
    for k in chosen:
        r=ids[k];col=r.columns
        bank=[np.empty((r.stop-r.start,len(col)),complex) for t in targets]
        for lo in range(r.start,r.stop,32):
            hi=min(lo+32,r.stop)
            for a,v in zip(bank,exact_call(ferr,np.arange(lo,hi),col)):
                a[lo-r.start:hi-r.start]=v
        for ti,(t,val) in enumerate(zip(targets,bank)):
            old=next(b for b in t.far+t.dense_far if b.row==k)
            prefix=Path(__file__).resolve().parent/'results'/f'list-{first.n}-{k}-{ti}.npz'
            np.savez_compressed(prefix,absolute_error=abs(old.values()-val),row_scale=t.compression_rows[old.start:old.stop],
                col_scale=t.compression_columns[old.columns],physical_norm=t.operator_norm,scaled_norm=t.compression_norm,
                physical_rows=t.order[old.start:old.stop],physical_cols=t.order[old.columns],sample_mask=np.isin(np.arange(old.start,old.stop),t.sample_rows))
            new=hm.BlockRow(old.row,old.start,old.stop,old.ranges,val,None,2)
            t._reserve(new.nbytes-old.nbytes)
            if old in t.far:
                t.far.remove(old);t.dense_far_rows+=1
            else:t.dense_far.remove(old)
            t.dense_far.append(new)
    for t in targets:
        near=t.evidence['near_coefficients']
        t._index();t._norms();t._validate();t._evidence(near)
    return dict(clusters=chosen,logical_entries=ferr.entries)
