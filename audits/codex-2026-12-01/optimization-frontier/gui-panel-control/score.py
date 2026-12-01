import collections
import json
import sys
from pathlib import Path

r=Path(sys.argv[1]) if len(sys.argv)>1 else Path("results")
job=json.loads((r/"job.json").read_text())
rows=sorted((json.loads(x) for f in r.glob("calls-*.jsonl") for x in f.read_text().splitlines()),key=lambda x:x["start"])
rows_by_role=collections.defaultdict(list)
for row in rows:
    role="forecast" if "_forecast_backend" in row["caller"] else "solve"
    rows_by_role[role].append(row)
def seconds(seq): return sum(x["seconds"] for x in seq)
seen=set();dupes=[]
for x in rows:
    if x["contents"] in seen: dupes.append(x)
    seen.add(x["contents"])
ctx=lambda x:(x["snapshot"],str(x["GHz"]),x["wavelength"],str(x["segment_wavelengths"]),x["contents"])
planned=set(map(ctx,rows_by_role["forecast"]))
shared=[r for r in rows_by_role["solve"] if ctx(r) in planned]
result=dict(seconds=job["seconds"],certified=job["mesh_convergence_certified"],n_calls=len(rows),n_pid=len({x["pid"] for x in rows}),n_contents=len(seen),per_pid=dict(collections.Counter(x["pid"] for x in rows)),counts_by_role={k:len(v) for k,v in rows_by_role.items()},seconds_by_role={k:seconds(v) for k,v in rows_by_role.items()},all_build_seconds=seconds(rows),forecasts_reused_by_solve=len(shared),hypothetical_forecast_handoff_saved_builder_seconds=seconds(shared),maximum_duplicate_seconds_if_all_future_outputs_known=seconds(dupes),matches_distinct_inputs=[(x["GHz"],y["GHz"],x["panels"]) for i,x in enumerate(rows_by_role["forecast"]) for y in rows_by_role["forecast"][i+1:] if x["contents"]==y["contents"]])
(r/"summary.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
