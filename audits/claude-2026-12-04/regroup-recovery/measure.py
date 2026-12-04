"""Run a command in a fresh process; record wall time and peak RSS of its whole process tree (50 ms samples).
python measure.py <out.json> <command...>"""
import json, subprocess, sys, time
import psutil
out, cmd = sys.argv[1], sys.argv[2:]; t = time.perf_counter(); p = subprocess.Popen(cmd); root = psutil.Process(p.pid); peak = 0
while p.poll() is None:
    try:
        total = 0
        for q in [root] + root.children(recursive=True):
            try: total += q.memory_info().rss
            except psutil.Error: pass
        peak = max(peak, total)
    except psutil.Error: pass
    time.sleep(0.05)
json.dump(dict(command=cmd, wall_seconds=time.perf_counter() - t, peak_tree_rss_gib=peak / 2**30, returncode=p.returncode), open(out, "w"), indent=1)
