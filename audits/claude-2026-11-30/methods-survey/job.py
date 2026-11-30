"""One complete job in a fresh process, wall time from interpreter start and peak RSS charged.
  python job.py ghost <S|A|B> <fixture> <GHz> <target> <out>      shipping solver through ../precision-review/routes.py
  python job.py nystrom <order> <depth> <fixture> <GHz> <out>     conductor Nyström: combined field (TM), extinction rows (TE)"""
import json, resource, sys, time
t0 = time.perf_counter()
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "precision-review"))
import fx
A = np.arange(0.0, 360.0, 2.0); kind = sys.argv[1]; out = sys.argv[-1]; rec = dict(argv=sys.argv[1:])
POLYS = {"notch": [fx.NOTCH], "twin": [fx.TWIN_A, fx.TWIN_B]}
try:
    if kind == "ghost":
        route, name, ghz, target = sys.argv[2], sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
        import routes
        fx.FIXTURES[name] = (ghz,) + fx.FIXTURES[name][1:]
        f, info, pairs = routes.run(route, fx.text(name), ghz, A, target)
        rec.update(published=True, degree=info["published_degree"], unknowns=info["published_unknowns"], change=pairs[-1]["change"] if pairs else None)
    else:
        order, depth, name, ghz = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], float(sys.argv[5])
        import nystrom_pec
        b = nystrom_pec.Bodies(POLYS[name], ghz, order, depth, 0.5); f = {}
        f["TM"], _, _ = b.solve("TM", A, "cfie"); f["TE"], ext, _ = b.solve("TE", A, "chief")
        rec.update(published=True, unknowns=len(b.z), extinction_TE=float(ext.max()))
    np.savez(out + ".npz", **f)
except Exception as exc:
    rec.update(published=False, refusal=type(exc).__name__ + ": " + str(exc)[:200])
rec.update(wall_s=time.perf_counter() - t0, peak_rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
json.dump(rec, open(out + ".json", "w"), indent=1, default=str); print(out, {k: v for k, v in rec.items() if k != "argv"})
