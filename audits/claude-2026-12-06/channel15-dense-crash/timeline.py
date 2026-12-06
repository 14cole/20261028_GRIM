"""Stage table from an inner.py events file plus launch.py RSS samples. python timeline.py results/run1/dense"""
import json, sys, csv, bisect, gzip, os
p = sys.argv[1]
ev = [json.loads(l) for l in open(p + ".events.jsonl")]
f = p + ".rss.csv"; f = gzip.open(f + ".gz", "rt") if os.path.exists(f + ".gz") else open(f)
rs = [(float(r[0]), int(r[2]), int(r[3])) for r in list(csv.reader(f))[1:]]; ts = [r[0] for r in rs]
st = mesh = None
print("start_s  seconds deg pol panels unknowns mode       outcome  peak_GiB min_avail_GiB condition/reason")
for e in ev:
    if e["event"] == "channel_start": st = e
    if e["event"] == "mesh": mesh = e
    if e["event"] in ("channel_success", "channel_fail"):
        seg = rs[bisect.bisect_left(ts, st["t"]):bisect.bisect_right(ts, e["t"] + 0.5)] or [(0, 0, 0)]
        print(f"{st['t']:7.1f} {e['t']-st['t']:8.1f} P{st['degree']} {st['pol']} {mesh['panels']:6d} {mesh['nodes']:8d} {st['mode']:10s} {e['event'][8:]:8s} "
              f"{max(s[1] for s in seg)/2**30:8.2f} {min(s[2] for s in seg)/2**30:8.2f}  {e.get('condition') or e.get('exception')+': '+e.get('reason','')[:110]}")
L = json.load(open(p + ".launch.json")); print({k: L[k] for k in ("returncode", "signal", "seconds", "peak_tree_gib", "min_mem_available_gib")})
