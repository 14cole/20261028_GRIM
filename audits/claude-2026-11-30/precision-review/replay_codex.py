"""Cross-check: Codex's five literal headline inputs through my three routes, scored against Codex's references
with my metric.  GRIM_ROOT=<0ebf027> python replay_codex.py <extracted automatic-precision dir>
-> results/replay_codex.json.  The archive is read as data only (text .geo, arrays with pickle disabled)."""
import json, sys, time
from pathlib import Path
import numpy as np
import fx, routes
from fx import methods

root = Path(sys.argv[1]); A = np.arange(0.0, 360.0, 2.0)


def fields(path, prefix=""):
    with np.load(path, allow_pickle=False) as z:
        if path.suffix == ".grim":
            f = z["rcs_complex"]; return {"TE": f[:, 0, 0, 0], "TM": f[:, 0, 0, 1]}
        return {p: z[prefix + p] for p in ("TE", "TM")}


CASES = [
    ("gap 0.24 mm, 18 ppw", "interfaces/results/gap-3-1e-3-1.5-six-w18/input.geo", 3.0, 1e-3, "interfaces/references/gap-3-s80-P3.npz", "interfaces/references/gap-3-s48-P3.npz", ""),
    ("junction, 22 ppw", "interfaces/results/junction-3-1e-4-1.5-six-w22/input.geo", 3.0, 1e-4, "interfaces/references/junction-3-s92-P3.npz", "interfaces/references/junction-3-s80-P3.npz", ""),
    ("kite N=33", "p1-study/results/kite-n33-0.0001-main-six/input.geo", 4.2, 1e-4, "p1-study/references/w35_4.2_p3_deeper.grim", "p1-study/references/w35_4.2_p3_ref160.grim", ""),
    ("dielectric 30-gon, 6 ppw", "analytic/bracket/dielectric30_1e-3_w6_coupled.geo", 3.0, 1e-3, "analytic/references/n30_p6_d2_q44.npz", "analytic/references/n30_p5_d1_q36.npz", "dielectric_"),
    ("dielectric 64-gon, 6 ppw", "analytic/supplement/dielectric64_1e-4_w6_coupled.geo", 3.0, 1e-4, "analytic/references/n64_p6_d2_q44.npz", "analytic/references/n64_p5_d1_q36.npz", "dielectric_"),
]
rows = []
for label, geo, ghz, target, ref, alt, prefix in CASES:
    text = (root / geo).read_text(); r = fields(root / ref, prefix); a = fields(root / alt, prefix)
    unc = {p: methods.rel(a[p], r[p]) for p in r}
    for route in "SAB":
        row = dict(case=label, target=target, route=route, reference_uncertainty=unc); t0 = time.perf_counter()
        try:
            f, info, pairs = routes.run(route, text, ghz, A, target)
            e = {p: methods.rel(f[p], r[p]) for p in f}
            row.update(published=True, error=e, degree=info["published_degree"], change=pairs[-1]["change"] if pairs else None,
                       outcome="wrong" if max(e[p] - unc[p] for p in e) > target else "correct" if max(e[p] + unc[p] for p in e) <= target else "undecided")
        except Exception as exc:
            row.update(published=False, outcome="refused", refusal=type(exc).__name__ + ": " + str(exc)[:160])
        row["seconds"] = time.perf_counter() - t0; rows.append(row)
        print(label, target, route, row["outcome"], {k: "%.3e" % v for k, v in (row.get("error") or {}).items()}, "%.1f s" % row["seconds"], flush=True)
json.dump(rows, open("results/replay_codex.json", "w"), indent=1, default=str)
