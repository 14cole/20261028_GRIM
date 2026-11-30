"""Independent sampler for the whole two-pass controller, including the Python parent process."""
from pathlib import Path
import argparse,json,os,subprocess,sys,time
import psutil

root=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--stock',type=Path,help='Compare stock process trees on this GHOST checkout');p.add_argument('--out',type=Path);args=p.parse_args()
if args.out is None:args.out=root/('stock-tree' if args.stock else 'paired-tree')
args.out.mkdir(exist_ok=True,parents=True)
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
rows=[]
for i in (1,2,3):
    for kind in (('root','notch','gap') if i==1 and not args.stock else (('notch','root') if i==2 else ('root','notch'))):
        out=args.out/f'{kind}-{i}';out.mkdir(parents=True,exist_ok=True)
        command=['pair.py','--case',kind,'--out',str(out)]
        if args.stock:
            command=(['ship.py',str(args.stock),'square-core','--out',str(out)] if kind=='root'
                     else ['withheld.py','notch','standard','0','--repo',str(args.stock),'--out',str(out)])
        start=time.monotonic()
        with (out/'driver.log').open('w') as f:
            proc=subprocess.Popen([sys.executable,*command],cwd=root,stdout=f,stderr=subprocess.STDOUT,env=env)
            parent=psutil.Process(proc.pid);peak=0;nsamples=0
            while proc.poll() is None:
                try:family=[parent]+parent.children(recursive=True)
                except psutil.NoSuchProcess:family=[]
                rss=0
                for process in family:
                    try:rss+=process.memory_info().rss
                    except psutil.NoSuchProcess:pass
                peak=max(peak,rss);nsamples+=1;time.sleep(.005)
        if proc.returncode:raise RuntimeError(out)
        row=dict(case=kind,repeat=i,full_wall_s=time.monotonic()-start,peak_sum_rss_mib=peak/2**20,samples=nsamples)
        rows.append(row);print(row,flush=True)
(args.out/'peak.json').write_text(json.dumps(rows,indent=2)+'\n')
