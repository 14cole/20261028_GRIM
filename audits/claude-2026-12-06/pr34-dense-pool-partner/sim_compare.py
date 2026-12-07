"""Compare two sim_scheduler outputs (baseline, PR).  python sim_compare.py <base.jsonl> <pr.jsonl> <root-for-scenarios>"""
import json, sys
base = [json.loads(x) for x in open(sys.argv[1])]; pr = [json.loads(x) for x in open(sys.argv[2])]
sys.argv = [sys.argv[0], sys.argv[3], "recovery", "0", "0", "/dev/null"]
import sim_scheduler as sim
n = dict(scenarios=0, none_both=0, funded_any=0, funded_all=0, funded_some=0, order_diff=0, timing_diff=0, set_diff=0, width_diff=0,
         bad_booking=0, over_budget=0, over_available_live=0, errors=0, pr_ticks_longer=0, pr_ticks_shorter=0)
bad = []
for b, p in zip(base, pr):
    assert b["seed"] == p["seed"]; n["scenarios"] += 1
    if "error" in b or "error" in p: n["errors"] += 1; bad.append((b["seed"], "error", b.get("error"), p.get("error"))); continue
    if b.get("result", 1) is None or p.get("result", 1) is None:
        if (b.get("result", 1) is None) != (p.get("result", 1) is None): n["width_diff"] += 1; bad.append((b["seed"], "one tree declined the pool"))
        else: n["none_both"] += 1
        continue
    sc = sim.scenario(b["seed"]); jobs = {j["f"]: j for j in sc["jobs"]}
    if b["workers"] != p["workers"] or b["max_active"] != p["max_active"]: n["width_diff"] += 1; bad.append((b["seed"], "width", b["workers"], p["workers"], b["max_active"], p["max_active"]))
    if [x["f"] for x in b["log"]] != [x["f"] for x in p["log"]]: n["order_diff"] += 1; bad.append((b["seed"], "submission order"))
    elif [(x["t"], x["running_before"]) for x in b["log"]] != [(x["t"], x["running_before"]) for x in p["log"]]: n["timing_diff"] += 1; bad.append((b["seed"], "submission time or concurrency"))
    if b["completed"] != p["completed"] or b["pending"] != p["pending"] or b["deferred"] != p["deferred"]: n["set_diff"] += 1; bad.append((b["seed"], "completed/pending"))
    funded = 0; eligible = 0
    for x in p["log"]:
        j = jobs[x["f"]]; up = j["paired"] is not None and j["paired"] > j["lean"]; eligible += up
        if abs(x["memory_gib"] - j["lean"]) < 1e-6: continue
        if up and abs(x["memory_gib"] - j["paired"]) < 1e-6: funded += 1
        else: n["bad_booking"] += 1; bad.append((b["seed"], "booking", x))
    for x in b["log"]:
        if abs(x["memory_gib"] - jobs[x["f"]]["lean"]) > 1e-6: n["bad_booking"] += 1; bad.append((b["seed"], "baseline booking", x))
    n["funded_any"] += funded > 0; n["funded_all"] += eligible > 0 and funded == eligible; n["funded_some"] += 0 < funded < eligible
    if p["peak_reserved"] > p["budget"] + 1e-9: n["over_budget"] += 1; bad.append((b["seed"], "peak reserved over grant", p["peak_reserved"], p["budget"]))
    n["pr_ticks_longer"] += p["ticks"] > b["ticks"]; n["pr_ticks_shorter"] += p["ticks"] < b["ticks"]
print(json.dumps(n, indent=1)); print("violations:", len(bad)); [print(x) for x in bad[:25]]
