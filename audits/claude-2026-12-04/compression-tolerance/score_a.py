"""Tabulate Part A.  python score_a.py > results/score_a.txt"""
import json, os
import numpy as np
def metrics(f, ref):
    out = []
    for c in ("TE", "TM"):
        e = float(np.max(np.abs(f[c] - ref[c])) / np.max(np.abs(ref[c])))
        strong = np.abs(ref[c]) >= np.max(np.abs(ref[c])) * 1e-2                       # within 40 dB of the peak
        db = float(np.max(np.abs(20 * np.log10(np.abs(f[c][strong]) / np.abs(ref[c][strong])))))
        out.append((e, db))
    return max(o[0] for o in out), max(o[1] for o in out)
print("%-10s %-7s %-9s %6s %9s %9s %8s %8s %7s %7s %7s %7s %5s %9s %s" % ("fixture", "setting", "outcome", "wall", "err", "dB<=40", "op MiB", "far MiB", "inv MiB", "asm s", "fact s", "solve s", "ref", "cond", "note"))
for fx in ("pec4k", "diel6k", "pec8k_low", "pec8k", "diel12k", "pec16k"):
    ref = np.load("results/a_%s_dense.npz" % fx)
    for tag in ("dense", "stock", "t1e-9", "t1e-6", "t1e-4", "t1e-6L", "t1e-4L"):
        r = json.load(open("results/a_%s_%s.json" % (fx, tag))); p = "results/a_%s_%s.npz" % (fx, tag)
        e, db = metrics(np.load(p), ref) if os.path.exists(p) else (float("nan"), float("nan"))
        ops = r["operators"]; ev = [o["evidence"] for o in ops]; st = (r.get("runtime_profile") or {}).get("stage_seconds", {}); fs = r["factors"]
        mib = lambda v: sum(v) / 2**20 if v else float("nan")
        print("%-10s %-7s %-9s %6.0f %9.1e %9.1e %8.0f %8.0f %7.0f %7.1f %7.1f %7.1f %5s %9.2e %s" % (fx, tag, r["outcome"], r["wall_seconds"], e, db, mib([o["bytes"] for o in ops]),
            mib([x.get("far_bytes", 0) for x in ev]), mib([f["inverse_bytes"] for f in fs]), st.get("hmatrix_assembly", st.get("operators", float("nan"))), st.get("factorization", float("nan")),
            st.get("linear_solve", float("nan")), sum(f["refinement_steps"] or 0 for f in fs) if fs else "-", r.get("condition_est_max") or float("nan"),
            ("gate=%s " % r.get("quality_gate") if r["outcome"] == "published" else (r.get("message") or "")[:60]) + ("gmres cols %d" % sum(f["gmres_columns"] or 0 for f in fs) if fs and sum(f["gmres_columns"] or 0 for f in fs) else "")))
    print()
