"""Check fresh complete fields against fresh Dense and Claude's archived measurements."""
import json
from pathlib import Path
import sys

import numpy as np

GROUPS = {
    "ring": ["ring_main", "ring_trim", "ring_decline", "ring_both", "ring_serial", "ring_dense"],
    "spiral": ["spiral_main", "spiral_both", "spiral_serial", "spiral_dense", "spiral_trim"],
    "control2": ["control_main_w2", "control_both_w2", "control_trim_w2", "control_main_w2b", "control_dense"],
}


def compare(left, right):
    result = {}
    with np.load(left) as a, np.load(right) as b:
        assert set(a.files) == set(b.files) == {"TE", "TM"}
        for pol in ("TE", "TM"):
            x, y = a[pol], b[pol]
            assert x.shape == y.shape == (360,) and np.isfinite(x).all() and np.isfinite(y).all()
            xx, yy = x.reshape(2,180), y.reshape(2,180)
            peak = np.max(abs(yy), axis=1)
            assert np.min(peak)>0
            result[pol] = {"relative_by_frequency": (np.max(abs(xx-yy), axis=1)/peak).tolist(),
                           "equal": bool(np.array_equal(x,y))}
    return result


def score(study, group, destination):
    src, archived = study / "results", study / "archived"
    dense = ("control" if group == "control2" else group) + "_dense"
    serial = "control_main_w2" if group == "control2" else group + "_serial"
    results, failures = {}, {}
    for label in GROUPS[group]:
        try:
            raw = json.loads((src / (label+".json")).read_text())
            actual = src / (label+".npz")
            fx=raw["frequency_execution"]
            completed = raw["completed"]
            bits=raw["quality_gate"]
            assert raw["outcome"]=="returned" and len(completed)==2 and raw["recovery_state"]=="completed"
            assert bits["passed"] and fx["computed_frequencies"]==2
            expected = [3.,3.06] if group=="ring" else ([9.,9.18] if group=="spiral" else [9.,9.5])
            assert sorted(row[0] for row in completed) == expected
            comparisons = dict(fresh_dense=compare(actual,src/(dense+".npz")),
                               fresh_compressed=compare(actual,src/(serial+".npz")),
                               claude_dense=compare(actual,archived/(dense+".npz")))
            original = archived / (label+".npz")
            if original.exists():
                comparisons["claude_same_variant"]=compare(actual,original)
            row = dict(wall=raw["wall_seconds"], first=min(entry[1] for entry in completed),
                       rss_gib=raw["peak_tree_rss_mib"]/1024, mode=fx["mode"], backend=raw["linear_backend"],
                       actual_workers=fx.get("maximum_active_workers",0), booking=fx.get("peak_reserved_gib"),
                       completed=completed, published_by=[
                           "worker" if none_result else ("parent" if fx["mode"]=="parallel" else "serial")
                           for _,_,none_result in completed], gate_passed=bits["passed"],
                       comparisons=comparisons)
            results[label]=row
            print("SCORED",label,json.dumps(row),flush=True)
            assert max(x for c in comparisons.values() for v in c.values() for x in v["relative_by_frequency"])<1e-9
        except Exception as exc:
            failures[label]=repr(exc)
    destination.write_text(json.dumps(dict(group=group, results=results, failures=failures),indent=2))
    if failures:
        raise RuntimeError(failures)


if __name__=="__main__":
    score(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]))
