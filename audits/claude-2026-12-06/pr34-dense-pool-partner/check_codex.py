"""Recompute Codex's headline numbers from their raw archives.  python -I check_codex.py <dir with extracted hosted/ linux/ mem/>
Reads only record.json and fields.npz pairs (stock, candidate) found under the directory."""
import json, sys
from pathlib import Path
import numpy as np
for stock in sorted(Path(sys.argv[1]).rglob("stock/record.json")):
    case = stock.parent.parent; cand = case / "candidate/record.json"
    if not cand.exists(): continue
    s, c = json.loads(stock.read_text()), json.loads(cand.read_text())
    if "units" not in s or "units" not in c: print(case, "incomplete:", s.get("outcome"), c.get("outcome")); continue
    zs, zc = np.load(case / "stock/fields.npz"), np.load(case / "candidate/fields.npz")
    worst = max(float(np.abs(zs[k] - zc[k]).max() / np.abs(zs[k]).max()) for k in zs.files)
    us = {u["frequency"]: u for u in s["units"]}; uc = {u["frequency"]: u for u in c["units"]}
    same = all(us[f]["panels"] == uc[f]["panels"] and us[f]["degree"] == uc[f]["degree"] and us[f]["certified"] == uc[f]["certified"] and us[f]["gate"] == uc[f]["gate"] for f in us)
    steps_same = all(us[f]["steps"] == uc[f]["steps"] for f in us)
    first = lambda r: min(x["seconds"] for x in r["completed"])
    print(f"{str(case)[-58:]:58s} | {s['os'][:7]} | f={s['frequencies_ghz']} grant {s['budget_gib']} | workers {s['execution']['workers']}/{c['execution']['workers']} max {s['execution']['maximum_active_workers']}/{c['execution']['maximum_active_workers']}"
          f" | wall {s['seconds']:.1f}->{c['seconds']:.1f} | first {first(s):.1f}->{first(c):.1f} | RSS {s['peak_tree_rss_gib']:.2f}->{c['peak_tree_rss_gib']:.2f}"
          f" | ops {[us[f]['operators'] for f in sorted(us)]}->{[uc[f]['operators'] for f in sorted(uc)]} | bookings {[round(us[f]['worker']['memory_reservation_gib'],2) for f in sorted(us)]}->{[round(uc[f]['worker']['memory_reservation_gib'],2) for f in sorted(uc)]}"
          f" | field {worst:.1e} n={len(zs.files)}x{zs[zs.files[0]].size} | mesh/cert same {same} | step backends same {steps_same}"
          f" | backends {sorted({st['mode'] for u in s['units'] for st in u['steps']})}->{sorted({st['mode'] for u in c['units'] for st in u['steps']})} | deferrals {s['execution']['units_deferred_for_memory']}/{c['execution']['units_deferred_for_memory']} | commits {str(s.get('commit'))[:7]}/{str(c.get('commit'))[:7]}")
