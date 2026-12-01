"""Measure complete certified jobs and P2/P3 factorization costs. Optional matrix capture is untimed."""
import argparse
import json
import os
from pathlib import Path
import sys
import time

import numpy as np
import scipy.linalg as la
from scipy.sparse import save_npz

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("root", type=Path)
parser.add_argument("fixture", choices=["coating","slab"])
parser.add_argument("frequency", type=float)
parser.add_argument("output", type=Path)
parser.add_argument("--capture", action="store_true")
parser.add_argument("--project", action="store_true")
args=parser.parse_args()
args.output.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(args.root.resolve() / "tools/GHOST"))
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.execution.options import cpu_allocation_scope, efficient_defaults
from ghost_backend.twod import solver
from ghost_backend.twod.assembly import polynomial_pair
from ghost_backend.runs.quality import accuracy_target_policy
if args.project or args.capture:
    os.environ["GHOST_POLYNOMIAL_PAIR"]="auto"

def segment(name,kind,props,vertices):
    lines=[f"Segment: {name} {kind}",f"properties: {props}"]
    for a,b in zip(vertices,vertices[1:]+vertices[:1]):
        lines.append(" ".join(str(n) for n in (*a,*b)))
    return "\n".join(lines)

outer=[(-.24,-.12),(.19,-.15),(.26,-.035),(.21,.13),(-.035,.16),(-.22,.1)]
core=[(-.18,-.08),(.12,-.095),(.2,-.035),(.14,.085),(-.04,.107),(-.17,.065)]
text="Title: asymmetric body\n"+segment("shell",3,"3 -21 0 1 0",outer[::-1])+"\n"
if args.fixture=="coating":
    text+=segment("core",4,"4 -21 0 1 0",core[::-1])+"\n"
text+="IBCS_Resistances:\n\nDielectrics:\n1 2.1 -0.12 1.04 -0.02\n"
(args.output/"input.geo").write_text(text)
snap=build_geometry_snapshot(*parse_geometry(text))
events=[]
orig=la.lu_factor
def timed_lu(a,*args,**kwargs):
    n=len(a)
    start=time.perf_counter()
    value=orig(a,*args,**kwargs)
    events.append({"n":n,"seconds":time.perf_counter()-start})
    return value
la.lu_factor=timed_lu
if args.capture:
    from ghost_backend.linalg.dense import DenseFactor
    original_solve=DenseFactor.solve
    def capture_solve(self,rhs):
        fine=args.output/"fine.npy"
        if fine.exists() and not (args.output/"rhs.npy").exists() and rhs.ndim==2 and rhs.shape[1]==180:
            n=len(np.load(fine,mmap_mode="r"))
            from scipy.sparse import load_npz
            coarse_path=args.output/"coarse_rhs.npy"
            if not coarse_path.exists() and rhs.shape[0]==load_npz(args.output/"embed.npz").shape[1]:
                np.save(coarse_path,rhs)
            if rhs.shape[0]==n:
                # The TE factor is the first fine factor; require its unscaled
                # original coefficients to match the capture before using rhs.
                match=np.allclose(self.a,np.load(fine,mmap_mode="r"),rtol=1e-12,atol=1e-14)
                if match: np.save(args.output/"rhs.npy",rhs)
        return original_solve(self,rhs)
    DenseFactor.solve=capture_solve
    original_projection=polynomial_pair.project_dense
    def capture(matrix,p,*call_args,**kwargs):
        if not (args.output/"fine.npy").exists():
            np.save(args.output/"fine.npy",matrix)
            save_npz(args.output/"embed.npz",p)
        return original_projection(matrix,p,*call_args,**kwargs)
    polynomial_pair.project_dense=capture
start=time.perf_counter()
with cpu_allocation_scope(1):
    result=solver.solve_monostatic_rcs_2d_certified(geometry_snapshot=snap, frequencies_ghz=[args.frequency],
           elevations_deg=list(range(0,360,2)),geometry_units="meters",
           mesh_convergence_policy=accuracy_target_policy("standard"),
           execution_options=dict(efficient_defaults(), assembly_threads=1,blas_threads=1,factorization="dense"))
duration=time.perf_counter()-start
meta=result["metadata"]
np.savez(args.output/"fields.npz",**{channel:np.array([complex(row["rcs_amp_real"],row["rcs_amp_imag"]) for row in result["co_solved_samples"][label]]) for label,channel in (("VV","TE"),("HH","TM"))})
out={"time":duration,"profile":meta.get("runtime_profile"),"adaptive":meta.get("adaptive_mesh"),"events":events,"certified":meta.get("mesh_convergence_certified")}
(args.output/"result.json").write_text(json.dumps(out,default=str,indent=2))
print(duration, [(r['n'],round(r['seconds'],3)) for r in events],(out["adaptive"] or {}).get('used'),flush=True)
