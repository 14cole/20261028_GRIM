"""Time a real GHOST job, score all stored field angles, and keep the exit status."""
import json
import os
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
import psutil

study = Path(__file__).resolve().parent
product, out = map(lambda arg: Path(arg).resolve(), sys.argv[1:3])
tol = 1e-10

# Reproduce the two-physical-core grant even if this native VM exposes more.
allowed = sorted(os.sched_getaffinity(0))
representatives = {}
for cpu in allowed:
    topology = Path(f"/sys/devices/system/cpu/cpu{cpu}/topology")
    key = tuple((topology/name).read_text().strip() for name in ("physical_package_id", "core_id"))
    representatives.setdefault(key, cpu)
if len(representatives) < 2:
    raise RuntimeError(f"Two distinct physical cores required, found {representatives}")
os.sched_setaffinity(0, list(representatives.values())[:2])
(out/"cpu-grant.json").write_text(json.dumps({"allowed": allowed, "granted": sorted(os.sched_getaffinity(0))}))

def job(name, script, arguments):
    prefix = out/name
    env = {**os.environ, "GHOST_QUALIFICATION_TRACE": str(prefix.with_suffix(".blas.jsonl"))}
    cmd = [sys.executable, str(study/"qualified_run.py"), str(study/script),
           str(product), str(study/"case.geo"), "15", str(prefix), *arguments]
    start = time.monotonic()
    peak = 0
    with prefix.with_suffix(".stdout.txt").open("w") as stdout, prefix.with_suffix(".stderr.txt").open("w") as stderr:
        with subprocess.Popen(cmd, stdout=stdout, stderr=stderr, env=env) as child:
            root = psutil.Process(child.pid)
            while child.poll() is None:
                try:
                    procs = [root, *root.children(recursive=True)]
                except psutil.NoSuchProcess:
                    procs = []
                total = 0
                for proc in procs:
                    try:
                        total += proc.memory_info().rss
                    except psutil.NoSuchProcess:
                        pass
                peak = max(peak, total)
                time.sleep(0.1)
    stats = dict(returncode=child.returncode, wall_seconds=time.monotonic()-start, peak_tree_bytes=peak)
    prefix.with_suffix(".process.json").write_text(json.dumps(stats, indent=2))
    print(f"{name} process: {stats}", flush=True)
    if child.returncode:
        raise SystemExit(f"{name} failed with process return code {child.returncode}")
    meta = json.loads(prefix.with_suffix(".json").read_text())
    trace = [json.loads(t) for t in prefix.with_suffix(".blas.jsonl").read_text().splitlines()]
    return meta, trace

def compare(name, key):
    with np.load(study/"reference"/name) as ref, np.load(out/name) as result:
        a, b = ref[key], result[key]
    if a.shape != (180,) or a.shape != b.shape or not np.all(np.isfinite(b)) or np.max(np.abs(a)) == 0:
        raise ValueError(f"{name} requires 180 finite complex field samples")
    return float(np.max(np.abs(a-b)) / np.max(np.abs(a)))

def write_scores(name, scores):
    (out/name).write_text(json.dumps(scores, indent=2))
    print(json.dumps(scores), flush=True)
    if not scores or max(scores.values()) > tol:
        raise SystemExit("Field differs from the archived reference")

m, _ = job("fixed", "fixed_channel.py", ["--budget", "13", "--mode", "dense"])
if m["panel_count"] != 4228 or not m["quality_gate"]["passed"]:
    raise SystemExit("Fixed-mesh job did not publish the expected qualified TE field")
write_scores("fixed_error.json", {"fixed.npz": compare("fixed.npz", "TE")})

meta, trace = job("dense", "inner.py", ["--budget", "13", "--mode", "dense", "--dump-every", "0"])
if meta["outcome"] != "raised" or meta["error"] != "MemoryError" or not all(
    s in meta["message"] for s in ("18.85 GiB", "34966 DOFs", "13.00 GiB")
):
    raise SystemExit(f"Unexpected solver outcome {meta['outcome']} {meta.get('message')}")
returns = [e for e in trace if e["event"] == "lu_return" and e["shape"] == [23319, 23319]]
if len(returns) < 2:
    raise SystemExit("Missing LU completion for the two 23,319-unknown base fields")
fields = sorted((study/"reference").glob("dense.*.npz"))
if len(fields) != 11 or {p.name for p in fields} != {p.name for p in out.glob("dense.*.npz")}:
    raise SystemExit("Completed mesh/degree/polarization set differs from the 11 archived fields")
write_scores("stage_errors.json", {p.name: compare(p.name, "field") for p in fields})
