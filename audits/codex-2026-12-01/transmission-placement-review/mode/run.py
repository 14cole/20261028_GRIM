from pathlib import Path
import argparse,sys,os,json,time,subprocess
import psutil
p=argparse.ArgumentParser()
p.add_argument('claude',type=Path)
p.add_argument('--cpu',type=int,default=0)
args=p.parse_args()
here=Path(__file__).resolve().parent
raw=args.claude.resolve();sys.path.insert(0,str(raw))
import bodies,multi
geom=multi.geo(*bodies.oblique(),density=20)
(here/'oblique.geo').write_text(geom)
base=json.loads((raw/'results/b/fstar_oblique.json').read_text())['fstar']
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
levels=[(5,4,'flux'),(6,6,'flux'),(6,6,'direct'),(8,8,'flux')]
for q,d,form in levels:
 for tag,f in [('star',base),('near',base*1.001)]:
    dest=here/'results'/f'{tag}-{form}-q{q}d{d}'
    if dest.with_suffix('.host.json').exists():continue
    cmd=[sys.executable,'multitrace.py','oblique.geo',str(f),str(q),str(d),str(dest.relative_to(here))]
    if form=='direct':cmd.append('--direct')
    start=time.perf_counter();peak=0;why=''
    with dest.with_suffix('.log').open('w') as log:
       proc=subprocess.Popen(cmd,cwd=here,env=env,stdout=log,stderr=log)
       ps=psutil.Process(proc.pid);ps.cpu_affinity([args.cpu])
       while proc.poll() is None:
           try:rss=sum(p.memory_info().rss for p in [ps,*ps.children(recursive=True)])
           except psutil.Error:continue
           peak=max(peak,rss)
           if rss>2*1024**3:why='2 GiB per process tree guard';proc.kill();break
           time.sleep(.025)
       code=proc.wait()
    rec=dict(wall=time.perf_counter()-start,peak_MiB=peak/2**20,code=code,reason=why,cpu=args.cpu,command=cmd[1:])
    dest.with_suffix('.host.json').write_text(json.dumps(rec,indent=2)+'\n')
    print(tag,form,q,d,rec['code'],round(rec['wall'],2),round(rec['peak_MiB'],1),flush=True)
