"""Check archived fields independently of the solve loops and summarize measured gates."""
from pathlib import Path
import json
from statistics import median
import numpy as np

root = Path(__file__).resolve().parent
summary = {}

def over_peak(test, reference):
    return float(np.max(np.abs(test - reference)) / np.max(np.abs(reference)))

def passed(sample):
    return (max(sample["backward"], sample["equilibrated_backward"]) <= 1e-12
            and sample["rel_residual"] <= 1e-6)

for path in sorted((root / "verified").iterdir()):
    doc = json.loads((path / "records.json").read_text())
    fields = np.load(path / "fields.npz")
    table = {}
    for step in (4, 2):
        groups = [r for r in doc["records"] if r["index"] % 2 == 1]
        assert len(groups) == 16
        first, last = [], []
        for record in groups:
            index, pol = record["index"], record["pol"]
            refinements = record[f"step{step}"]["refinements"]
            for item in refinements:
                key = f'{index}_{pol}_{step}_{item["corrections"]}'
                error = over_peak(fields[key], fields[f"direct_{index}_{pol}"])
                assert abs(error - item["field_error_over_peak"]) < 1e-13
            first.append(refinements[0])
            last.append(refinements[-1])
        table[str(16 // step + 1)] = {
            "first_passed": sum(map(passed, first)),
            "last_passed": sum(map(passed, last)),
            "max_corrections_tried": max(q["corrections"] for q in last),
            "first_peak_field_error": max(q["field_error_over_peak"] for q in first),
            "last_peak_field_error": max(q["field_error_over_peak"] for q in last),
            "first_scaled_backward": max(q["equilibrated_backward"] for q in first),
        }
    summary[path.name] = {"gates": table, "timing": {}}
    for mode in ("base", "bank"):
        times = []
        errors = []
        for record in sorted((root / "clean").glob("*/times.json")):
            row = json.loads(record.read_text())
            if row["case"] != path.name or row["mode"] != mode:
                continue
            with np.load(record.parent / "fields.npz") as public:
                assert len(public.files) == 34 and row["n_assembly_calls"] == 34
                for i in range(17):
                    for ch, pol in (("HH", "TM"), ("VV", "TE")):
                        errors.append(over_peak(public[f"{i}_{ch}"], fields[f"direct_{i}_{pol}"]))
            times.append(row)
        if times:
            summary[path.name]["timing"][mode] = {
                "n": len(times),
                "wall_s": [row["elapsed"] for row in times],
                "median_s": median(row["elapsed"] for row in times),
                "median_assembly_s": median(row["assembly"] for row in times),
                "peak_rss_mib": [row["peak_rss_mib"] for row in times],
                "bank_bytes": times[0]["bank_bytes"],
                "max_public_field_error": max(errors),
            }
            if mode == "base":
                assert max(errors) < 1e-12
print(json.dumps(summary, indent=2, allow_nan=False))
