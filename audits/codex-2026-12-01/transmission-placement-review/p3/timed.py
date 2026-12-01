"""Measure the full child process lifetime including .npz export."""
import subprocess,json,sys,time
from pathlib import Path
start=time.monotonic()
ret=subprocess.call([sys.executable,*sys.argv[2:]])
Path(sys.argv[1]+'.host.json').write_text(json.dumps(dict(seconds=time.monotonic()-start,exit=ret))+'\n')
raise SystemExit(ret)
