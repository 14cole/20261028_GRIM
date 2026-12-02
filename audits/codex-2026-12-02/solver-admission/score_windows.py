"""Validate full published GUI exports and report observed stage and resource changes."""
import json
import sys
from pathlib import Path
from statistics import mean

import numpy as np

root = Path(sys.argv[1])
study = Path(__file__).resolve().parents[1] / "airfoil-frequency-concurrency"
sys.path.insert(0, str(study / "bench"))
sys.path.insert(0, str(study))
from analyze import data
from verify_study import exported, verify

def json_file(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def score(label, reference):
    folder = root / label
    out = verify(folder, reference)
    observation = data(folder)
    setup = json_file(folder / "inputs.json")
    assert setup["source_revision"] == host["baseline" if label.startswith("A") else "candidate"]
    assert setup["requested_max_workers"] is None
    assert out["certification_and_quality_all_pass"] and out["max_normalized_field_change"] <= 1e-8
    assert all(out["per_frequency_mesh_and_backend_matches"].values())
    assert out["count"] == 362 * len(out["ordered_frequencies_ghz"])
    assert all(d["kernel_eval"] == ["native_horner"] for d in observation["frequency_diagnostics"])
    with np.load(folder / "result.grim", allow_pickle=False) as product:
        rows = json.loads(str(product["solver_metadata_json"]))["metadata"]["frequency_metadata"]
    per_frequency = {}
    for row in rows:
        info = row["metadata"]
        freq = str(row["frequency_ghz"])
        plans = [p for p in info.get("experimental_cpu", {}).get("memory_estimates", [])
                 if "requested_angle_batch_size" in p]
        per_frequency[freq] = dict(
            backend=info["linear_backend"], panels=info["panel_count"], order=info["polynomial_degree"],
            actual_dense_batches=info["dense_rhs_batch_count"], max_rhs_columns=info["dense_max_rhs_columns"],
            solve_wall_s=info["runtime_profile"]["wall_seconds"], stages=info["runtime_profile"]["stage_seconds"],
            frequency_grant=info.get("frequency_worker"), plans=plans,
        )
    out.update(tree_cpu_s=observation["cpu_seconds"], intervals=observation["intervals"],
               plans=observation["plans"], published=observation["published"], frequency=per_frequency,
               configured_workers=observation["execution"].get("workers"), budget_cpus=observation["execution"]["cpu_budget"])
    return out

host = json_file(root / "host.json")
labels = sorted(p.name for p in root.iterdir() if p.is_dir() and (p / "result.grim").exists())
assert labels in (["A1", "B1"], ["A1","A2","B1","B2"]), labels
reference = exported(root / "A1")
rows = [score(l, reference) for l in labels]
for row in rows:
    print(row["run"], row["wall_s"], row["sampled_tree_peak_gib"], row["max_normalized_field_change"],
          [(f, v["actual_dense_batches"]) for f, v in row["frequency"].items()])
times = {c:mean(r["wall_s"] for r in rows if r["run"].startswith(c)) for c in ("A","B")}
payload = dict(host=host, runs=rows, mean_wall_s=times, wall_change_pct=100*(times["B"]/times["A"]-1))
(root / "score.json").write_text(json.dumps(payload, indent=2)+"\n")
