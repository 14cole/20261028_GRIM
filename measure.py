"""G2D-0044 matched runs. Reuse all-column audits only on equal work and output."""
from pathlib import Path
import os,sys,json,subprocess,time,hashlib
from run import ROOT,emit
from score import load
import one
LANES=[['notch10','ramp'],['magnet10','notch'],['lip','backed','prism','loose','insert','islands','p2']]
PIN=Path(os.environ['L'])
def work(r):
    return hashlib.sha256(json.dumps({k:r[k] for k in
        'n mesh scene fields backend GHz cap degree seeds rhs precision condition factors angle retries quality warnings'.split()},sort_keys=True).encode()).hexdigest()

def child(key,arm,rep):
    root=ROOT/arm
    ans=one.perform(root,key,'base','time',rep,root)
    from ghost_backend.twod.assembly.native import far
    p=Path(far._dll()._name)
    assert p.resolve().is_relative_to(root.resolve())
    sha=hashlib.sha256(p.read_bytes()).hexdigest()
    return dict(key=key,arm=arm,rep=rep,sha=sha,digest=work(ans),fields=ans['fields'],n=ans['n'],
        rss=ans['peak'],elapsed=ans['seconds'],operators=ans['stages']['operators'],backend=ans['backend'],
        assembly=ans['stages'].get('hmatrix_assembly',ans['stages']['operators']),
        factor=ans['stages']['factorization'],condition=ans['condition'],gates=ans['quality'])

def prior():
    return {(r['case'],r['rep']):work(r) for r in load(sorted(PIN.glob('main*.gz'))+[PIN/'controls0.gz']) if r['arm']=='base'}

def run(i):
    refs=prior()
    with open('timing%d.gz'%i,'xb') as f:
        for j,key in enumerate(LANES[i]):
            for rep in range(3):
                for arm in (['base','trial'] if (rep+j+i)%2==0 else ['trial','base']):
                    t=time.perf_counter()
                    p=subprocess.run([sys.executable,'-B',__file__,key,arm,str(rep)],text=True,capture_output=True)
                    cold=time.perf_counter()-t
                    if p.returncode:
                        print(key,p.stderr[-650:],flush=True)
                        emit(f,dict(key=key,arm=arm,rep=rep,failed=p.returncode))
                        raise RuntimeError('measurement failed')
                    r=json.loads(p.stdout)
                    r.update(cold=cold,affinity=list(os.sched_getaffinity(0)),matches=r['digest']==refs[key,rep])
                    emit(f,r)
                    print(key,arm,rep,round(r['elapsed'],2),r['matches'],flush=True)
                    assert r['matches'] and r['gates']

if __name__=='__main__':
    if len(sys.argv)==2:run(int(sys.argv[1]))
    else:print(json.dumps(child(sys.argv[1],sys.argv[2],int(sys.argv[3])),allow_nan=False))
