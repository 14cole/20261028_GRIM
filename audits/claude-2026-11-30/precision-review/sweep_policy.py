"""Falsification sweep for the three routes: many input densities per fixture, both targets, in one process
(no timing).   GRIM_ROOT=<0ebf027> python sweep_policy.py      -> results/sweep_policy.json (+ fields .npz)
The aim is to find publications outside the target, especially where the measured change sits just under it."""
import json
import numpy as np
import fx, routes, score

A = np.arange(0.0, 360.0, 2.0); rows, save = [], {}
for name in ("notch", "coated_tri", "junction", "diel_pent", "wedge", "gap", "mixed25", "twin"):
    ref, unc = score.reference(name); ghz = fx.FIXTURES[name][0]
    for ppw in (6, 8, 10, 12, 14, 16, 18, 20, 24, 28, 32, 40):
        for target in (1e-3, 1e-4):
            for route in "SAB":
                row = dict(fixture=name, ppw=ppw, target=target, route=route, reference_uncertainty=unc)
                try:
                    f, info, pairs = routes.run(route, fx.text(name, density=ppw), ghz, A, target)
                    e = {p: fx.methods.rel(f[p], ref[p]) for p in f}
                    v = ["wrong" if e[p] - unc[p] > target else "correct" if e[p] + unc[p] <= target else "undecided" for p in e]
                    row.update(published=True, error=e, degree=info["published_degree"], unknowns=info["published_unknowns"], hp_used=info["hp_used"],
                               last_change=pairs[-1]["change"] if pairs else None,
                               outcome="wrong" if "wrong" in v else "undecided" if "undecided" in v else "correct")
                    for p in f: save[f"{name}_w{ppw}_{target:g}_{route}_{p}"] = f[p]
                except Exception as exc:
                    row.update(published=False, outcome="refused", refusal=type(exc).__name__ + ": " + str(exc)[:200])
                rows.append(row)
                print(name, ppw, target, route, row["outcome"], row.get("degree"), {k: "%.1e" % x for k, x in (row.get("error") or {}).items()}, (row.get("refusal") or "")[:70], flush=True)
        json.dump(rows, open("results/sweep_policy.json", "w"), indent=1, default=str)
np.savez_compressed("results/sweep_policy_fields.npz", angles_deg=A, **save)
