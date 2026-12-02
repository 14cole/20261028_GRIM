"""Tables for both questions.  python score.py"""
import json, os, glob
import numpy as np
err = lambda a, b: float(np.max(abs(a - b)) / np.max(abs(b))) if a.shape == b.shape and a.size else float("nan")
def load(p):
    if not os.path.exists(p + ".json"): return None, None
    j = json.load(open(p + ".json")); z = np.load(p + ".npz"); return j, ({k: z[k] for k in z.files} if z.files else None)
def fe(j): return j.get("frequency_execution") or {}
print("== 1. Dense, shared scratch")
ref = {}
for t in ("S_disk", "C_disk", "C_disk_2", "Ca_disk", "W_disk", "S_auto", "C_auto", "W_auto", "S_auto_b45", "C_auto_b45", "S_auto_b35", "C_auto_b35", "F_disk", "F_disk_2"):
    j, f = load("results/q1/" + t)
    if j is None: continue
    if t.startswith("S_"): ref[t.split("_", 1)[1]] = f
    r = ref.get(t.split("_", 1)[1].replace("_2", ""), ref.get("disk"))
    line = f"{t}: {j['outcome']}"
    if j["outcome"] == "raised": line += f" {j['exception_type']}: {j['exception_text'][:110]!r}; recovery state {j.get('recovery_state')}, saved frequencies {len(j.get('recovery_completed_files', []))}"
    else: line += f"; mode {fe(j).get('mode')} workers {fe(j).get('workers')} max active {fe(j).get('maximum_active_workers')}; residual {j.get('residual_norm_max', float('nan')):.1e}; storage {j.get('storage_metadata')}"
    if f and r and t[0] != "S": line += "; fields vs serial " + " ".join(f"{p} {err(f[p], r[p]):.1e}" for p in ("TE", "TM"))
    line += f"; completed at {[c[1] for c in j['completed']]} s; wall {j['wall_seconds']:.0f} s; peak tree {j['peak_tree_rss_mib']:.0f} MiB, {j['peak_processes']} processes"
    line += f"; scratch free before/min/after {j['scratch_free_before_mib']:.0f}/{j['scratch_min_free_mib']:.0f}/{j['scratch_free_after_mib']:.0f} MiB, files left {[x for x in j['scratch_files_after'] if x != 'lost+found']}"
    print(" ", line)
print("\n== 2. Compressed, RAM estimate")
for group, names, sref in (("thin layer, 1,500 panels, budget 3 GiB", ("serial_main", "serial_base", "base_1", "main_1", "main_2", "base_2"), "serial_"), ("control: mixed body, budget 6 GiB", ("control_serial_main", "control_base", "control_main"), "control_serial_")):
    print(" ", group); refs = {}
    for t in names:
        j, f = load("results/q2/" + t)
        if j is None: continue
        ver = "main" if "main" in t else "base"
        if "serial" in t: refs[ver] = f
        line = f"   {t}: {j['outcome']}"
        if j["outcome"] != "returned": print(line, j.get("exception_type"), j.get("exception_text", "")[:200]); continue
        e = fe(j); first = min(c[1] for c in j["completed"]) if j["completed"] else float("nan")
        line += f"; mode {e.get('mode')} funded workers {e.get('workers')} max active {e.get('maximum_active_workers')} lost {e.get('units_lost_to_worker_failure')}; parent-completed {sum(1 for c in j['completed'] if not c[2])} of {len(j['completed'])}"
        line += f"; wall {j['wall_seconds']:.1f} s, first field {first:.1f} s; peak tree {j['peak_tree_rss_mib']:.0f} MiB, {j['peak_processes']} processes; residual {j.get('residual_norm_max', float('nan')):.1e}"
        for v, r in refs.items():
            if f and r and f is not r: line += f"; vs serial {v} " + " ".join(f"{p} {err(f[p], r[p]):.1e}" for p in ("TE", "TM"))
        print(line)
