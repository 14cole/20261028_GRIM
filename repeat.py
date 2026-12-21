"""Different CPU lane. Repeat the inactive path and the smallest observed effect on a completed P1 case."""
import os,sys,time,json,subprocess
from pathlib import Path
from measure import prior,emit
if __name__=='__main__':
    refs=prior()
    more=os.environ.get('CONFIRM','')
    assert more in ('','ramp','insert')
    with open(('repeat-'+more if more else 'repeat')+'.gz','xb') as out:
        for index,key in enumerate((more,) if more else ('p2','islands')):
            for run in range(4):
                rep=run%3
                for arm in (['base','trial'] if (run+index)%2==0 else ['trial','base']):
                    start=time.perf_counter()
                    r=json.loads(subprocess.check_output([sys.executable,'-B',str(Path(__file__).with_name('fixed.py')),
                                                         key,arm,str(rep)],text=True))
                    r.update(confirmation=run,cold=time.perf_counter()-start,affinity=list(os.sched_getaffinity(0)),
                             matches=r['digest']==refs[key,rep])
                    emit(out,r)
                    print(key,arm,run,round(r['elapsed'],3),r['matches'],flush=True)
                    assert r['matches'] and r['gates']
