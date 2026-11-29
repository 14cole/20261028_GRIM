"""Recompute all comparisons from the archived complex fields and diagnostics."""
import json
from pathlib import Path

import numpy as np

results = Path(__file__).resolve().parent / "results"
polarizations = ("TE", "TM")


def record(key):
    return json.loads((results / f"{key}.json").read_text())


def fields(key):
    with np.load(results / f"{key}.npz") as a:
        return {pol: a[pol] for pol in polarizations}


def difference(test, reference):
    return {pol: float(np.max(abs(test[pol] - reference[pol])) /
                       np.max(abs(reference[pol]))) for pol in polarizations}


def transparency(key):
    with np.load(results / f"{key}.npz") as a:
        return difference({p: a[p] for p in polarizations},
                          {p: a["exact_" + p] for p in polarizations})


def midpoint_error(lo, mid, hi):
    lo, mid, hi = [fields(key) for key in (lo, mid, hi)]
    avg = {pol: (lo[pol] + hi[pol]) / 2 for pol in polarizations}
    return difference(mid, avg)


summary = {"square": {}, "midpoint_smoothness": {}, "circle": {}}
for path in sorted([*results.glob("core_e*.json"), *results.glob("outer_e*.json")]):
    key = path.stem
    mode, mat, ratio, depth, order = key.split("_")
    r = record(key)
    candidates = sorted(results.glob(f"ghost_{mode}_{mat}_{ratio}_s*_p2.npz"),
                        key=lambda p: int(p.stem.split("_")[-2][1:]))
    case = {"ghz": r["ghz"], "diagnostics": r["diagnostics"]}
    if candidates:
        ref = candidates[-1].stem
        case["reference"] = ref
        case["field_error_vs_finest_available_reference"] = difference(fields(key), fields(ref))
        if len(candidates) > 1:
            prev = candidates[-2].stem
            case["preceding_reference"] = prev
            case["difference_of_two_finest_reference_fields"] = difference(fields(prev), fields(ref))
    summary["square"][key] = case

for material, sub in [("vacuum", 96), ("lossless", 48)]:
    for tag, template in [("GHOST", f"ghost_core_e{material}_r{{}}_s{sub}_p2"),
                          ("Nystrom", f"core_e{material}_r{{}}_d4_p5")]:
        summary["midpoint_smoothness"][f"{material}_{tag}"] = midpoint_error(
            *[template.format(r) for r in ("0.9999", "1", "1.0001")])
for path in sorted(results.glob("circle*.json")):
    r = record(path.stem)
    err = transparency(path.stem)
    assert err == r["rel_peak_field_error"]
    summary["circle"][path.stem] = {"ghz": r["freq"], "normed_peak_error": err,
                                    "diagnostics": r["diagnostics"]}
(results / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
