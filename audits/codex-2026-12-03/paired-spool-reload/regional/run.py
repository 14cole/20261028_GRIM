"""Bounded same-host paired TM reload experiment on the exact public two-shell fixture."""
import argparse
import json
import math
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
import psutil

HERE=Path(__file__).resolve().parent
BASE="b78da1fb830657bbc7eb55b3f19b343a4c6eec63"
CAND="cee12dacabe85c145a142050e3a20168aa7b3ef7"


def field_errors(candidate, reference):
    with np.load(candidate) as left,np.load(reference) as right:
        assert set(left.files)==set(right.files)=={"TE","TM"}
        return {p:float(np.max(abs(left[p]-right[p]))/np.max(abs(right[p]))) for p in ("TE","TM")}


def main():
    p=argparse.ArgumentParser()
    for arg in ("baseline","candidate","claude","output"):
        p.add_argument(arg,type=Path)
    p.add_argument("--gap-only",action="store_true",help="Run the prespecified 1.71875 GiB follow-up with same-host controls")
    p.add_argument("--compare-gap",action="store_true",help="Repeat only the narrow pair and compare the complex arrays directly")
    args=p.parse_args()
    a,b,donor,out=[path.resolve() for path in (args.baseline,args.candidate,args.claude,args.output)]
    source=donor/"audits/claude-2026-12-01/sparse-assembly"
    geom=source/"inputs/two_shells.geo"
    archive=source/"results/time_shells_shipping_1.npz"
    out.mkdir(exist_ok=False)
    for repo, expected in [(a,BASE),(b,CAND)]:
        assert subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()==expected
    observations={}
    report=dict(base=BASE,candidate=CAND,
        hardware=dict(physical=psutil.cpu_count(logical=False),logical=psutil.cpu_count(),ram_gib=psutil.virtual_memory().total/2**30),
        runs=observations)
    print("HOST",json.dumps(report["hardware"]),flush=True)
    def attempt(name,root,limit,method="compressed"):
        prefix=out/name
        start=time.monotonic()
        proc=subprocess.Popen([sys.executable,str(HERE/"solve.py"),str(root),str(geom),str(prefix),method,str(limit)])
        monitor=psutil.Process(proc.pid)
        peak=0
        while proc.poll() is None:
            try:
                rss=0
                for sub in [monitor,*monitor.children(recursive=True)]:
                    try: rss+=sub.memory_info().rss
                    except (psutil.NoSuchProcess,psutil.AccessDenied): pass
                peak=max(peak,rss)
            except psutil.NoSuchProcess:
                pass
            if time.monotonic()-start>350:
                proc.kill();proc.wait()
                raise TimeoutError(f"{name} exceeded 350 s")
            time.sleep(.08)
        assert proc.returncode==0,(name,proc.returncode)
        record=json.loads(prefix.with_suffix(".json").read_text())
        record.update(wall_s=time.monotonic()-start,peak_tree_gib=peak/2**30)
        if record["outcome"]=="published":
            references={"historical_hierarchical":archive,"fresh_dense":out/"dense.npz","funded_compressed":out/"baseline_funded.npz"}
            if name.startswith("candidate_"):
                references["matched_baseline"] = out/(name.replace("candidate_","baseline_",1)+".npz")
            record["errors"]={key:field_errors(prefix.with_suffix(".npz"),path)
                              for key,path in references.items() if path.exists()}
            assert record["panels"]==2784 and all(v<1e-8 for d in record["errors"].values() for v in d.values()),record
        observations[name]=record
        (out/"scalar.json").write_text(json.dumps(report,indent=2)+"\n")
        print("REGIONAL",name,json.dumps(record,default=str),flush=True)
        return record

    if args.compare_gap:
        stock=attempt("baseline_gap",a,1.71875)
        patched=attempt("candidate_gap",b,1.71875)
        assert stock["outcome"]==patched["outcome"]=="published"
        print("MATCHED_FIELDS",json.dumps(patched["errors"]["matched_baseline"]),flush=True)
        return
    dense=attempt("dense",a,9.,"dense")
    baseline=attempt("baseline_funded",a,9.)
    if args.gap_only:
        assert dense["outcome"]==baseline["outcome"]=="published"
        attempt("baseline_gap",a,1.71875)
        attempt("candidate_gap",b,1.71875)
        return
    candidate=attempt("candidate_funded",b,9.)
    assert dense["outcome"]==baseline["outcome"]==candidate["outcome"]=="published"
    for data in (baseline,candidate):
        assert [(p["polarization"],p["oracle"].rsplit(".",1)[-1]) for p in data["pairs"]]==[("TE","PairedOracle")]
        assert [(r["polarization"],r["outcome"]) for r in data["reloads"]]==[("TM","loaded")]
    # Preset estimator for locating the transition: initial measured charged residency plus the first exact
    # reload request, rounded down to the next 1/64 GiB. The second pair is run only if the first misses.
    r=baseline["reloads"][0]
    check=r["initial_check"]
    charged=check["stable_reservation_gib"]-check["limits_gib"]["stable_reservation"]
    predicted=charged+r["first_request_bytes"]/2**30
    tight=max(.25,math.floor((predicted-.012)*64)/64)
    report.update(predicted_stock_reload_gib=predicted,tight_budget=tight)
    def pair_test(label,amount):
        x=attempt("baseline_"+label,a,amount);y=attempt("candidate_"+label,b,amount)
        return x["outcome"], y["outcome"]
    left,right=pair_test("tight",tight)
    if (left,right)!=("refused","published"):
        second=max(.20,tight+(.046875 if left=="refused" else -.046875))
        if second!=tight:
            pair_test("neighbor",second)
    pair_test("underfunded",.20)
    print("SUMMARY",json.dumps({n:[v["outcome"],round(v["wall_s"],2),round(v["peak_tree_gib"],3),v.get("message")]
                               for n,v in observations.items()}),flush=True)


if __name__=="__main__":
    main()
