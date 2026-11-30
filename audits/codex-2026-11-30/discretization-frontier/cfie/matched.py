"""Counterbalance the complete research and shipping jobs with one external memory sampler."""
import argparse,json,os,psutil,subprocess,sys,time
from pathlib import Path
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('--cpu',type=int);p.add_argument('--out',type=Path,default=root/'matched')
args=p.parse_args();args.out.mkdir(exist_ok=True)
if args.cpu is not None:os.sched_setaffinity(0,{args.cpu})
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
rows=[]
for repeat in (1,2,3):
  for case in ('root','notch','gap') if repeat==1 else ('notch','root'):
    for method in ('stock','pair') if repeat%2 else ('pair','stock'):
      name=f'{case}-{method}-{repeat}';out=args.out/name;out.mkdir(exist_ok=True)
      if method=='pair': cmd=['pair.py','--case',case,'--out',str(out)]
      elif case=='root':cmd=['ship.py',str(args.checkout),'square-core','--out',str(out)]
      else:cmd=['withheld.py',case,'standard','0','--repo',str(args.checkout),'--out',str(out)]
      start=time.monotonic();peak=0;ns=0
      with (out/'driver.log').open('w') as f:
        proc=subprocess.Popen([sys.executable,*cmd],cwd=root,stdout=f,stderr=subprocess.STDOUT,env=env)
        parent=psutil.Process(proc.pid)
        while proc.poll() is None:
          try:family=[parent]+parent.children(recursive=True)
          except psutil.NoSuchProcess:family=[]
          rss=0
          for task in family:
            try:rss+=task.memory_info().rss
            except psutil.NoSuchProcess:pass
          peak=max(peak,rss);ns+=1;time.sleep(.005)
      if proc.returncode:raise RuntimeError(out)
      row=dict(name=name,case=case,method=method,repeat=repeat,total_s=time.monotonic()-start,sum_rss_mib=peak/2**20,samples=ns,cpu=args.cpu)
      print(row,flush=True);rows.append(row)
(args.out/'results.json').write_text(json.dumps(rows,indent=2)+'\n')
