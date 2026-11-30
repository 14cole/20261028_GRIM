"""Run each case in its own process; option --end limits number of table rows."""
import argparse,json,os,subprocess,sys,time
from pathlib import Path
root=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('checkout');p.add_argument('--cpu',type=int,default=4);p.add_argument('--start',type=int,default=0);p.add_argument('--end',type=int,default=172);p.add_argument('--limit',type=float,default=180);a=p.parse_args();env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1');cases=json.loads((root/'cases.json').read_text())[a.start:a.end]
for c in cases:
    stem=root/'results'/c['key'];report=Path(str(stem)+'.host.json')
    if report.exists():continue
    start=time.monotonic();peak=0;timed_out=False
    with Path(str(stem)+'.log').open('w') as log:
        proc=subprocess.Popen(['taskset','-c',str(a.cpu),sys.executable,str(root/'run_case.py'),a.checkout,c['key']],env=env,stdout=log,stderr=subprocess.STDOUT)
        while proc.poll() is None:
            try:
                vals=Path(f'/proc/{proc.pid}/status').read_text().splitlines();peak=max([peak]+[int(v.split()[1]) for v in vals if v.startswith(('VmHWM:','VmRSS:'))])
            except (FileNotFoundError,ProcessLookupError):pass
            if time.monotonic()-start>a.limit:proc.kill();proc.wait();timed_out=True;break
            time.sleep(.08)
    report.write_text(json.dumps(dict(wall=time.monotonic()-start,sampled_peak_mib=peak/1024,exit_code=proc.returncode,timeout=timed_out,limit=a.limit),indent=1)+'\n');print(c['key'],round(time.monotonic()-start,2),flush=True)
