"""Reviewer's throughput experiment (G2D-0020): four identical solves of one case on tree C, arranged three ways on a 4-core quota:
serial with 1 thread, serial with 4 threads, 4 concurrent processes with 1 thread each, 2 concurrent with 2 threads each.
Stands in for four frequencies of similar cost.  usage: conc.py W.PY TREE CASES_DIR CASE OUTDIR"""
import sys, os, json, time, subprocess
w, tree, casedir, case, out = sys.argv[1:]; os.makedirs(out, exist_ok=True); rows = []
def batch(label, procs, threads):
    t = time.perf_counter(); done = []
    for start in range(0, 4, procs):
        ps = [subprocess.Popen([sys.executable, '-B', w, tree, casedir, case, 'automatic', str(threads), os.path.join(out, '%s-%s-%d.json' % (case, label, start + j))], stdout=subprocess.DEVNULL) for j in range(procs)]
        for p in ps: assert p.wait() == 0
    wall = time.perf_counter() - t; rec = [json.load(open(os.path.join(out, '%s-%s-%d.json' % (case, label, i)))) for i in range(4)]
    row = dict(case=case, arrangement=label, concurrent=procs, threads=threads, wall_for_four=wall, solver_seconds=[r['seconds'] for r in rec], peak_each=[r['peak'] for r in rec], peak_concurrent_sum=max(sum(r['peak'] for r in rec[s:s + procs]) for s in range(0, 4, procs)),
               digests=len({r['digest'] for r in rec}), n=rec[0]['n'], backend=rec[0]['backend'], stages=rec[0]['stages'])
    rows.append(row); print(label, round(wall, 1), [round(v, 1) for v in row['solver_seconds']], round(row['peak_concurrent_sum']), row['digests'], flush=True)
for label, procs, threads in (('serial1', 1, 1), ('four1', 4, 1), ('serial4', 1, 4), ('two2', 2, 2), ('four1b', 4, 1), ('serial1b', 1, 1)): batch(label, procs, threads)
json.dump(rows, open(os.path.join(out, case + '.json'), 'w'))
