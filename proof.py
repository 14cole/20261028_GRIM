"""Control comparisons independent of the solver timings. Linux research only."""
from pathlib import Path
import os, sys, json, tempfile
from audit import compare
from run import child,emit,lane
GROUPS=[
 ['p2','legacy','notchDense','ramp','backed','loose','notch'],
 ['magnet10rich','prism','insert'],
 ['notch10rich','lip','islands'],
 ['fin9'],
 ['shield15']
]
def check(k,i,cpu):
    with tempfile.TemporaryDirectory() as where:
        tmp=Path(where)
        cap=12.8 if k=='shield15' else 7. if i in (1,2,3) else 4.0
        os.environ['AUDIT_CAP']=str(cap)
        os.environ['AUDIT_THREADS']='4' if k=='shield15' else '1'
        # When controlled arms are bit-identical, only the candidate at the
        # largest sizes needs to be captured again for full-row checks.
        arms=['trial','ref'] if k.endswith('rich') or k in ('shield15','fin9') else ['base','trial','ref']
        results={arm:child(k,arm,0,cpu if arm!='ref' or i!=4 else '0-3',tmp,'audit') for arm in arms}
        if not results['ref'].get('error'):compare(tmp,results)
        return dict(case=k,audit=results,ref_cap=cap,ref_threads=int(os.environ['AUDIT_THREADS']))
if __name__=='__main__':
    i=int(sys.argv[1])
    if i==0:lane((0,['p2','legacy','notchDense'],'controls'))
    with open('audit%d.gz'%i,'xb') as out:
        for key in GROUPS[i]:
            emit(out,check(key,i,sorted(os.sched_getaffinity(0))[i%4]))
