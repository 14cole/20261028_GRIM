"""Fresh-process runs with bounded time, process wall clock and RSS for every attempt."""
import argparse
import itertools
import json
import os
from pathlib import Path
import subprocess
import sys
import time

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('checkout',type=Path); p.add_argument('--cpu',type=int,default=3); p.add_argument('--limit',type=float,default=28.); p.add_argument('--density-sweep',action='store_true'); a=p.parse_args()
root=Path(__file__).resolve().parent; out=root/('density' if a.density_sweep else 'runs'); out.mkdir(exist_ok=True)
if a.density_sweep:
    jobs = itertools.product(['original'],[4,15],['1e-3','1e-4'],[5,8,10,12,16,20,28])
else:
    jobs = itertools.product(['original','eight','L4','L2','L8'],[4,15],['1e-3','1e-4','standard'],[None])
for name,ghz,target,ppw in jobs:
    stem=out/f'{ghz}-{name}-{target}'
    if ppw is not None: stem=out/(stem.name+f'-w{ppw}')
    if stem.with_suffix('.host.json').exists(): continue
    env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    cmd=['taskset','-c',str(a.cpu),sys.executable,str(root/'run_case.py'),str(a.checkout.resolve()),name,str(ghz),target,str(out)]
    if ppw is not None: cmd.extend(['--ppw',str(ppw)])
    ts=time.monotonic(); peak=0; timeout=False
    with stem.with_suffix('.log').open('w') as log:
        proc=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT)
        while proc.poll() is None:
            try:
                info=Path(f'/proc/{proc.pid}/status').read_text().splitlines()
                rss=[int(line.split()[1]) for line in info if line.startswith(('VmHWM:','VmRSS:'))]; peak=max([peak]+rss)
            except (FileNotFoundError,ProcessLookupError): pass
            if time.monotonic()-ts>a.limit:
                proc.kill(); proc.wait(); timeout=True; break
            time.sleep(.08)
    result=dict(parent_wall=time.monotonic()-ts,sampled_peak_mib=peak/1024,exit_code=proc.returncode,timed_out=timeout,budget_s=a.limit,cpu=a.cpu)
    stem.with_suffix('.host.json').write_text(json.dumps(result,indent=1)+'\n')
    print(stem.name,result,flush=True)
