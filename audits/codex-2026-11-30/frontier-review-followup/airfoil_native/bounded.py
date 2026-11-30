"""Record a child job's entire lifetime and enforce the research process limits."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

import psutil

stem = Path(sys.argv[1])
command = sys.argv[2:]
start = time.monotonic()
peak = 0
reason = None
env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
with stem.with_suffix('.log').open('w') as log:
    job = subprocess.Popen(command, stdout=log, stderr=log, env=env, start_new_session=True)
    process = psutil.Process(job.pid)
    while job.poll() is None:
        try:
            rss = sum(p.memory_info().rss for p in [process, *process.children(recursive=True)])
        except psutil.Error:
            continue
        peak = max(peak, rss)
        if rss > 4 * 2**30 or time.monotonic() - start > 1100:
            reason = '4 GiB sampled RSS ceiling' if rss > 4 * 2**30 else '1100-second run ceiling'
            os.killpg(job.pid, signal.SIGKILL)
            break
        time.sleep(.05)
    code = job.wait()
record = dict(wall_s=time.monotonic()-start, tree_rss_MiB=peak/2**20,
              returncode=code, stopped=reason, command=command)
stem.with_suffix('.tree.json').write_text(json.dumps(record, indent=2) + '\n')
print(json.dumps(record), flush=True)
sys.exit(0 if code == 0 else 1)
