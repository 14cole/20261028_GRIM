"""Reproduce two alternating pairs and separate diagnostic runs on an idle machine."""
import argparse
import json
from pathlib import Path
import platform
import shutil
import statistics
import subprocess
import sys
import time

import numpy as np
import scipy

p = argparse.ArgumentParser()
p.add_argument("main", type=Path)
p.add_argument("out", type=Path)
p.add_argument("--case", choices=["regional","airfoil"], required=True)
p.add_argument("--cores", type=int, default=4)
a = p.parse_args()
here = Path(__file__).resolve().parent
main = a.main.resolve()
out = a.out.resolve()
out.mkdir(parents=True, exist_ok=True)
candidate = out / "overlay"
shutil.copytree(main / "tools/GHOST", candidate / "tools/GHOST")
subprocess.run([sys.executable, here / "build_candidate.py", candidate], check=True)
if a.case == "regional":
    geo, freq, units = here / "regional.geo", 6, "meters"
else:
    geo, freq, units = main / "airfoil.geo", 4, "inches"
if a.case == "airfoil":
    shutil.copy(geo, out / "input.geo")
started = time.perf_counter()
rows = []
for i, (name, instrument) in enumerate([("stock",False),("candidate",False),("candidate",False),("stock",False),("stock",True),("candidate",True)]):
    prefix = out / f"{i}_{name}"
    t = time.perf_counter()
    subprocess.run([sys.executable, here / "job.py", main if name == "stock" else candidate, geo, str(freq), prefix, "--cores", str(a.cores), "--units", units]+(["--instrument"] if instrument else []), check=True)
    rec = json.loads(prefix.with_suffix(".json").read_text())
    rec.update(process_seconds=time.perf_counter()-t, variant=name, instrument=instrument)
    with np.load(out / "0_stock.npz") as ref, np.load(prefix.with_suffix(".npz")) as got:
        rec["field_errors"] = {pol: {"peak_relative": float(np.max(np.abs(got[pol]-ref[pol]))/np.max(abs(ref[pol]))), "bit_identical": bool(got[pol].tobytes()==ref[pol].tobytes())} for pol in ref}
    rows.append(rec)
summary = {"geometry": str(geo), "GHz":freq, "units":units, "platform":platform.platform(), "python":sys.version, "numpy":np.__version__, "scipy":scipy.__version__, "cores":a.cores, "runs":rows}
(out / "summary.json").write_text(json.dumps(summary, indent=2)+"\n")
for name in ("stock","candidate"):
    jobs = [row["process_seconds"] for row in rows if row["variant"] == name and not row["instrument"]]
    print(name, "fresh seconds", jobs, "median", statistics.median(jobs))
shutil.rmtree(candidate)
