"""Trace the production exploratory runner on a 4 m by 0.01 m PEC rectangle."""
import argparse
import json
from pathlib import Path
import sys
import time

import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("root", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("kl", type=float)
parser.add_argument("--factorization", choices=("dense", "compressed"), default="dense")
args = parser.parse_args()
args.output.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(args.root.resolve() / "tools/GHOST"))
from ghost_backend import run_local_monostatic_exploratory as driver
from ghost_backend.twod.assembly import thin_gap
from ghost_backend.execution.options import cpu_allocation_scope

driver.GEOMETRY_FILE = str(Path(__file__).with_name("rectangle.geo"))
driver.GEOMETRY_UNITS = "meters"
driver.OUTPUT_DIR = str(args.output)
driver.FREQUENCIES_GHZ = [args.kl * 299792458 / (2 * np.pi * 1e9)]
driver.AZIMUTHS_DEG = list(range(0, 360, 2))
driver.MESH_MODE = "geometry"
driver.BASIS_ORDER = 1
driver.MESH_GRADING = False
driver.FACTORIZATION = args.factorization
original = thin_gap.thin_gap_moments
record = {"requested_kl": args.kl, "angles": len(driver.AZIMUTHS_DEG), "factorization_requested": args.factorization, "calls": []}

def counted(obs, src, k, *positional, **keywords):
    lengths = np.maximum(*(np.linalg.norm(p[1] - p[0], axis=1) for p in (obs, src)))
    record["calls"].append({"pairs": len(lengths), "max_kl": float(np.max(lengths * abs(k)))})
    return original(obs, src, k, *positional, **keywords)

thin_gap.thin_gap_moments = counted
existing_exports = set(args.output.rglob("*.grim"))
started = time.perf_counter()
try:
    with cpu_allocation_scope(1):
        driver.main()
except Exception as error:
    record["exception"] = type(error).__name__
    record["message"] = str(error)
record["seconds"] = time.perf_counter() - started
record["exports"] = len(set(args.output.rglob("*.grim")) - existing_exports)
(args.output / "trace.json").write_text(json.dumps(record, indent=2) + "\n")
print(record)
