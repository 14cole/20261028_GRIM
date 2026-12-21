"""Repeat matched comparisons on corrected safe.so. All raw timings remain separate."""
import ctypes as ct,subprocess,sys,os,json,time
from pathlib import Path
from measure import child,ROOT,emit,prior
# Each block stays on one CPU for all pairs. A case is never moved mid-pair.
LANES=[['magnet10','lip'],['notch10','backed','ramp'],['insert','p2'],['islands','loose','notch','prism']]
def one_case(key,arm,rep,observe=False):
    r=child(key,arm,rep)
    if observe:
        from ghost_backend.twod.assembly.native import far
        fn=far._dll().count_at
        fn.restype=ct.c_uint64
        r['counts']=[fn(i) for i in range(5)]
    return r

def lane(i):
    refs=prior()
    with open('fixed%d.gz'%i,'xb') as out:
        for j,key in enumerate(LANES[i]):
            for rep in range(3):
                for arm in (['base','trial'] if (i+j+rep)%2 else ['trial','base']):
                    t=time.perf_counter()
                    p=subprocess.run([sys.executable,'-B',__file__,key,arm,str(rep)],text=True,capture_output=True)
                    cold=time.perf_counter()-t
                    if p.returncode:
                        print(p.stderr[-500:],flush=True)
                        emit(out,dict(key=key,arm=arm,rep=rep,failed=p.returncode))
                        raise RuntimeError('child exited')
                    r=json.loads(p.stdout)
                    r.update(cold=cold,affinity=list(os.sched_getaffinity(0)),matches=r['digest']==refs[key,rep])
                    emit(out,r)
                    print(key,arm,rep,round(r['elapsed'],2),r['matches'],flush=True)
                    assert r['matches'] and r['gates']
if __name__=='__main__':
    if len(sys.argv)==2:lane(int(sys.argv[1]))
    else:print(json.dumps(one_case(sys.argv[1],sys.argv[2],int(sys.argv[3]),sys.argv[2]=='observe')))
