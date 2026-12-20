"""Run fsw.py in a fresh process (optionally pinned with taskset) and sample the process tree every 0.1 s.
usage: fsm.py CPULIST|all TREE TAG OUTDIR key=value ...   adds rss_mib (sum of resident sets; shared pages can count twice), uss_mib (unique set), samples to TAG.json"""
import sys, os, json, subprocess, time, psutil
cpus, tree, tag, outdir, *rest = sys.argv[1:]
os.makedirs(outdir, exist_ok=True)
cmd = [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fsw.py'), tree, tag, outdir, *rest]
if cpus != 'all': cmd = ['taskset', '-c', cpus] + cmd
rss = uss = count = miss = procs = 0; start = time.perf_counter()
env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
with subprocess.Popen(cmd, env=env) as proc:
    parent = psutil.Process(proc.pid)
    while proc.poll() is None:
        try:
            tree_ = [parent, *parent.children(recursive=True)]; a = b = 0
            for p in tree_:
                try:
                    m = p.memory_full_info(); a += m.rss; b += m.uss
                except (psutil.NoSuchProcess, psutil.AccessDenied): miss += 1
            rss = max(rss, a); uss = max(uss, b); procs = max(procs, len(tree_)); count += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied): miss += 1
        time.sleep(.1)
p = os.path.join(outdir, tag + '.json')
if os.path.exists(p):
    r = json.load(open(p)); r.update(rss_mib=rss/2**20, uss_mib=uss/2**20, samples=count, missed=miss, max_processes=procs, taskset=cpus, launcher_seconds=time.perf_counter()-start, returncode=proc.returncode)
    json.dump(r, open(p, 'w'))
print(tag, 'rss %.0f uss %.0f MiB, %d samples, %d processes, rc %s' % (rss/2**20, uss/2**20, count, procs, proc.returncode), flush=True)
