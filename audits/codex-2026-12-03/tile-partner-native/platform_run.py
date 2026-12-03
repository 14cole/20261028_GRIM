"""Windows real material comparison, or Linux ABBA default Compressed path control."""
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time
import numpy as np

fixture = Path(__file__).resolve().parent
baseline, candidate, dest = map(lambda p: Path(p).resolve(), sys.argv[1:])
dest.mkdir(parents=True, exist_ok=True)
small = sys.platform.startswith("linux")
runs = []
errors = {}

def run(name, repo, geo, budget, far, backend="compressed"):
    output = dest/name
    cmd = [sys.executable, str(fixture/"job.py"), str(repo), str(fixture/"ref"/geo),
           str(output),backend,str(budget),far]
    stamp = time.perf_counter()
    subprocess.run(cmd, check=True, env=dict(os.environ, OPENBLAS_NUM_THREADS="2", MKL_NUM_THREADS="2", OMP_NUM_THREADS="2"))
    seconds = time.perf_counter()-stamp
    row = dict(name=name, process_wall_s=seconds, **json.loads(output.with_suffix(".json").read_text()))
    runs.append(row)
    op = row["reloads"]
    if op:
        assert len(op)==1, op
        c = op[0]
        if c.get("loaded"):
            assert c["allowance"] >= c["retained_bytes"] and c["spool_bytes"] > 0
            assert c["first_requested"] == c["spool_bytes"] and c["nonincreasing"]
            assert c["ledger_calls"] == c["tile_count"]+1
        assert len(c["release_ms"]) == (1 if repo==candidate and c["retained_bytes"]<=c["allowance"] else 0)
    return row

def compare(ref, value):
    with np.load(ref) as a, np.load(value) as b:
        assert set(a.files)==set(b.files)=={"TE","TM"}
        ans={}
        for k in ("TE","TM"):
            assert a[k].shape==b[k].shape==(180,)
            ans[k]=float(np.max(abs(a[k]-b[k]))/np.max(abs(a[k])))
        return ans

def complete():
    for r in runs:
        if r["outcome"] != "published":
            continue
        file = dest/(r["name"]+".npz")
        if small:
            peers = {"baseline":dest/"base-0.npz"}
        else:
            peers = {"archived_dense":fixture/"ref/dense-2999.npz",
                     "archived_compressed":fixture/"ref/compressed-2999.npz",
                     "windows_dense":dest/"dense.npz"}
        errors[r["name"]] = {k:compare(p,file) for k,p in peers.items()}
        assert max(v for errs in errors[r["name"]].values() for v in errs.values()) <= 1e-9
    (dest/"all.json").write_text(json.dumps(dict(runs=runs,errors=errors),indent=2))

if small:
    order = [baseline,candidate,candidate,baseline, candidate,baseline,baseline,candidate]
    for i,repo in enumerate(order):
        label="base" if repo==baseline else "cand"
        r=run(f"{label}-{i}",repo,"small.geo",9,"default")
        assert r["outcome"]=="published" and r["gate"] and len(r["reloads"])==1 and r["reloads"][0]["loaded"], r
else:
    for label,repo in (("base",baseline),("cand",candidate)):
        r=run(label+"-tight",repo,"diel3000.geo",1.125,"verified_cur")
        assert not r["platform_heap_release_supported"]
    if any(r["outcome"]!="published" or not r["reloads"] for r in runs):
        for label,repo in (("base",baseline),("cand",candidate)):
            r=run(label+"-funded",repo,"diel3000.geo",9,"verified_cur")
            assert r["outcome"]=="published" and r["gate"] and r["reloads"][0]["loaded"]
    r=run("dense",baseline,"diel3000.geo",9,"default","dense")
    assert r["outcome"]=="published" and r["gate"] and r["panels"]==2999
    assert not r["reloads"]
complete()
