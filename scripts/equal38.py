"""Equal-size timing after discovering the high-contrast HH exception."""
from runner38 import *

def timed():
    for p in (1,2,2,1):
        n=1312//p
        r,x=run(dict(family='skew',n=n,p=p,variant='mean',form='core',core=800))
        print(p,round(r['wall'],3),round(r['rss']),flush=True)
        yield dict(r,name='stressP'+str(p))
if __name__=='__main__':stream(sys.argv[1],timed())
