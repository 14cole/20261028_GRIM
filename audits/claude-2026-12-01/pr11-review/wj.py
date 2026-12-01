"""One whole job in a fresh process.
  GRIM_ROOT=<tree> python wj.py fixed <body> <placement> <ppw> <layers> <out>    shipping, fixed cubic panels, Dense
  GRIM_ROOT=<tree> python wj.py auto  <body> <placement> <out>                   shipping Automatic, certified
  python wj.py ref <body> [order depth] <out>                                                 my Nystrom solver at placement O"""
import json, sys, time
t0 = time.perf_counter()
from pathlib import Path
import numpy as np
here = Path(__file__).resolve().parent
sys.path[:0] = [str(here), str(here.parents[1] / "claude-2026-11-30" / "survey-rebuttal"), str(here.parents[1] / "claude-2026-11-30" / "precision-review")]
import multi, body
GHZ = 5.0; A = np.arange(0.0, 360.0, 2.0); kind, name, out = sys.argv[1], sys.argv[2], sys.argv[-1]; rec = dict(argv=sys.argv[1:]); f = {}
try:
    if kind == "ref":
        ch, med = body.placed(name, "O"); o, d = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 5 else (10, 14); f, info = multi.run(ch, med, GHZ, o, d, A); rec.update(info, published=True)
    else:
        import fx
        from fx import methods
        ch, med = body.placed(name, sys.argv[3])
        if kind == "fixed": r = methods.ghost(multi.geo(ch, med, fixed=(1 / float(sys.argv[4]), int(sys.argv[5])), ghz=GHZ), GHZ, A, threads=2, factorization="dense", basis_order=3)
        else: r = methods.ghost(multi.geo(ch, med), GHZ, A, threads=2, certified=True)
        f = {p: r[p] for p in ("TE", "TM")}; rec.update(r["info"], published=True)
except Exception as exc:
    rec.update(published=False, refusal=type(exc).__name__ + ": " + str(exc)[:400])
np.savez(out + ".npz", **f); rec["inner_wall_s"] = time.perf_counter() - t0
json.dump(rec, open(out + ".json", "w"), indent=1, default=str); print(out, "published" if rec.get("published") else "REFUSED " + str(rec.get("refusal", ""))[:200], "%.1f s" % rec["inner_wall_s"])
