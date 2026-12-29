"""Replay surviving search variants against the 14 original shared-scale cases."""
from t11extra import *
group='search'
clean=list(readings(group,True))
for idx,(mod,line,name,old,new,owner,attr,target) in enumerate(variants(group)):
    if idx<4:continue
    original=getattr(owner,attr)
    try:
        setattr(owner,attr,target)
        dirty=list(readings(group,True))
        checks=[dict(witness=key,reference=ref,before=x,after=y,delta=abs(x-y)) for (key,ref,x),(_,_,y) in zip(clean,dirty)]
        print(json.dumps(dict(group=group,index=idx,name=name,checks=checks)),flush=True)
    finally:setattr(owner,attr,original)
