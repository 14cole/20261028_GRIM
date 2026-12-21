"""Smooth-reference convergence and direct transmission checks."""
import sys
from runner38 import *
from smooth38 import evaluate
from series import backscatter

cases=[('skew',400,1.48),('lobes',9,.72),('ring',17,.87),('ring',400,1.48)]
def run_ref(cfg):
    family,c,f=cfg
    ref=None
    rows=[]
    for n in ((128,192,256,384,512) if family!='ring' else (128,256)):
        x,flux=evaluate(family,n,f,c,check=True)
        item=dict(n=n,flux=flux)
        if ref is not None:item['difference']=metric(x,ref)
        if family=='ring':
            a=backscatter(c,f,48)
            assert np.max(abs(a-backscatter(c,f,64)))<1.e-12
            item['series']=metric(x,np.broadcast_to(a,x.shape))
        rows.append(item)
        ref=x
    print(cfg,rows[-1]['difference']['rel'],flush=True)
    return dict(family=family,core=c,f=f,array=encode(ref),rows=rows)
if __name__=='__main__':
    choice={'circles':cases[2:],'smooth':cases[:2]}[sys.argv[2]]
    stream(sys.argv[1],parallel(choice,2,run_ref))
