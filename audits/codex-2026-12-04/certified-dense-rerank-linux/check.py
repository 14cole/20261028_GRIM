"""Score the fresh candidate against a fresh Dense reference with matching mesh digests."""
from pathlib import Path
import json
import sys
import numpy as np

out = Path(sys.argv[1])
def run(name):
    return json.loads((out / (name + ".json")).read_text())

candidate = run("candidate")
summary = dict(candidate=candidate["outcome"])
if candidate["outcome"] == "published":
    ref = run("reference")
    summary.update(reference=ref["outcome"], candidate_certified=candidate["mesh_convergence_certified"],
                   candidate_gate=candidate["quality_gate"])
    if ref["outcome"] == "published":
        def final_hash(name, result):
            qualifying = [json.loads(s) for s in (out / (name+".mesh.jsonl")).read_text().splitlines()]
            matches = [q for q in qualifying if q["panels"] == result["panel_count"]]
            return matches[-1] if matches else None
        a, b = final_hash("candidate",candidate), final_hash("reference",ref)
        summary.update(candidate_mesh=a,reference_mesh=b,reference_certified=ref["mesh_convergence_certified"])
        if a and a==b and candidate["polynomial_degree"]==ref["polynomial_degree"]:
            with np.load(out/"candidate.npz") as got, np.load(out/"reference.npz") as target:
                assert all(got[c].shape == target[c].shape == (180,) and np.all(np.isfinite(got[c]))
                           and np.all(np.isfinite(target[c])) for c in ("TE","TM"))
                summary["fields"]={c:float(max(abs(got[c]-target[c]))/max(abs(target[c]))) for c in ("TE","TM")}
for name in ("stock","candidate","reference"):
    if (out / (name+".json")).exists():
        d=run(name)
        live=json.loads((out / (name+".peak.json")).read_text())
        summary[name+"_run"]=dict(outcome=d["outcome"],wall=live["wall_seconds"],peak=live["peak_tree_rss_gib"],
                                  message=d.get("message"),mesh=d.get("panel_count"))
(out/"summary.json").write_text(json.dumps(summary,indent=2))
print(json.dumps(summary,indent=2))
