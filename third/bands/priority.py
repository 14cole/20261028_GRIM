"""Interleave high-value cases and controls to keep both probes covered on slow hosts."""
from jobs import *
def priorities():
    # Include all planned screen points eventually. Axial incidence first.
    for d in DELTAS[:3]:yield dict(family='rank',x=2.,delta=d)
    for nn in [8,9,6,12]:yield dict(family='band',x=CTM*1.001,nodes=nn)
    for d in DELTAS[:3]:yield dict(family='rank',x=2.,delta=d,cert=True)
    for nn in [8,9]:yield dict(family='band',x=CTM*1.001,nodes=nn,cert=True)
    for o in [dict(same=True),dict(unit='inches'),dict(facets=2),dict(n=2)]:
        yield dict(family='band',x=CTM*1.001,nodes=8,**o)
    for o in [dict(swap=True,unit='inches'),dict(split=True),dict(facets=2),dict(loss=True)]:
        for d in DELTAS[:3]:yield dict(family='rank',x=2.,delta=d,**o)
    for d in DELTAS[:3]:yield dict(family='part',x=2.,delta=d)
    for nn in [8,9]:yield dict(family='band',x=CTE*1.001,nodes=nn)
    for k in [1.2,2.74,4.5]:
        for d in DELTAS[:3]:yield dict(family='rank',x=k,delta=d)
    yield from screens()
if __name__=='__main__':workflow('screen.jsonl',priorities())
