"""Launch actual complete production-controller jobs in fresh processes, saving all decisions."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
from score import classify
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('baseline',type=Path);p.add_argument('controller',type=Path);p.add_argument('--cpu',type=int,default=1);p.add_argument('--route',choices=['stock','research'],required=True);p.add_argument('--margin',type=float,default=1.);p.add_argument('--smooth-only',action='store_true');a=p.parse_args()
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1'); dest=root/'results';dest.mkdir(exist_ok=True)
for shape in (['smooth'] if a.smooth_only else ['circle','pear']):
 for n in ([0] if a.smooth_only else [0,-6,-10,-16,-24]):
  for t in [1e-3,1e-4]:
    key=f'{a.route}-{shape}-n{n}-t{t:g}-g{a.margin:g}-m1';base=dest/key;host=dest/(key+'.host.json'); outcome=dest/(key+'.json')
    if host.is_file() and outcome.is_file():continue
    command=['taskset','-c',str(a.cpu),sys.executable,str(root/'native.py'),str((a.baseline if a.route=='stock' else a.controller).resolve()),shape,a.route,str(n),str(t),'--margin',str(a.margin)]; start=time.monotonic();peak=0;timed=False
    with (dest/(key+'.log')).open('w') as log:
        proc=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,env=env)
        while proc.poll() is None:
            try:
                info=Path(f'/proc/{proc.pid}/status').read_text().splitlines();peak=max([peak]+[int(x.split()[1]) for x in info if x.startswith(('VmHWM:','VmRSS:'))]);
            except (FileNotFoundError,ProcessLookupError):pass
            if time.monotonic()-start>90:
                timed=True;proc.kill();proc.wait();break
            time.sleep(.07)
    host.write_text(json.dumps(dict(complete_wall_s=time.monotonic()-start,sampled_peak_mib=peak/1024,exit=proc.returncode,timeout=timed),indent=1)+'\n')
    if proc.returncode or not outcome.is_file(): print(key,'process failure',flush=True);continue
    record=classify(json.loads(outcome.read_text()));print(key,record['degree'],record['status'],record.get('errors'),flush=True)
    if a.route=='research' and record['status']=='wrong':
        (root/'STOP.json').write_text(json.dumps(record,indent=1)+'\n');raise SystemExit('Observed wrong research publication. Stop promotion and notify study lead.')
