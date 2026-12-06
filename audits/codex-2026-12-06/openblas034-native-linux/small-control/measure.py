"""External Linux RSS sampling, monotonic timestamps shared with observe.py."""
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
import time
import psutil
out = Path(sys.argv[1])
t0 = time.monotonic_ns()
child = subprocess.Popen(sys.argv[2:])
root = psutil.Process(child.pid)
peak = 0
grant = float(sys.argv[sys.argv.index("--budget") + 1])
alerted = False
with gzip.open(out.with_suffix(".rss.csv.gz"), "wt") as stream:
    writer=csv.writer(stream)
    writer.writerow(["t","root","tree"])
    while child.poll() is None:
        try:
            rss = root.memory_info().rss
            total = rss
            for member in root.children(recursive=True):
                try:
                    total += member.memory_info().rss
                except psutil.NoSuchProcess:
                    continue
            t = time.monotonic_ns()
            peak = max(peak,total)
            if not alerted and total > grant * 2**30:
                alerted = True
                print('MEASURED TREE RSS ABOVE GRANT', t, total, grant, flush=True)
            writer.writerow((t,rss,total))
        except psutil.NoSuchProcess:
            break
        time.sleep(.02)
code = child.wait()
out.with_suffix(".external.json").write_text(json.dumps(dict(returncode=code,
                   seconds=(time.monotonic_ns()-t0)/1e9,peak_tree_bytes=peak),indent=2))
sys.exit(code)
