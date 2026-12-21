"""Linux, one physical core per lane. Reserve separate memory for independent controls."""
import gzip,json,os,sys,time,tempfile,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from cases import SPECS

HERE=Path(__file__).resolve().parent
ROOT=Path(os.environ['R']).resolve()
MAIN=[['shield15'],['magnet10','prism','insert'],['notch10','lip','islands'],['fin9','notch','ramp','backed','loose']]
EXTRA=[['notch9','notch9cap'],['p2','legacy']]
def child(case,arm,rep,cpu,tmp,mode='time'):
    code='legacy' if case=='legacy' and arm=='trial' else 'trial' if arm=='trial' else 'base'
    env={k:v for k,v in os.environ.items() if not k.startswith('GHOST_')}
    env.update(GHOST_2D_MIRROR_LU='0',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1')
    cmd=['taskset','-c',str(cpu),sys.executable,'-B',str(HERE/'one.py'),str(ROOT/code),case,arm,mode,str(rep),str(tmp)]
    start=time.monotonic()
    proc=subprocess.run(cmd,stdout=subprocess.PIPE,env=env,text=True)
    cold=time.monotonic()-start
    result=json.loads(proc.stdout) if proc.returncode==0 else dict(error='Process',status=proc.returncode)
    result.update(case=case,arm=arm,rep=rep,cold=cold,cpu=cpu)
    print(time.strftime('%H:%M:%S',time.gmtime()),case,arm,rep,round(cold,2),result.get('n'),result.get('backend'),result.get('calls'),result.get('error'),str(result.get('message',''))[:140],flush=True)
    return result
def emit(file,entry):
    file.write(gzip.compress(json.dumps(entry,allow_nan=False,separators=(',',':')).encode()+b'\n',mtime=0))
    file.flush()
def lane(job):
    i,group,prefix=job
    cpu=sorted(os.sched_getaffinity(0))[i]
    with open(prefix+str(i)+'.gz','xb') as out:
        for k,c in enumerate(group):
            for r in range(3):
                pair=[]
                for arm in (('base','trial') if (i+k+r)%2==0 else ('trial','base')):
                    with tempfile.TemporaryDirectory() as tmp:
                        row=child(c,arm,r,cpu,tmp)
                    emit(out,row)
                    pair.append(row)
                if any('error' in m for m in pair):break
if __name__=='__main__':
    plan={'main':MAIN,'extra':EXTRA}[sys.argv[1]]
    with ThreadPoolExecutor(max_workers=len(plan)) as pool:
        list(pool.map(lane,[(i,g,sys.argv[1]) for i,g in enumerate(plan)]))
