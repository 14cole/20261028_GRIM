"""Alternate fresh processes, record external wall, and compare to two independent GHOST references."""
from pathlib import Path
import json
import os
import subprocess
import sys
from time import perf_counter
import numpy as np
import argparse

here=Path(__file__).resolve().parent
study=here.parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("out",type=Path)
args=parser.parse_args()
args.out.mkdir(exist_ok=False)
result=[]
for case in ("asymmetric","near_gap"):
    for seq,route in enumerate(("lu","guarded","guarded","lu")):
        dest=args.out/(case+"_"+str(seq+1)+"_"+route)
        t0=perf_counter()
        subprocess.run([sys.executable,str(here/"measure.py"),case,route,str(dest)],check=True)
        external=perf_counter()-t0
        row=json.loads((dest/"record.json").read_text())
        row["trial"]=seq+1
        row["process_wall_s"]=external
        if row["status"]=="completed":
            with np.load(dest/"fields.npz") as fields:
                errors={}
                for suffix in ("s128","s32_p2"):
                    with np.load(study/"reference"/f"{case}_{suffix}.npz") as ref:
                        assert np.array_equal(fields["angles_deg"],ref["angles_deg"])
                        errors[suffix]={p:float(np.max(abs(fields[p]-ref[p]))/np.max(abs(ref[p]))) for p in ("TE","TM")}
                row["reference_errors"]=errors
                source=study/"adaptive"/"results"/(case+"_1e-3_r1")/"fields.npz"
                with np.load(source) as f:
                    last=max(int(key.split("_")[0]) for key in f if key.endswith("_TE"))
                    row["error_vs_frozen_selector_fields"]={p:float(np.max(abs(fields[p]-f[f"{last}_{p}"]))/np.max(abs(f[f"{last}_{p}"]))) for p in ("TE","TM")}
        result.append(row)
        (args.out/"summary.json").write_text(json.dumps(result,indent=2)+"\n")
        print(case,route,seq+1,row["status"],round(external,2),row.get("times_cumulative_s"),flush=True)
