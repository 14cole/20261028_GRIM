"""Adverse control discovered in the parameter survey, not a blind validation."""
from runner38 import *
from smooth38 import evaluate

def stress(label):
    n,p,v,s=label
    return run(dict(family='skew',core=800,n=n,p=p,variant=v,form=s))

def trials():
    old=evaluate('skew',384,1.48,800)[0]
    y,check=evaluate('skew',512,1.48,800,check=True)
    yield dict(reference=metric(y,old),flux=check)
    tests=[(656,1,'sample','base'),(656,1,'mean','core'),(328,2,'sample','base'),
           (328,2,'mean','core'),(328,2,'mean','base'),(328,3,'mean','core'),
           (656,2,'mean','core'),(1312,1,'mean','core')]
    for r,x in parallel(tests,2,stress):
        m=metric(x,y)
        print(r['n'],r['p'],r['variant'],r['form'],round(r['condition']),m['rel'],flush=True)
        yield dict(r,vs=m)
if __name__=='__main__':stream(sys.argv[1],trials())
