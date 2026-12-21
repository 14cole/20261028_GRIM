"""Run model.py cells repeatedly, each in a fresh interpreter with an outer timeout. batch.py OUT REPEATS CELL...   CELL = 'pipe burst text strategy event'"""
import sys, subprocess, json, os
from concurrent.futures import ThreadPoolExecutor
out, reps, cells = sys.argv[1], int(sys.argv[2]), sys.argv[3:]; here = os.path.dirname(os.path.abspath(__file__))
def one(job):
    cell, r = job
    try:
        p = subprocess.run([sys.executable, '-B', here+'/model.py', *cell.split()], capture_output=True, text=True, timeout=40)
        d = json.loads(p.stdout) if p.stdout.strip() else dict(crash=p.stderr[-300:])
    except subprocess.TimeoutExpired: d = dict(outer_timeout=True)
    d.update(cell=cell, rep=r); return d
with ThreadPoolExecutor(3) as ex, open(out, 'a') as f:
    for d in ex.map(one, [(c, r) for r in range(reps) for c in cells]): f.write(json.dumps(d)+'\n'); f.flush()
