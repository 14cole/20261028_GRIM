"""Summarize passed and incomplete hosted runs from the downloaded artifact."""
import json
from pathlib import Path
import sys

import numpy as np


def read_json(path):
    return json.loads(path.read_text()) if path.exists() else None


def summarize_run(study, out, name):
    meta = read_json(out/f"{name}.json") or {}
    trace_path = out/f"{name}.blas.jsonl"
    trace = [json.loads(line) for line in trace_path.read_text().splitlines()] if trace_path.exists() else []
    provider = next((item for item in trace if item["event"] == "verified_provider"), {})
    enters = [item["shape"][0] for item in trace if item["event"] == "lu_enter"]
    returns = [item["shape"][0] for item in trace if item["event"] == "lu_return"]
    files = sorted((study/"reference").glob("dense.*.npz" if name == "dense" else "fixed.npz"))
    scores = {}
    missing = []
    for source in files:
        result = out/source.name
        if not result.exists():
            missing.append(source.name)
            continue
        column = "field" if name == "dense" else "TE"
        with np.load(source) as reference, np.load(result) as candidate:
            a, b = reference[column], candidate[column]
            if a.shape != (180,) or b.shape != a.shape or not np.all(np.isfinite(b)):
                raise ValueError(f"Unexpected angle set: {source.name}")
            scores[source.name] = float(np.max(np.abs(a-b))/np.max(np.abs(a)))
    report = {
        "process": read_json(out/f"{name}.process.json"),
        "outcome": meta.get("outcome"), "error": meta.get("error"), "message": meta.get("message"),
        "condition_est_max": meta.get("condition_est_max"), "residual_norm_max": meta.get("residual_norm_max"),
        "quality_gate": meta.get("quality_gate"), "scipy_zgetrf_provider": provider.get("blas"),
        "provider_sha256": provider.get("sha256"), "lu_enter_sizes": enters, "lu_return_sizes": returns,
        "errors_per_field": scores, "missing_fields": missing,
    }
    return report


if __name__ == "__main__":
    out = Path(sys.argv[1])
    study = Path(__file__).resolve().parent
    rows = read_json(out/"lscpu.json")
    cpu = next(r["data"] for r in rows["lscpu"] if r["field"] == "Model name:")
    result = {"cpu":cpu, "fixed":summarize_run(study,out,"fixed"), "dense":summarize_run(study,out,"dense")}
    print(json.dumps(result, indent=2, allow_nan=False))
