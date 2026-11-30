"""Try to break the corner-spacing check in both directions: more grading depths and ratios, through shipping
Automatic, with the guard's verdict on the realized first mesh.   GRIM_ROOT=<0ebf027> python sweep_grading.py
-> results/sweep_grading.json"""
import json
import numpy as np
import fx, routes, score, guard

A = np.arange(0.0, 360.0, 2.0); rows = []
for name, targets in (("gap", (1e-3, 1e-4)), ("junction", (1e-3, 1e-4)), ("coated_tri", (1e-3,)), ("notch", (1e-3,)), ("mixed15", (1e-3,))):
    ref, unc = score.reference(name); ghz = fx.FIXTURES[name][0]
    base_mesh = guard.realized(fx.text(name), ghz)
    for ratio, layers in [(0.5, 0)] + [(r, L) for r in (0.3, 0.5, 0.7) for L in (1, 2, 3, 4, 6, 8, 10, 12, 16)]:
        text = fx.text(name, layers=layers, ratio=ratio)
        try:
            g = guard.realized(text, ghz)
        except Exception as exc:
            rows.append(dict(fixture=name, ratio=ratio, layers=layers, input_rejected=type(exc).__name__ + ": " + str(exc)[:160])); continue
        common = sorted(set(g["rays"]) & set(base_mesh["rays"])); q = np.array([g["rays"][k] / base_mesh["rays"][k] for k in common])
        longer = int(np.sum(q > 1.00001))
        for target in targets:
            row = dict(fixture=name, ratio=ratio, layers=layers, target=target, panels=g["panels"], rays=len(common), longer=longer, max_ratio=float(q.max()),
                       median_ratio=float(np.median(q)), all_sides_pass=longer == 0, majority_pass=longer <= len(common) / 2)
            try:
                f, info, pairs = routes.run("S", text, ghz, A, target)
                row.update(published=True, error={p: fx.methods.rel(f[p], ref[p]) for p in f}, degree=info["published_degree"], unknowns=info["published_unknowns"],
                           seconds=sum(s["seconds"] for s in info["solves"]), condition=max([c for q2 in pairs for c in q2["condition"] if c] or [0]))
            except Exception as exc:
                row.update(published=False, refusal=type(exc).__name__ + ": " + str(exc)[:160])
            rows.append(row)
            print(name, ratio, layers, target, "guard", row["all_sides_pass"], row["majority_pass"], {k: "%.1e" % x for k, x in (row.get("error") or {}).items()}, (row.get("refusal") or "")[:80], flush=True)
        json.dump(rows, open("results/sweep_grading.json", "w"), indent=1, default=str)
