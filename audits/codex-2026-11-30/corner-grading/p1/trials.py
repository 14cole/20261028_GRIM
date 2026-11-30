"""Run bounded fresh processes. Write parent-clock and RSS even on process termination."""
import argparse,json,os,signal,subprocess,sys,time
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('checkout',type=Path);p.add_argument('candidate',type=Path);p.add_argument('group',choices=['full','controls']);a=p.parse_args()
folder=Path(__file__).resolve().parent; results=folder/'results'; fixtures=folder/'fixtures'
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
if a.group=='full':
    jobs=[('own.17',2.5,1,'main',8),('wedge-2.5-0.17',2.5,1,'main',8),('wedge-15-0.17',15,1,'main',8),
          ('notch-primitive-n0',2.5,1,'main',8),('notch-primitive-n2',2.5,1,'main',8)]
    for nm,f in [('own.17',2.5),('wedge-2.5-0.17',2.5),('wedge-15-0.17',15)]:
        jobs += [(nm,f,p,'main',90) for p in (2,3)]
    for nm,f in [('own.17',2.5),('wedge-2.5-0.17',2.5),('wedge-15-0.17',15),('notch-primitive-n0',2.5),('notch-primitive-n2',2.5)]:
        jobs += [(nm,f,1,'fixed',90)]
else:
    jobs=[]
    for nm in ['own-uniform','own.16','own.18','wedge-2.5-0.5','notch-grid','offset-notch-n0']:
        jobs += [(nm,2.5,1,'main',8),(nm,2.5,1,'fixed',55)]
    jobs += [('own-uniform',2.5,3,'main',90),('notch-ref',2.5,3,'main',90)]
for name,freq,order,version,limit in jobs:
    geo=fixtures/(name+'.geo'); stem=f'{name}-p{order}-{version}'.replace('.', '_'); tail=results/(stem+'.host.json')
    if tail.exists():continue
    out=results/stem
    cmd=['taskset','-c','0',sys.executable,str(folder/'run.py'),str(a.checkout if version=='main' else a.candidate),str(geo),str(freq),str(order),str(out),'--limit',str(limit*3),'--dump',str(max(3.,limit/2))]
    st=time.perf_counter()
    with (results/(stem+'.log')).open('w') as logfile:
        proc=subprocess.Popen(cmd,env=env,stdout=logfile,stderr=logfile,start_new_session=True)
        peak=0;timed=False
        while proc.poll() is None:
            try:
                stat=(Path('/proc')/str(proc.pid)/'status').read_text()
                peak=max(peak,next((int(s.split()[1])/1024 for s in stat.splitlines() if s.startswith('VmRSS:')),0))
            except (OSError,StopIteration):pass
            if time.perf_counter()-st>=limit:
                timed=True;os.killpg(proc.pid,signal.SIGKILL);break
            time.sleep(.03)
        proc.wait()
    result=dict(file=name,frequency=freq,order=order,version=version,limit=limit,parent_wall=time.perf_counter()-st,peak_sampled_mib=peak,returncode=proc.returncode,timeout=timed)
    tail.write_text(json.dumps(result,indent=2)+'\n');print(stem,result['parent_wall'],peak,timed,flush=True)
