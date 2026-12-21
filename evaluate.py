"""Independent comparisons using each actual dense residual matrix, no inverse substitution."""
import json,hashlib
import numpy as np
from pathlib import Path

def sha(x):return hashlib.sha256(x.tobytes()).hexdigest()
TAGS=('s','s1','s2','tail','tail1','tail2','w','w1','w2','sd')
def check(out,i,x,rhs,factor):
    assert factor._condition_scaling is not None and factor.a.shape==(12000,12000)
    b=sha(rhs)
    def metric(y,e):
        p,q=factor.backward_errors_by_column(y,rhs,e)
        assert np.isfinite(p).all() and np.isfinite(q).all()
        return {'p':float(p.max()),'q':float(q.max()),'pq':int((p>1e-12).sum()),'qq':int((q>1e-12).sum()),'worst':int(q.argmax())}
    tests={'direct':metric(x,rhs-factor.a@x)}
    for tag in TAGS:
        where=out.parent/tag
        d=json.loads((where/'stats.json').read_text())
        y=np.load(where/f'x{i}.npy',allow_pickle=False,mmap_mode='r')
        hy=np.load(where/f'hx{i}.npy',allow_pickle=False,mmap_mode='r')
        row=d['batches'][i]
        assert d['quality'] and row['b']==b and row['x']==sha(y)
        assert x.shape==y.shape==hy.shape
        ay=factor.a@y
        tests[tag]={'retained':metric(y,rhs-hy),'operator':metric(y,hy-ay),
                    'total':metric(y,rhs-ay),'hx':sha(hy)}
        del y,hy,ay
    (out/f'row{i}.json').write_text(json.dumps(tests,allow_nan=False))
    return tests
