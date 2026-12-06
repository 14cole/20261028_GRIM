"""Record true process exit and sampled peak working set independently of the solver."""
import csv
import gzip
import json
from pathlib import Path
import subprocess
import sys
import time
import psutil

prefix = Path(sys.argv[1])
started = time.monotonic()
child = subprocess.Popen([sys.executable, *sys.argv[2:]])
root = psutil.Process(child.pid)
peak = 0
next_log = 180
with gzip.open(prefix.with_suffix(".rss.csv.gz"), "wt") as f:
    writer = csv.writer(f)
    writer.writerow(["elapsed_seconds","root_rss_bytes","tree_rss_bytes"])
    while child.poll() is None:
        try:
            rss = root.memory_info().rss
            tree = rss
            for member in root.children(recursive=True):
                try:
                    tree += member.memory_info().rss
                except psutil.NoSuchProcess:
                    pass
            peak = max(peak,tree)
            elapsed = time.monotonic()-started
            writer.writerow([round(elapsed,3),rss,tree])
            if elapsed > next_log:
                print(f"solver running {elapsed:.0f}s, peak {peak/2**30:.3f} GiB", flush=True)
                next_log = elapsed + 180
        except psutil.NoSuchProcess:
            pass
        time.sleep(0.05)
status = child.wait()
record = {"returncode":status,"wall_seconds":time.monotonic()-started,"peak_tree_bytes":peak}
prefix.with_suffix(".process.json").write_text(json.dumps(record,indent=2)+"\n")
print(record, flush=True)
sys.exit(status)
