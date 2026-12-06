"""Independently compare archived per-channel stages on the same GHOST meshes."""
import argparse
import json
from pathlib import Path

import numpy as np


def events(path):
    with path.open() as source:
        return [json.loads(line) for line in source]


def stages(records):
    latest = None
    found = {}
    for row in records:
        if row["event"] == "mesh":
            latest = row
        elif row["event"] == "channel_success":
            key = (row["degree"], row["pol"], row["panels"])
            if latest is None or latest["panels"] != row["panels"] or key in found:
                raise ValueError(f"Missing or ambiguous mesh at {key}")
            found[key] = (row, latest["digest"])
    return found


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", type=Path, help="Path to per-stage .events.jsonl")
    parser.add_argument("--reference", type=Path, default=Path(__file__).parent / "reference" / "dense.events.jsonl")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    ref = stages(events(args.reference))
    actual = stages(events(args.candidate))
    result = []
    for (degree, pol, panels), (row, mesh_digest) in actual.items():
        target_row, target_digest = ref[degree, pol, panels]
        if mesh_digest != target_digest:
            raise ValueError(f"Different geometry at {(degree, pol, panels)}")
        fields = []
        for logfile in (args.reference, args.candidate):
            base = logfile.name.removesuffix(".events.jsonl")
            path = logfile.with_name(f"{base}.p{degree}.dense.{pol}.{panels}.npz")
            with np.load(path, allow_pickle=False) as archive:
                field = archive["field"]
            if field.shape != (180,) or not np.iscomplexobj(field) or not np.isfinite(field).all():
                raise ValueError(f"Invalid field in {path}")
            fields.append(field)
        target, trial = fields
        error = np.max(abs(trial - target)) / np.max(abs(target))
        result.append(dict(degree=degree, pol=pol, panels=panels,
            digest=mesh_digest, peak_normalized_error=float(error),
            residual=row["residual"], reference_residual=target_row["residual"],
            condition=row["condition"], reference_condition=target_row["condition"]))
    missing = sorted(set(ref) - set(actual))
    score = dict(reference_stages=len(ref), candidate_stages=len(actual), missing=missing, comparisons=result)
    args.out.write_text(json.dumps(score, indent=2) + "\n")
    print(len(result), "matched stages;", len(missing), "missing;",
          "largest normalized difference", max((r["peak_normalized_error"] for r in result), default=None))


if __name__ == "__main__":
    main()
