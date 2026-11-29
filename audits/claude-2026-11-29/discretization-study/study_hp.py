"""Corner-graded meshes inside GHOST's Galerkin code against GHOST's own uniform meshes (which already add a
few panels at corners).   GRIM_ROOT=<0ebf027> python study_hp.py results/hp [2.5|15 ...]"""
import json, sys
from pathlib import Path
import numpy as np
import methods, fixtures

import multiprocessing as mp
LIMIT_S = 240.0


def _work(q, text, ghz, angles, p, ref):
    try:
        r = methods.ghost(text, ghz, angles, threads=2, factorization="dense", basis_order=p)
        q.put(dict(panels=r["info"]["panels"], unknowns=r["info"]["unknowns"], wall_s=r["info"]["wall_s"],
                   error={k: methods.rel(r[k], ref[k]) for k in ("TE", "TM")}))
    except Exception as exc:
        q.put(dict(failed=type(exc).__name__ + ": " + str(exc)[:160]))


def attempt(text, ghz, angles, p, z):
    """One solve in a child process: GHOST does not return on some steeply graded meshes."""
    q = mp.get_context("fork").Queue()
    child = mp.get_context("fork").Process(target=_work, args=(q, text, ghz, angles, p, {k: z["ref_" + k] for k in ("TE", "TM")}))
    child.start()
    try:
        row = q.get(timeout=LIMIT_S)
    except Exception:
        row = dict(failed=f"no result within {LIMIT_S:.0f} s (exit code {child.exitcode})")
    child.kill(); child.join()
    return row


out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
rows = json.load(open(out / "rows.json")) if (out / "rows.json").exists() else []
for ghz_text in sys.argv[2:] or ["2.5", "15"]:
    ghz = float(ghz_text); case = f"wedge_{ghz_text}"
    z = np.load(f"results/ref/{case}.npz"); angles = z["angles_deg"]
    lam1 = fixtures.C0 / (ghz * 1e9) / np.sqrt(3.2)
    plans = [("uniform", dict(ppw=ppw), p) for p in (1, 2, 3) for ppw in ((5, 10, 20, 40, 80) if ghz < 5 else (5, 10, 20))]
    plans += [("graded", dict(layers=L, ratio=r), p) for p in (1, 2, 3) for r in (0.5, 0.17) for L in ((2, 4, 8, 12) if ghz < 5 else (2, 4, 8))]
    for kind, s, p in plans:
        if any(r['case'] == case and r['kind'] == kind and r['degree'] == p and all(r.get(k) == v for k, v in s.items()) for r in rows):
            continue
        if kind == "uniform":
            text = fixtures.geo_text("wedge", s["ppw"])
        else:
            br = fixtures.graded_breaks(lam1 / 5, s["layers"], s["ratio"])
            text = fixtures.geo_text("wedge", pieces=dict(outer=br, core=br))
        row = attempt(text, ghz, angles, p, z)
        row = dict(case=case, kind=kind, degree=p, **s, **row)
        rows.append(row); print(row, flush=True)
        json.dump(rows, open(out / "rows.json", "w"), indent=1)
