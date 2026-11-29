"""Verify every tabulated field discrepancy directly from its archived angle-by-angle array."""
from pathlib import Path
import argparse
import json
import numpy as np
from transmission import DEGREES,relative

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("root",type=Path,nargs="?",default=Path(__file__).parent)
root=parser.parse_args().root
jobs=[]
r=root/"results"
for name,row in json.loads((r/"results.json").read_text()).items():
    if name.startswith("circle") or name.startswith("polygon"):
        case,pol,ghz,*tail=name.split("_")
        ref=f"mie_{pol}_{ghz}" if case=="circle" else f"ghost_{pol}_32"
        jobs.append((r,name,r,ref,row["field_error"]))
c=root/"corner-results"
for name,row in json.loads((c/"results.json").read_text()).items():
    pol=name.split("_")[0]
    jobs.append((c,name,r,f"ghost_{pol}_32",row["error"]))
f=root/"fine-results"
for name,row in json.loads((f/"results.json").read_text()).items():
    if name.startswith("fine"):
        pol=name.split("_")[1]
        jobs.append((f,name,f,f"ghost_4_{pol}",row["error"]))
for location,name,reference,label,score in jobs:
    with np.load(location/"fields.npz") as x,np.load(reference/"fields.npz") as y:
        assert np.array_equal(x["angles_degrees"],DEGREES)
        assert np.array_equal(y["angles_degrees"],DEGREES)
        assert relative(x[name],y[label])==score
print(f"Verified all {len(jobs)} saved complex field comparisons at all {len(DEGREES)} angles.")
