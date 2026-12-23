"""Count native acceptance at the call boundary. For profiling only."""
import sys,runpy,time,collections,json
from pathlib import Path
sys.path[:0]=[sys.argv[1],'challenge']
from ghost_backend.twod import polynomial_quadrature as pq
from ghost_backend.compressed import nested as ne
c=collections.defaultdict(lambda:[0,0,0.])
def observe(ns,name,tag):
    fn=getattr(ns,name)
    def f(*x,**kw):
        t=time.perf_counter()
        r=fn(*x,**kw)
        a=c[tag];a[0]+=1;a[1]+=int(r is not None);a[2]+=time.perf_counter()-t
        return r
    setattr(ns,name,f)
if sys.argv[1]!='stock':
    from ghost_backend.twod.assembly.native import construction
    for k in ['moments','recurrence','shared']:observe(construction,k,'c_'+k)
observe(pq,'_evaluate_chunk','panels')
observe(ne,'regular','regular')
observe(ne.Waves,'moments','waves')
observe(ne.Basis,'make','basis')
runpy.run_path('q/drive.py',run_name='__main__')
print(json.dumps(c))
