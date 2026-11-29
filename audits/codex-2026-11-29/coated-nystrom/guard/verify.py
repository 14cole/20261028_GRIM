"""Recompute each guarded and unguarded field discrepancy from its saved reference array."""
import argparse
import json
from pathlib import Path
import numpy as np

here=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("result_folders",type=Path,nargs="+")
args=parser.parse_args()
comparisons=0
for folder in args.result_folders:
    rows=[json.loads(l) for l in (folder/"rows.jsonl").read_text().splitlines()]
    with np.load(folder/"fields.npz") as run:
        for row in rows:
            key="{material}_{mode}_{ratio:g}_d{depth}_{pol}_{route}_{weight:g}".format(**row)
            with np.load(here.parent/"resonance/results"/row["reference_file"]) as ref:
                is_circle=row["reference_file"].startswith("circle")
                assert np.array_equal(run["angles_deg"],ref["angle" if is_circle else "angles_deg"])
                truth=ref[("exact_" if is_circle else "")+row["pol"]]
                error=float(np.max(abs(run[key]-truth))/np.max(abs(truth)))
                assert error==row["field_rel_peak"]
                comparisons+=1
print(f"Verified {comparisons} complex 180-angle field comparisons.")
