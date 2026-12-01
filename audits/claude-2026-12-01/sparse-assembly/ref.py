"""Independent references, one per process.
  GRIM_ROOT=<main export> python ref.py p3 <fixture> <GHz> <panels per wavelength> <depth> <out>   shipping dense third order, my rule mesh
  python ref.py nystrom <fixture> <GHz> <order> <depth> <out>                                     my probe-free Nystrom (multi.py)"""
import json, sys, time
t0 = time.perf_counter()
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "claude-2026-11-30/survey-rebuttal"), str(HERE.parents[1] / "claude-2026-11-30/precision-review")]
import multi, shapes
A = np.arange(0.0, 360.0, 2.0); kind, fixture, ghz, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[-1]; rec = dict(argv=sys.argv[1:]); f = {}
ch, med = getattr(shapes, fixture)()
try:
    if kind == "p3":
        import fx; from fx import methods
        r = methods.ghost(multi.geo(ch, med, fixed=(1 / float(sys.argv[4]), int(sys.argv[5])), ghz=ghz), ghz, A, threads=4, factorization="dense", basis_order=3)
        f = {p: r[p] for p in ("TE", "TM")}; rec.update(r["info"])
    else:
        f, info = multi.run(ch, med, ghz, int(sys.argv[4]), int(sys.argv[5]), A); rec.update(info, guard=multi.air_sigma(ch, med, ghz))
    rec["ok"] = True
except Exception as exc:
    rec.update(ok=False, refusal=type(exc).__name__ + ": " + str(exc)[:300])
rec["inner_wall_s"] = time.perf_counter() - t0; np.savez(out + ".npz", **f); json.dump(rec, open(out + ".json", "w"), indent=1, default=str); print(out, rec)
