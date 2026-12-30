"""Fresh processes, serial. Include all failed attempts in time to answer."""
import os,sys,json,time,subprocess,resource
from pathlib import Path
root=Path(__file__).resolve().parent
out=root/'cost'
out.mkdir(exist_ok=True)
cases=json.loads((root/'cases.json').read_text())
jobs=[('A',2.95),('A',2.97),('A',2.975),('A',3),('B',1),('B',1.93),('C',2.5),('D',3),('E',3),('F',10)]
jobs=[(t,f,5) for t,f in jobs]+[('A',3,.5)]
second=[(t,f,5) for t,c in cases.items() for f in c[-1] if (t,f,5) not in jobs]
def key(t,f,step,mode):return f'{t}_{f:g}_{step:g}_{mode}'
def worker(t,f,step,mode):
    from pair import execute,cases
    from lips import lips
    cases.update(json.loads((root/'holdout.json').read_text()))
    path='cost/'+mode
    attempts=[]
    start=time.perf_counter()
    cpu=time.process_time()
    retries=mode=='graded' or mode=='refined'
    for cap in ([8,4,2,1] if retries else [8]):
        if mode=='graded':m=lips(t,f,32,cap=cap,step=step,directory=path)
        else:m=execute(t,f,'base' if mode=='base' else 'match',cap=cap,step=step,directory=path)
        attempts.append(cap)
        if m.get('match',{}).get('signal_check') or m.get('fill',{}).get('factor')==1:break
    label='base' if mode=='base' else 'match'
    report=dict(tag=t,f=f,step=step,mode=mode,caps=attempts,
        seconds=time.perf_counter()-start,process_s=time.process_time()-cpu,
        peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
        status=m['status'],ok=m.get(label,{}).get('signal_check'),
        fill=m.get('fill',{}).get('panels'),intact=m.get(label,{}).get('panels'))
    (out/(key(t,f,step,mode)+'.json')).write_text(json.dumps(report,indent=2))
def timed(items):
    for t,f,step in items:
        modes=['base','graded','replay']
        if (t,f,step)==('A',3,5):modes+=['refined']
        for mode in modes:
            path=out/(key(t,f,step,mode)+'.json')
            if path.exists() and 'wall_s' in json.loads(path.read_text()):continue
            start=time.perf_counter()
            subprocess.run([sys.executable,__file__,'worker',t,str(f),str(step),mode],check=True)
            elapsed=time.perf_counter()-start
            r=json.loads(path.read_text());r['wall_s']=elapsed
            path.write_text(json.dumps(r,indent=2)+'\n')
            print('WALL',path.stem,round(elapsed,3),round(r['process_s'],3),r['status'],r['ok'],flush=True)
if __name__=='__main__':
    if sys.argv[1:2]==['worker']:worker(sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),sys.argv[5])
    elif sys.argv[1:]==['more']:timed(second)
    else:timed(jobs)
