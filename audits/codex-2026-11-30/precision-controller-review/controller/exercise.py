"""Charge full wall time and peak memory to every attempt in a fresh process."""
import argparse,json,os,sys,subprocess,time
from pathlib import Path
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('baseline',type=Path);p.add_argument('candidate',type=Path);p.add_argument('--cpu',type=int,default=0);p.add_argument('--only');a=p.parse_args()
jobs=[]
for k in range(3):
    modes=['shipping','research','shipping-off'] if k%2==0 else ['research','shipping-off','shipping']
    for mode in modes:
        jobs.append((f'{mode}-{k}',mode,'kite-n33',[]))
for mode,extra in [('single',[]),('compressed',['--backend','compressed']),('bistatic',[]),('invalid',[]),('specified',[]),('direct-p2',[]),('direct-p3',[]),('quality',['--condition-limit','1.5']),('reject',['--target','1e-9']),('multi',['--second-frequency','3.1'])]:
    jobs.append((mode,mode,'kite-n33',extra))
for ident,mode,fixture,extra in jobs:
    if a.only is not None and ident!=a.only: continue
    tree=a.baseline if mode=='shipping' else a.candidate
    callmode='shipping' if mode=='shipping-off' else 'research' if mode in ('compressed','quality','reject','multi') else mode
    dest=root/'runs'/ident; dest.mkdir(exist_ok=True,parents=True)
    cmd=[sys.executable,str(root/'smoke.py'),str(tree.resolve()),str(root/'inputs'/(fixture+'.geo')),str(dest),'--mode',callmode,'--target','1e-4',*extra]
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    start=time.monotonic();peak=0;limit=90; timeout=False
    with (dest/'stdout.log').open('w') as out:
        proc=subprocess.Popen(['taskset','-c',str(a.cpu),*cmd],env=env,stdout=out,stderr=subprocess.STDOUT)
        while proc.poll() is None:
            try:
                for line in Path(f'/proc/{proc.pid}/status').read_text().splitlines():
                    if line.startswith(('VmHWM:','VmRSS:')): peak=max(peak,int(line.split()[1]))
            except (FileNotFoundError,ProcessLookupError): pass
            if time.monotonic()-start>limit:
                proc.kill();proc.wait();timeout=True;break
            time.sleep(.04)
    host=dict(wall=time.monotonic()-start,peak_mib=peak/1024,exit=proc.returncode,timeout=timeout)
    (dest/'host.json').write_text(json.dumps(host,indent=1)+'\n')
    data=json.loads((dest/'record.json').read_text()) if (dest/'record.json').exists() else {}
    print(ident,host['exit'],data.get('passed'),round(host['wall'],3),str(data.get('reason',''))[:95],flush=True)
