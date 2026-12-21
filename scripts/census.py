"""Independent audit, outside the decision. Re-fetch every column on the affected support."""
import numpy as np
import time,sys
from paired import hm,full_size,LIMIT

def inspect(oracle,old,new,ev):
    start=time.perf_counter()
    a,b=ev['start'],ev['stop']
    cl=np.arange(old[0].n)
    if old[0].n<=2500:a,b=0,len(cl) # all rows on smaller cases
    result={};store={}
    for x,y in zip(old,new):
        x.verify_integrity('audit base')
        y.verify_integrity('audit replacement')
        # Exactly one old block gone, exactly one new one. Others still share storage.
        assert x.near==y.near and x.dense_far==y.dense_far[:-1]
        assert [z for z in x.far if z.row!=ev['node']]==y.far
        for z in (x,y):store[id(z)]=[]
    for base in range(a,b,24):
        rows=np.arange(base,min(base+24,b))
        fetch=hm._Fetcher(oracle,old[0].order,old[0].checkpoint,tail_rows=rows)
        vals=fetch(rows,cl)
        for x,y,ref,tail in zip(old,new,vals,fetch.tails):
            for z in (x,y):
                error=abs(ref-z._get_positions(rows,cl))
                p=(error.sum(axis=1)+tail)/z.operator_norm
                u=z.compression_columns
                q=((error*u).sum(axis=1)+tail*u.max())*z.compression_rows[rows]/z.compression_norm
                assert np.isfinite(p+q).all()
                store[id(z)].append(np.stack((p,q),axis=1))
    for x,y in zip(old,new):
        v=result[x.oracle.pol]={}
        for key,z in [('before',x),('after',y)]:
            r=np.vstack(store[id(z)])
            pos=np.flatnonzero(r.max(axis=1)>LIMIT)+a
            v[key]=dict(norm=z.operator_norm,scaled_norm=z.compression_norm,maxima=r.max(axis=0).tolist(),
                        misses=len(pos),positions=pos.tolist(),ids=z.order[pos].tolist())
    ev['audit']=dict(seconds=time.perf_counter()-start,rows=b-a,channels=result)
if __name__=='__main__':
    full_size(sys.argv[1],sys.argv[2],int(sys.argv[3]),inspect)
