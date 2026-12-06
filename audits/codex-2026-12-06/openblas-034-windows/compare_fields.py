import argparse
import json
from pathlib import Path

import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument("folder", type=Path)
args = parser.parse_args()
def read(suffix):
    return json.loads((args.folder / (suffix + ".json")).read_text())
a, b = read("stock"), read("candidate")
if a["panel_count"] != b["panel_count"] or a["linear_backend"] != b["linear_backend"]:
    raise RuntimeError("Different meshes or reported backends")
with np.load(args.folder/"stock.npz") as stock, np.load(args.folder/"candidate.npz") as candidate:
    errors = {ch: float(np.max(abs(candidate[ch]-stock[ch])) / np.max(abs(stock[ch]))) for ch in ("VV","HH")}
record = {"per_polarization_peak_normalized_field_difference": errors, "threshold": 1e-10,
          "both_certified": a["mesh_convergence_certified"] and b["mesh_convergence_certified"],
          "panels":a["panel_count"], "samples_per_polarization":180}
(args.folder / "field-comparison.json").write_text(json.dumps(record,indent=2)+"\n")
print(json.dumps(record))
if not record["both_certified"] or not all(v <= 1e-10 for v in errors.values()):
    raise RuntimeError("Funded field comparison failed")
