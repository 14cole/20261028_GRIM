"""Cross-score pinned PR32 review artifacts. Run fetch.py first."""
from pathlib import Path
import json
import sys
import numpy as np

sources = Path(sys.argv[1] if len(sys.argv) > 1 else "sources") / "audits"
c = sources / "claude-2026-12-04"
r = c / "pr32-review" / "results"
refs = {
    "strip funded": c / "dense-reprice-check/results/strip382_6_dense.npz",
    "pentagon funded": c / "pr31-review/results/pent500_13_prod.npz",
    "Codex strip": sources / "codex-2026-12-04/pr31-crosscheck/final-head/strip495/case.npz",
}

def get(path):
    return json.loads(path.read_text())

def score(a, b, freq):
    def fields(p):
        with np.load(p, allow_pickle=False) as z:
            sel = z["freq"] == freq if "freq" in z else slice(None)
            f = {pol: z[pol][sel] for pol in ("TE", "TM")}
        for v in f.values():
            assert v.shape == (180,) and v.dtype == np.complex128 and np.isfinite(v).all(), p
        return f

    left, right = fields(a), fields(b)
    return {pol: dict(error=float(abs(right[pol] - v).max() / abs(v).max()),
                      bitwise=right[pol].tobytes() == v.tobytes())
            for pol, v in left.items()}

rows = {}
comparisons = {}
for path in sorted(r.glob("*.json")):
    if path.name.startswith("m_"):
        continue
    j = get(path)
    name = path.stem
    meter = r / ("m_" + path.name)
    m = get(meter) if meter.exists() else {}
    published = j["outcome"] == "published"
    assert published == path.with_suffix(".npz").exists(), name
    row = dict(outcome=j["outcome"], error=j.get("error"), grant=j.get("budget"),
               measured_wall_s=m.get("wall_seconds"), measured_tree_peak_GiB=m.get("peak_tree_rss_gib"),
               panels=j.get("panel_count"), certified=j.get("mesh_convergence_certified"),
               quality=j.get("quality_gate"), selections=[
                   (s.get("polynomial_degree"), s.get("backend"), s.get("nodes"), s.get("panels"))
                   for s in (j.get("adaptive") or {}).get("steps", [])],
               disk_checks=[dict(dofs=a["dofs"], verdict=a["outcome"], before=a["rss_before_gib"],
                                 after=a.get("rss_after_gib"), new_matrix_GiB=a.get("new_matrix_gib"))
                           for a in j.get("admissions", []) if a.get("plan_storage") == "disk"],
               rejections=j.get("dense_mesh_rejections"), execution=j.get("frequency_execution"))
    rows[name]=row
    if not published:
        continue
    assert row["certified"] and row["quality"], name
    with np.load(path.with_suffix(".npz"), allow_pickle=False) as z:
        freqs = np.unique(z["freq"])
        assert list(freqs) == sorted(set(z["freq"])), name
    refs_used = []
    if name.startswith("strip495"):
        refs_used = list(refs.items())[::2]
    elif name.startswith("pent"):
        refs_used = [("pentagon funded",refs["pentagon funded"])]
        if name in ("pent13_p32", "pent55_p32"):
            refs_used.append(("same-grant base",r / name.replace("_p32", "_base.npz")))
    elif name.startswith("chev6"):
        refs_used = [("same-grant base",r / "chev6_base.npz")]
    elif name.startswith("c_"):
        refs_used = [("clean Dense",r / ("c_clean_p32.npz" if len(freqs) == 1 else "c_workers2_p32.npz"))]
        if name == "c_reject_ok_p32":
            refs_used.append(("same-ballast base", r / "c_reject_ok_base.npz"))
    assert refs_used,name
    for label, ref in refs_used:
        for f in freqs:
            comparisons[f"{name} vs {label} at {f:g}"] = score(ref, path.with_suffix(".npz"), f)
    if row["rejections"]:
        lines = path.with_suffix(".report.txt").read_text().splitlines()
        for a in row["rejections"]:
            text = f"Dense P{a['polynomial_degree']} ({a['frequency_ghz']:g} GHz, coarsening {a['coarsening']:g}) was rejected. {a['error_type']}: {a['reason']}"
            assert lines.count(text) == 1,(name,text)

primary = [rows[k] for k in rows if k.startswith(("strip495_p32","pent525_p32"))]
assert len(primary) == 5 and all(row["certified"] and row["measured_tree_peak_GiB"] < row["grant"] for row in primary)
assert len(rows["c_reject_2f_p32"]["rejections"]) == 4
assert rows["c_workers2_p32"]["execution"]["mode"] == "sequential"
assert rows["c_interrupt_p32"]["error"] == "InterruptedError" and not rows["c_interrupt_p32"]["rejections"]
assert rows["c_fail_p32"]["error"] == "MemoryError" and any("New regional Dense matrix allocation" in a["reason"] for a in rows["c_fail_p32"]["rejections"])
print(json.dumps({"git_blobs_verified":len(get(sources.parent/"blobs.json")), "rows":rows,"comparisons":comparisons},indent=2))
