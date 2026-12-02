from pathlib import Path
import json,sys,numpy as np
p=Path(sys.argv[1])
def data(label):
    path=p/label
    j=json.loads((path/"summary.json").read_text())
    j["reserve"]=[(m["polarization"], m["plan"]["retained_worker_allowance_bytes"]) for m in j.get("forecasts",[])]
    if not (path/"result.grim").exists(): return j,None
    with np.load(path/"result.grim",allow_pickle=False) as f:
        field=f["rcs_complex"]
        assert field.shape==(181,1,1,2) and np.isfinite(field).all(),field.shape
    assert j["quality"]["passed"] and j["order"]==1 and j["panels"]==1800
    assert j["tiles"] and all(not e["can_use_processes"] and e["child_count"]==0 for e in j["tiles"])
    return j,field
b,ref=data("A4")
assert ref is not None
report={}
for l in ("A4","A1","B4","B1"):
    j,f=data(l)
    e=(None if f is None else float(np.max(np.max(np.abs(f-ref),axis=(0,1,2))/np.max(np.abs(ref),axis=(0,1,2)))))
    assert e is None or e<=1e-8
    report[l]=dict(status=j["status"],budget_gib=j["memory_budget_gib"],estimated_gib=j.get("forecast_gib"),
                 reserve=j["reserve"],time_s=j["wall_s"],rss_gib=j["peak_tree_rss_gib"],
                 actual_processes=j["max_tree_processes"],tiles=j["tiles"],max_normalized_field_change=e,
                 error=j.get("error"),quality=j.get("quality",{}).get("passed"))
assert report["B4"]["status"]=="published"
assert any(v>0 for p,v in report["A4"]["reserve"])
assert all(v==0 for p,v in report["B4"]["reserve"]) and report["B4"]["reserve"]
print(json.dumps(report,indent=2))
(p/"score.json").write_text(json.dumps(report,indent=2))
