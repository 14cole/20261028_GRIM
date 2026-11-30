"""Time fresh single-threaded public jobs and record bounded failures."""
import json,os,subprocess,sys,time
from pathlib import Path
root=Path(__file__).resolve().parent;dest=root/'results';dest.mkdir(exist_ok=True)
env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
for n in [0,12,18,24,36,48,72,96,144,192]:
 for t in ['1e-3','1e-4']:
    token=f'n{n}_{t}'; start=time.monotonic(); peak=0; timeout=False
    cmd=['taskset','-c',os.environ.get('CPU','3'),sys.executable,str(root/'study.py'),sys.argv[1],str(n),t,str(dest)]
    with (dest/(token+'.log')).open('w') as log:
        proc=subprocess.Popen(cmd,env=env,stdout=log,stderr=subprocess.STDOUT)
        while proc.poll() is None:
            try:
                vals=Path(f'/proc/{proc.pid}/status').read_text().splitlines();peak=max([peak]+[int(v.split()[1]) for v in vals if v.startswith(('VmHWM:','VmRSS:'))])
            except (FileNotFoundError,ProcessLookupError):pass
            if time.monotonic()-start>60:
                proc.kill();proc.wait();timeout=True;break
            time.sleep(.05)
    record=dict(wall=time.monotonic()-start,sampled_peak_mib=peak/1024,timeout=timeout,exit_code=proc.returncode)
    (dest/(token+'.host.json')).write_text(json.dumps(record,indent=1)+'\n')
    print(token,record,flush=True)
