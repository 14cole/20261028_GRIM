"""Repeat the four pairs that began during the last boundary-reference job."""
import os,sys,subprocess,time
from pathlib import Path
from shapes import CASES
lane=int(sys.argv[1])
assert 0<=lane<4
os.sched_setaffinity(0,{lane})
key=CASES[lane]
for i in range(2):
    arm=('base','radial')[(i+lane)%2]
    tag='timeauto3'+arm
    out=Path('work/run')/key/(tag+'.json')
    assert not out.exists()
    start=time.perf_counter()
    subprocess.run([sys.executable,'-B','run.py',key,'auto',arm,tag],check=True)
    out.with_suffix('.wall').write_text(str(time.perf_counter()-start))
