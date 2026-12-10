"""Reopen the GUI's exported .grim files from disk and compare with an API result.
python q2_check.py <tree> <gui_prefix> <api_npz or -> <freqs,>"""
import sys, json, glob, os, re
from pathlib import Path
tree, prefix, api, freqs = sys.argv[1:5]
sys.path.insert(0, tree + "/tools/GHOST"); sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from fixtures import INC, OBS
from ghost_backend.io.grim import load_grim_npz
freqs = [float(f) for f in freqs.split(",")]
files = sorted(glob.glob(prefix + "_gui/export*.grim")); out = dict(files=[os.path.basename(f) for f in files])
grid = {p: np.full((len(freqs), len(INC), len(OBS)), np.nan, complex) for p in ("VV", "HH")}
metas = []
for f in files:
    d = load_grim_npz(f)
    az = [float(x) for x in np.asarray(d["azimuths"])]; el = [float(x) for x in np.asarray(d["elevations"])]
    fr = [float(x) for x in np.asarray(d["frequencies"])]; pols = [str(x) for x in np.asarray(d["polarizations"])]
    m = json.loads(str(np.asarray(d["solver_metadata_json"]).ravel()[0])); metas.append(m)
    re_, im_ = np.asarray(d["rcs_amp_real"]), np.asarray(d["rcs_amp_imag"])
    tag = re.search(r"inc_([0-9p]+)", f).group(1).replace("p", ".")
    inc = float(tag)
    out.setdefault("per_file", []).append(dict(file=os.path.basename(f), inc_from_name=inc, azimuths=az, elevations=el, frequencies=fr, pols=pols, shape=list(re_.shape),
        units=str(np.asarray(d["units"])), history=str(np.asarray(d["history"]))[:400],
        inc_in_meta={k: v for k, v in m.items() if "inc" in k.lower()} ))
    A = re_ + 1j * im_
    # locate axes by length
    assert A.shape[-1] == len(pols) or len(pols) in A.shape, A.shape
    for pi, p in enumerate(pols):
        key = "VV" if p.upper() in ("VV", "TE") else "HH"
        sub = np.take(A, pi, axis=list(A.shape).index(len(pols)) if A.shape.count(len(pols)) == 1 else -1)
        sub = np.squeeze(sub)                       # expect [az, freq] or [freq, az]
        if sub.shape == (len(az), len(fr)): sub = sub.T
        for fi, fv in enumerate(fr):
            for ai, a in enumerate(az):
                grid[key][freqs.index(fv), INC.index(inc), OBS.index(a)] = sub[fi, ai]
m = (metas[0].get("metadata") or metas[0]) if metas else {}; metas = [mm.get("metadata") or mm for mm in metas]
out["meta"] = {k: m.get(k) for k in ("polynomial_degree", "mesh_convergence_certified", "survey_mode", "certified_entry_point", "panels_per_wavelength", "panels_per_primitive",
                                     "panel_count", "panel_count_min", "panel_count_max", "linear_node_count", "dense_largest_system", "published_mesh", "warnings")}
out["meta"]["execution_options"] = {a: (m.get("execution_options") or {}).get(a) for a in ("basis_order", "factorization", "mesh_strategy", "mesh_grading", "enforce_mesh_density")}
out["matrix_sizes"] = sorted({x.get("matrix_size") for x in (m.get("linear_algebra_execution") or [])}); out["history"] = out["per_file"][0]["history"] if metas else None
out["meta_all_same_degree"] = sorted({mm.get("polynomial_degree") for mm in metas})
out["nan_cells"] = int(sum(np.isnan(g).sum() for g in grid.values()))
out["receiver_order_as_stored"] = out["per_file"][0]["azimuths"] if metas else None
out["receiver_order_matches_request"] = bool(metas and out["per_file"][0]["azimuths"] == [float(a) for a in OBS])
out["receiver_order_sorted"] = bool(metas and out["per_file"][0]["azimuths"] == sorted(float(a) for a in OBS))
if api != "-" and metas:
    ref = np.load(api)
    out["vs_api"] = {p: float(np.nanmax(np.abs(grid[p] - ref[p])) / np.max(np.abs(ref[p]))) for p in grid}
np.savez(prefix + "_reopened.npz", **grid)
Path(prefix + "_check.json").write_text(json.dumps(out, indent=1, default=str))
print(json.dumps({k: v for k, v in out.items() if k != "per_file"}, default=str)[:1800]); 
if metas: print(json.dumps(out["per_file"][0], default=str)[:900])
