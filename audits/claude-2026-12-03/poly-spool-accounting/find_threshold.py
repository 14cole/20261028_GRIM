"""Bisect the RAM grant at which the opt-in polynomial pair is still used, on one tree.
python find_threshold.py --root <tree> --tag <name> --freq 3 --lo 0.5625 --hi 1.125 [--hmin N] [--steps 7]"""
import argparse, json, subprocess, sys
ap = argparse.ArgumentParser(); ap.add_argument("--root", required=True); ap.add_argument("--tag", required=True); ap.add_argument("--freq", default="3")
ap.add_argument("--lo", type=float, required=True); ap.add_argument("--hi", type=float, required=True); ap.add_argument("--hmin", default=None); ap.add_argument("--steps", type=int, default=7)
a = ap.parse_args(); lo, hi = a.lo, a.hi; rows = []
def run(b):
    out = "results/thr_%s_f%s_%.6f" % (a.tag, a.freq, b)
    cmd = [sys.executable, "polyrun.py", "--root", a.root, "--geo", "results/nested_auto.geo", "--freq", a.freq, "--budget", repr(b), "--pair", "auto", "--out", out]
    if a.hmin: cmd += ["--hmin", a.hmin]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); r = json.load(open(out + ".json"))
    acts = [e.get("action") for g in r.get("polynomial_pair", []) for e in g]; reasons = [e.get("reason") for g in r.get("polynomial_pair", []) for e in g if e.get("reason")]
    refused = [e["message"] for e in r["trace"] if e["event"] == "restore refused"]
    row = dict(budget_gib=b, outcome=r["outcome"], actions=acts, reasons=reasons, restore_refused=refused, message=r.get("message"), wall=r["wall_seconds"],
               steps=[(s["polynomial_degree"], s["backend"], s["status"]) for s in r.get("adaptive_steps") or []])
    rows.append(row); print(json.dumps(row)[:420], flush=True)
    return r["outcome"] == "published" and acts.count("reuse_cubic_operator") == 2
for b in (hi, lo): run(b)
for _ in range(a.steps):
    mid = (lo + hi) / 2
    if run(mid): hi = mid
    else: lo = mid
json.dump(dict(root=a.root, freq=a.freq, hmin=a.hmin, lowest_paired_gib=hi, highest_unpaired_gib=lo, rows=rows), open("results/threshold_%s_f%s.json" % (a.tag, a.freq), "w"), indent=1)
print("RESULT", a.tag, "lowest paired", hi, "highest not paired", lo)
