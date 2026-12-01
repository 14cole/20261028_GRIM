"""Run the checked-out candidate, its shipped library, and compare complete angle fields."""
from pathlib import Path
import json
import os
import subprocess
import sys

import numpy as np

here = Path(__file__).resolve().parent
root = Path.cwd().resolve()
out = root / "windows-results"
out.mkdir(exist_ok=True)
environment = dict(os.environ, PYTHONPATH=str(root / "tools/GHOST"),
                   OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")


def run(*arguments):
    subprocess.run([sys.executable, *map(str, arguments)], env=environment, check=True)


run("-c", "from ghost_backend.twod.assembly.native import near; assert near.available(), 'Missing native near library'")
run("-m", "unittest", "discover", "-s", "tools/GHOST/tests", "-v")
for kl in (2, 30):
    folder = out / f"explore{kl}"
    run(here / "exploratory/exploratory.py", root, folder, kl)
    result = json.loads((folder / "trace.json").read_text())
    assert result["calls"] and result["calls"][0]["max_kl"] >= .999 * kl
    if kl == 30:
        assert result.get("exception") == "FloatingPointError" and "|k|L <= 3" in result["message"]
        assert result["exports"] == 0
    else:
        assert "exception" not in result and result["exports"] > 0

run(here / "bench/bench.py", "--root", root, "--out", out / "strips", "--instrument")
stats = json.loads((out / "strips.json").read_text())
assert stats["ok"] and stats["native_near"] and stats["pairs"] >= 2000
with np.load(out / "strips.npz") as result, np.load(here / "bench/linux-stock-fields.npz") as stock:
    np.testing.assert_array_equal(result["angles"], stock["angles"])
    error = {name: float(np.max(np.abs(result[name] - stock[name])) / np.max(np.abs(stock[name])))
             for name in ("TE", "TM")}
assert max(error.values()) < 1e-8, error
print("Peak-normalized complex field difference from Linux stock", error)
(out / "field_comparison.json").write_text(json.dumps(error, indent=2) + "\n")
