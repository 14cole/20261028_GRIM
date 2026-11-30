"""Capture the unqualified coarse GHOST reference as a refusal with data."""
import json,os,resource,subprocess,sys,time
from pathlib import Path
here=Path(__file__).resolve().parent;start=time.monotonic();p=subprocess.run(['taskset','-c',os.getenv('CPU','2'),sys.executable,str(here/'ref.py'),sys.argv[1],'outer7','gal','14','8','3'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);msg=p.stdout.strip().splitlines()[-1];assert p.returncode and 'under-resolves' in msg
(here/'references/outer7_gross_floor_refusal.json').write_text(json.dumps(dict(returncode=p.returncode,reason=msg,wall_s=time.monotonic()-start,child_peak_rss_mib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024),indent=2)+'\n')
