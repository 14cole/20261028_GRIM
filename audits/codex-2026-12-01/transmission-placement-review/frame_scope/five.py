import os
from pathlib import Path
import subprocess
import sys
import time
os.environ.update(COUNT_PAIRS='1',PPW='5',DEPTH='8')
root=Path(__file__).resolve().parent
for mode in ('all','v1'):
    start=time.perf_counter()
    subprocess.run([sys.executable,str(root/'whole_job.py'),mode,'5ppw-'+mode],check=True)
    (root/'results'/('5ppw-'+mode+'.wall')).write_text(str(time.perf_counter()-start)+'\n')
