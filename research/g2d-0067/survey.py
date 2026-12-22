"""Estimate cold-operator representation limits. No data in the numerical path are changed."""
from pathlib import Path
import sys,json,collections,zlib
import numpy as np
sys.path.insert(0,'base')
import run
from ghost_backend.compressed import runtime
key=sys.argv[2]
tag='timescan'
d=Path('scan')/key
d.mkdir(parents=True,exist_ok=True)
total=collections.Counter()
old=runtime.hierarchical
def watch(*args,**kw):
    op,reason=old(*args,**kw)
    if isinstance(op,(tuple,list)) and len(op)==2:
        te,tm=op
        total['operator']+=tm.bytes
        for name in ['near','far','dense_far']:
            p={(b.start,b.stop,tuple(b.ranges)):b for b in getattr(te,name)}
            for b in getattr(tm,name):
                t=p.get((b.start,b.stop,tuple(b.ranges)))
                for field in ['u','v']:
                    v=getattr(b,field)
                    if v is None:continue
                    a=getattr(t,field,None)
                    x=np.ascontiguousarray(v).view('u8').reshape(-1,2)
                    size=v.nbytes
                    total[name]+=size
                    total['payload']+=size
                    total['n_blocks']+=1
                    total['largest']=max(total['largest'],size)
                    total['zeros']+=16*int((x==0).all(axis=1).sum())
                    total['zero_words']+=8*int((x==0).sum())
                    total['raw_deflate']+=len(zlib.compress(x,1))
                    if a is not None and a.shape==v.shape:
                        y=np.ascontiguousarray(a).view('u8').reshape(-1,2)
                        diff=np.bitwise_xor(x,y)
                        equal=(diff==0).all(axis=1)
                        total['corresponding']+=size
                        total['whole']+=int(equal.all())*size
                        total['equal_nonzero']+=16*int((equal & np.any(x!=0,axis=1)).sum())
                        total['delta_deflate']+=len(zlib.compress(diff,1))
                        total['equal_words_nonzero']+=8*int(((diff==0)&(x!=0)).sum())
                    else:total['delta_deflate']+=size
    return op,reason
runtime.hierarchical=watch
sys.argv[3:]=["both","0",str(d),tag,"1","compressed"]
run.entry(key,'both',0,d,tag,1)
(d/'survey.json').write_text(json.dumps(dict(total)))
