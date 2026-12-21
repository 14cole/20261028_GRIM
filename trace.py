"""Separate full solver replay. Validate actual panel outputs and count usable work."""
import ctypes as ct,json,sys
from micro import *
from measure import prior,work
import one
def probe(case):
    counted=load('count')
    fn=counted.count_at
    fn.restype=ct.c_uint64
    read=lambda:[int(fn(i)) for i in range(5)]
    assert not any(read())
    wrapper=far.far_block
    stats=dict(calls=0,bytes=0)
    def verify(*args,**kwargs):
        use(dll)
        a=wrapper(*args,**kwargs)
        use(counted)
        b=wrapper(*args,**kwargs)
        use(dll)
        assert key(a)==key(b)
        stats['calls']+=1
        if a is not None:stats['bytes']+=sum(v.nbytes for v in a if v is not None)
        return b
    far.far_block=verify
    r=one.perform(root,case,'base','time',0,root)
    assert work(r)==prior()[case,0]
    p,w,tried,taken,points=read()
    assert p and 0<=taken<=tried<=p and points<=w
    return dict(case=case,pairs=p,points=w,eligible=tried,vector_pairs=taken,vector_points=points,
                digest=work(r),**stats)
if __name__=='__main__':
    print(json.dumps(probe(sys.argv[1])))
