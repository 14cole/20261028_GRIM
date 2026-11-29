"""Summarize exact held-out tests with the same two tones for the anchor-density comparison."""
import argparse
import json
from pathlib import Path
from statistics import median


def summarize(path):
    rows = json.loads(path.read_text())
    report = {}
    cases = (
        ("narrow", [2.45, 2.65], 96),
        ("narrow", [2.45, 2.65], 384),
        ("narrow", [2.5, 2.7], 96),
        ("narrow", [2.5, 2.7], 384),
        ("narrow5", [2.45, 2.65], 96),
        ("local", [2.495, 2.505], 96),
        ("local", [2.495, 2.505], 192),
        ("wide", [4.5, 9.5], 96),
        ("wide", [4.5, 9.5], 384),
    )
    for band, tones, rank in cases:
        records = []
        public = []
        for channel in ("VV", "HH"):
            plan = rows["projections"][f"{band}_{channel}"]
            for tone in tones:
                tests = plan["tests"][str(tone)]
                records.append(next(test for test in tests if test["r"] == rank))
                public.append(rows["reference"][f"{tone:g}-{channel}"])
        ranges = {
            key: max(test[key] for test in records)
            for key in (
                "relative_residual_max", "physical_backward_max", "equilibrated_backward_max",
                "worst_relative_current_error", "peak_normalized_complex_field_error",
            )
        }
        report[f"{band} {tones} rank {rank}"] = {
            **ranges,
            "columns_passing": sum(test["passing_columns"] for test in records),
            "columns": len(records) * 180,
            "median_reduced_solve_and_validation_s": median(
                test["project_lstsq_reconstruct_s"] + test["independent_check_projection_s"]
                for test in records
            ),
            "median_direct_factor_init_and_solve_s": median(
                ref["dense_constructor_s"] + ref["direct_solve_and_check_s"] for ref in public
            ),
        }
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result_json", type=Path)
    print(json.dumps(summarize(parser.parse_args().result_json), indent=2))
