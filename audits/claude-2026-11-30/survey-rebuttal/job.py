"""One job in a fresh process (run under tree.py).
  python job.py multi    <fixture> <variant> <GHz> <order> <depth> <out>     my probe-free Nystrom at one level
  python job.py ladder   <fixture> <variant> <GHz> <target> <out> [noguard]  guard, then (6,6) -> (8,10) -> (10,14)
  python job.py ghostfix <fixture> <variant> <GHz> <panels per wavelength> <depth> <out>   shipping, fixed third order, my placement rule
  python job.py auto     <fixture> <variant> <GHz> <standard|1e-3|1e-4> <out>  shipping Automatic, certified
  python job.py fstar    <fixture> <lo GHz> <hi GHz> <out>                    deepest sigma_min dip of the air-side operator"""
import json, sys, time
t0 = time.perf_counter()
from pathlib import Path
import numpy as np
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "precision-review")]
import multi, bodies
A = np.arange(0.0, 360.0, 2.0); kind, fixture, out = sys.argv[1], sys.argv[2], sys.argv[-1]
rec = dict(argv=sys.argv[1:]); f = {}
def body(variant): return getattr(bodies, fixture)() if variant == "-" else getattr(bodies, fixture)(variant)
err = lambda a, b: float(np.max(np.abs(a - b)) / np.max(np.abs(b)))
try:
    if kind == "fstar":
        from scipy.optimize import minimize_scalar
        ch, med = body("-"); gs = np.arange(float(sys.argv[3]), float(sys.argv[4]) + 1e-9, 0.05); v = [multi.air_sigma(ch, med, g) for g in gs]; j = int(np.argmin(v))
        r = minimize_scalar(lambda g: multi.air_sigma(ch, med, g), bracket=(gs[j - 1], gs[j], gs[j + 1]), tol=1e-10)
        r = minimize_scalar(lambda g: multi.air_sigma(ch, med, g, 8, 10), bounds=(r.x - 2e-3, r.x + 2e-3), method="bounded", options={"xatol": 1e-9})
        rec.update(scan_ghz=gs.tolist(), sigma_min=v, fstar=r.x, sigma_at_fstar=r.fun)
    else:
        ch, med = body(sys.argv[3]); ghz = float(sys.argv[4])
        if kind == "multi":
            f, info = multi.run(ch, med, ghz, int(sys.argv[5]), int(sys.argv[6]), A); rec.update(info, published=True, guard=multi.air_sigma(ch, med, ghz))
        elif kind == "ladder":
            target = float(sys.argv[5]); rec["guard"] = g = multi.air_sigma(ch, med, ghz); rec["levels"] = []; prev = None; rec["published"] = False
            if g < 0.01 and "noguard" not in sys.argv: rec["refusal"] = "resonance guard: sigma_min %.3g < 0.01" % g
            else:
                for i, (o, d) in enumerate(((6, 6), (8, 10), (10, 14))):
                    cur, info = multi.run(ch, med, ghz, o, d, A); f.update({f"L{i}_{p}": cur[p] for p in cur})
                    if prev is not None:
                        info["change"] = {p: err(prev[p], cur[p]) for p in cur}
                        if max(info["change"].values()) <= target / 2: rec["levels"].append(info); f.update(cur); rec.update(published=True, published_level=i); break
                    rec["levels"].append(info); prev = cur
                else: rec["refusal"] = "ladder exhausted without meeting the change limit"
        else:
            import fx, routes
            from fx import methods
            if kind == "ghostfix":
                r = methods.ghost(multi.geo(ch, med, fixed=(1 / float(sys.argv[5]), int(sys.argv[6])), ghz=ghz), ghz, A, threads=2, factorization="dense", basis_order=3)
                f = {p: r[p] for p in ("TE", "TM")}; rec.update(r["info"], published=True)
            elif sys.argv[5] == "standard":
                r = methods.ghost(multi.geo(ch, med), ghz, A, threads=2, certified=True); f = {p: r[p] for p in ("TE", "TM")}; rec.update(r["info"], published=True)
            else:
                f, info, pairs = routes.run("S", multi.geo(ch, med), ghz, A, float(sys.argv[5]))
                rec.update(published=True, degree=info["published_degree"], unknowns=info["published_unknowns"], solves=info["solves"], change=pairs[-1]["change"] if pairs else None)
except Exception as exc:
    rec.update(published=False, refusal=type(exc).__name__ + ": " + str(exc)[:300])
np.savez(out + ".npz", **f); rec["inner_wall_s"] = time.perf_counter() - t0
json.dump(rec, open(out + ".json", "w"), indent=1, default=str); print(out, "published" if rec.get("published") else "REFUSED " + str(rec.get("refusal", ""))[:150], "%.1f s" % rec["inner_wall_s"])
