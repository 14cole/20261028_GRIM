"""Record the time and Linux process peak for one optional large controlled replay."""
import json,os,subprocess,sys,time
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
cmd=sys.argv[2:];start=time.monotonic();p=subprocess.Popen(cmd);peak=0;reason='finished';price=float(os.environ.get('REPLAY_LIMIT','140'))
while p.poll() is None:
 try:
  vals=Path(f'/proc/{p.pid}/status').read_text().splitlines();peak=max(peak,max((int(q.split()[1]) for q in vals if q.startswith('VmHWM:')),default=0))
 except FileNotFoundError:pass
 if time.monotonic()-start>price or peak>4*1024**2:
  reason='elapsed' if time.monotonic()-start>price else '4 GiB';p.kill();p.wait();break
 time.sleep(.05)
(out/'bounded.json').write_text(json.dumps(dict(status=reason,exit=p.returncode,elapsed_s=time.monotonic()-start,peak_mib=peak/1024,elapsed_limit=price),indent=2))
