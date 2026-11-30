"""Try to break the corner-spacing check in both directions: more grading depths and ratios, through shipping
Automatic, with the guard's verdict on the realized first mesh.  One case per process so that a run that never
returns (steep grading on the linear-basis path of 0ebf027) costs a timeout instead of the sweep.
  GRIM_ROOT=<0ebf027> python sweep_grading.py <fixture> <ratio> <layers> <out.jsonl>      (driver: run_sweep_grading.sh)"""
import json, sys, time
import numpy as np
import fx, routes, score, guard

name, ratio, layers, out = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
targets = (1e-3,) if name in ("coated_tri", "notch", "mixed15") else (1e-3, 1e-4)
A = np.arange(0.0, 360.0, 2.0); rows = []
ref, unc = score.reference(name); ghz = fx.FIXTURES[name][0]
base_mesh = guard.realized(fx.text(name), ghz)
text = fx.text(name, layers=layers, ratio=ratio)
try:
    g = guard.realized(text, ghz)
except Exception as exc:
    rows.append(dict(fixture=name, ratio=ratio, layers=layers, input_rejected=type(exc).__name__ + ": " + str(exc)[:160])); g = None
if g:
    common = sorted(set(g["rays"]) & set(base_mesh["rays"])); q = np.array([g["rays"][k] / base_mesh["rays"][k] for k in common])
    longer = int(np.sum(q > 1.00001))
    for target in targets:
        row = dict(fixture=name, ratio=ratio, layers=layers, target=target, panels=g["panels"], rays=len(common), longer=longer, max_ratio=float(q.max()),
                   median_ratio=float(np.median(q)), all_sides_pass=longer == 0, majority_pass=longer <= len(common) / 2, reference_uncertainty=unc)
        t0 = time.perf_counter()
        try:
            f, info, pairs = routes.run("S", text, ghz, A, target)
            row.update(published=True, error={p: fx.methods.rel(f[p], ref[p]) for p in f}, degree=info["published_degree"], unknowns=info["published_unknowns"],
                       condition=max([c for q2 in pairs for c in q2["condition"] if c] or [0]))
        except Exception as exc:
            row.update(published=False, refusal=type(exc).__name__ + ": " + str(exc)[:160])
        row["seconds"] = time.perf_counter() - t0
        rows.append(row)
with open(out, "a") as fh:
    for row in rows: fh.write(json.dumps(row, default=str) + "\n")
