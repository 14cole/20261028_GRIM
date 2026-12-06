"""Score the complete published fields and the stage fields, and verify the acceptance criteria."""
import hashlib
import json
from pathlib import Path
import numpy as np

p=Path(__file__).resolve().parent/"results"
def load(path):
    return json.loads(path.read_text())
stats={}
for name in ("stock","candidate"):
    m=load(p/f"{name}.json")
    b=load(p/f"{name}.binding.json")
    proc=load(p/f"{name}.external.json")
    assert proc["returncode"]==0 and proc["peak_tree_bytes"]<=300*2**20
    assert m["outcome"]=="published" and m["quality_gate"] and m["mesh_convergence_certified"]
    assert all(v["passed"] and v["sample_count"]==180 for v in m["mesh_convergence"]["channels"].values())
    assert 0 < max(x["n"] for x in b["lu"]) < 1000
    stats[name]=dict(wall_s=proc["seconds"],peak_mib=proc["peak_tree_bytes"]/2**20,
                     residual=m["residual_norm_max"],condition=m["condition_est_max"],panel_count=m["panel_count"],
                     bound_provider=b["library"]["version"],cpu=b["model"],
                     lu=[(x["n"],x["threads"]) for x in b["lu"]],
                     mesh_change={c:r["complex_max_normalized"] for c,r in m["mesh_convergence"]["channels"].items()})
assert stats["stock"]["lu"] == stats["candidate"]["lu"]
score={}
for ref in sorted(p.glob("stock*.npz")):
    cand=ref.with_name(ref.name.replace("stock","candidate",1))
    with np.load(ref) as a, np.load(cand) as b:
        assert sorted(a.files)==sorted(b.files)
        for k in a.files:
            av,bv=a[k],b[k]
            assert av.shape == bv.shape == (180,) and np.max(np.abs(av))>0 and np.all(np.isfinite(bv))
            err=float(np.max(np.abs(av-bv))/np.max(np.abs(av)))
            assert err<=1e-10
            score[f"{ref.name}/{k}"]={"normalized_max_error":err,
                                      "identical_bytes":av.tobytes()==bv.tobytes(),
                                      "reference_sha256":hashlib.sha256(av.astype("<c16").tobytes()).hexdigest(),
                                      "candidate_sha256":hashlib.sha256(bv.astype("<c16").tobytes()).hexdigest()}
result=dict(runs=stats,fields=score)
(p/"score.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
