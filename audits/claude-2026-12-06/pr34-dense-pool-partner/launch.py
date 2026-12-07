"""Outer launcher: python launch.py <out prefix> <cmd...>. Records true return code, RSS samples, kernel log tail."""
import json, os, resource, signal, subprocess, sys, time
out = sys.argv[1]; cmd = sys.argv[2:]
env = dict(os.environ, PYTHONFAULTHANDLER="1", OPENBLAS_NUM_THREADS="4", OMP_NUM_THREADS="4", MKL_NUM_THREADS="4")
def pre():
    try: resource.setrlimit(resource.RLIMIT_CORE, (resource.RLIM_INFINITY, resource.RLIM_INFINITY))
    except Exception: pass
def rss(pid):
    try:
        with open(f"/proc/{pid}/statm") as f: return int(f.read().split()[1]) * 4096
    except OSError: return 0
def tree(pid):
    pids = [pid]; i = 0
    while i < len(pids):
        try:
            for t in os.listdir(f"/proc/{pids[i]}/task"):
                with open(f"/proc/{pids[i]}/task/{t}/children") as f: pids += [int(x) for x in f.read().split()]
        except OSError: pass
        i += 1
    return sum(rss(p) for p in set(pids))
def avail():
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemAvailable"): return int(line.split()[1]) * 1024
t0 = time.monotonic()
with open(out + ".stderr.txt", "wb") as err, open(out + ".stdout.txt", "wb") as so, open(out + ".rss.csv", "w", buffering=1) as csv:
    child = subprocess.Popen(cmd, stdout=so, stderr=err, env=env, preexec_fn=pre, cwd=os.path.dirname(os.path.abspath(out)))
    csv.write("t,root,tree,mem_available\n"); peak = 0; low = avail()
    while child.poll() is None:
        r, tr, av = rss(child.pid), tree(child.pid), avail(); peak = max(peak, tr); low = min(low, av)
        csv.write(f"{time.monotonic()-t0:.2f},{r},{tr},{av}\n"); time.sleep(0.1)
code = child.returncode
rec = dict(cmd=cmd, returncode=code, signal=(signal.Signals(-code).name if code < 0 else None), seconds=time.monotonic() - t0,
           peak_tree_bytes=peak, peak_tree_gib=peak / 2**30, min_mem_available_gib=low / 2**30,
           dmesg_tail=subprocess.run("dmesg | tail -15", shell=True, capture_output=True, text=True).stdout.splitlines(),
           ru_maxrss_children_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
open(out + ".launch.json", "w").write(json.dumps(rec, indent=1)); print(json.dumps({k: rec[k] for k in ("returncode", "signal", "seconds", "peak_tree_gib", "min_mem_available_gib")}))
