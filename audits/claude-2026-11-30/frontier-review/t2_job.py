"""One Test 2 job in a fresh process (run under tree.py).
  python t2_job.py tmap  <case> <GHz> <target> <out>   my per-body maps, ladder with retries; refuses on overlapping disks
  python t2_job.py group <case> <GHz> <target> <out>   explicit grouping of all bodies into one group (= monolithic Nyström ladder)
  python t2_job.py mono  <case> <GHz> <order> <depth> <out>   monolithic Nyström at one setting (reference)
  python t2_job.py ghost <case> <GHz> <target> <out>   shipping Automatic with the six limits on the literal input"""
import json, sys, time
t0 = time.perf_counter()
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "methods-survey"), str(Path(__file__).resolve().parents[1] / "precision-review")]
import t2_fixtures
A = np.arange(0.0, 360.0, 2.0); rel = lambda a, b: float(np.max(abs(a - b)) / np.max(abs(b)))
kind, case, ghz, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[-1]; polys = t2_fixtures.cases()[case]; rec = dict(argv=sys.argv[1:]); save = {}


def ladder(levels, run, target):
    """publish level i if its change from level i-1 is at most target/2 in both polarizations"""
    prev = None; rec["levels"] = []
    for i, lv in enumerate(levels):
        t = time.perf_counter(); f, info = run(*lv); info = dict(info, level=list(lv), seconds=time.perf_counter() - t)
        for p in f: save[f"L{i}_{p}"] = f[p]
        if prev is not None:
            info["change"] = {p: rel(prev[p], f[p]) for p in f}
            if max(info["change"].values()) <= target / 2:
                rec["levels"].append(info); rec.update(published=True, published_level=i, retries=i - 1); return f
        rec["levels"].append(info); prev = f
    rec.update(published=False, refusal="ladder exhausted without meeting the change limit", retries=len(levels) - 2); return None


try:
    if kind == "tmap":
        import tmap
        f = ladder(((8, 6, 6), (12, 8, 8), (16, 8, 12)), lambda L, o, d: tmap.solve(polys, ghz, L, o, d, A), float(sys.argv[4]))
    elif kind in ("group", "mono"):
        import nystrom_pec
        def mono(o, d):
            b = nystrom_pec.Bodies(polys, ghz, o, d, 0.5); return {"TM": b.solve("TM", A, "cfie")[0], "TE": b.solve("TE", A, "chief")[0]}, dict(unknowns=len(b.z), assembly_s=b.assembly_s)
        if kind == "mono":
            f, info = mono(int(sys.argv[4]), int(sys.argv[5])); rec.update(info, published=True)
        else:
            f = ladder(((6, 6), (8, 8), (8, 12)), mono, float(sys.argv[4])); rec["grouping"] = "all bodies in one group"
    else:
        import fx, routes
        f, info, pairs = routes.run("S", t2_fixtures.geo(polys, count=-20), ghz, A, float(sys.argv[4]))
        rec.update(published=True, degree=info["published_degree"], unknowns=info["published_unknowns"], hp_used=info["hp_used"], solves=info["solves"])
    if f is not None:
        for p in f: save[p] = f[p]
except Exception as exc:
    rec.update(published=False, refusal=type(exc).__name__ + ": " + str(exc)[:200])
np.savez(out + ".npz", **save); rec["inner_wall_s"] = time.perf_counter() - t0
json.dump(rec, open(out + ".json", "w"), indent=1, default=str); print(out, "published" if rec.get("published") else "REFUSED " + rec.get("refusal", ""), "%.1f s" % rec["inner_wall_s"])
