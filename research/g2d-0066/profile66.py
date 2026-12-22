"""Isolated lifetime observation. No solver timing claims from diagnostic runs."""
from pathlib import Path
import sys,json,resource,numpy as np
sys.path.insert(0,'base')
import run
from ghost_backend.compressed import runtime,hmatrix as h,nested,hmatrix_factor as hf
mode,key,d=sys.argv[3],sys.argv[2],Path(sys.argv[4])
d.mkdir(exist_ok=True,parents=True)
sys.argv[3:]=['both','0',str(d),'time'+mode,'1','compressed']
def rss():
    return int(Path('/proc/self/statm').read_text().split()[1])/256
log=[]
def snap(stage,**kw):
    log.append(dict(stage=stage,peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,rss=rss(),**kw))
def hook(obj,name):
    prior=getattr(obj,name)
    def watch(*a,**kw):
        snap(name+' start')
        result=prior(*a,**kw)
        snap(name+' end')
        return result
    setattr(obj,name,watch)
for owner,names in [(nested,['fill']),(h,['_assemble']),(hf.HMatrixFactor,['_build','_condition','solve','verify_release'])]:
    for n in names:hook(owner,n)
old=runtime.hierarchical
def measure(oracle,*a,**kw):
    if mode=='solo' and getattr(oracle,'oracles',None):
        return None,'scratch sequential'
    op,reason=old(oracle,*a,**kw)
    if op is not None:
        for v in (op if isinstance(op,(list,tuple)) else [op]):
            near=sum(b.u.nbytes for b in v.near)
            z=sum(b.u.size-np.count_nonzero(b.u) for b in v.near)
            snap('storage',kind=v.oracle.kind if hasattr(v.oracle,'kind') else 'regional',near=near,zeros=z*16,
                 far=sum(b.nbytes for b in v.far+v.dense_far),samples=v.sample_values.nbytes,total=v.bytes)
    else:snap('rejection',reason=reason)
    return op,reason
runtime.hierarchical=measure
snap('entry')
try:run.entry(key,'both',0,d,'time'+mode,1)
finally:(d/(mode+'.json')).write_text(json.dumps(log,indent=1,default=int)+'\n')
