"""Run sequentially on a quiet host after all non-timed work has finished."""
from runner38 import *

def series():
    arms={'base':(328,1,'sample','base'),'mean':(328,1,'mean','base'),
          'flip':(328,1,'sample','core'),'joint':(328,1,'mean','core'),
          'double':(656,1,'sample','base'),'joint2':(656,1,'mean','core'),
          'jointP2':(328,2,'mean','core')}
    for labels in [list(arms)[:4],list(arms)[4:]]:
        for trial in range(len(labels)):
            for name in labels[trial:]+labels[:trial]:
                n,p,v,s=arms[name]
                r,x=run(dict(family='skew',core=400,n=n,p=p,variant=v,form=s))
                print(name,trial,round(r['wall'],3),round(r['rss']),flush=True)
                yield dict(r,name=name,trial=trial)
if __name__=='__main__':stream(sys.argv[1],series())
