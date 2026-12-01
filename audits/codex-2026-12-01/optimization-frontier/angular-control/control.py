"""Cross-check incident phase factoring on a tilted, asymmetric, lossy penetrable body."""
import argparse
import json
import os
from pathlib import Path
import resource
import sys
from types import SimpleNamespace
import time

start = time.monotonic()
p = argparse.ArgumentParser()
p.add_argument("root", type=Path)
p.add_argument("method", choices=("fixed","automatic","edges"))
p.add_argument("origin", choices=("origin","moved"))
p.add_argument("output", type=Path)
args=p.parse_args()
for key in ("OMP_NUM_THREADS","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS"):
    os.environ[key]="1"
sys.path.insert(0,str(args.root/"tools/GHOST"))
import numpy as np
from ghost_backend.geometry.io import parse_geometry, build_geometry_snapshot
from ghost_backend.twod.assembly.kernels import incident_loads
from ghost_backend.twod.assembly.native import near
from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_monostatic_rcs_2d_certified

def low_level(mesh, mask):
    try:
        u,d=incident_loads(mesh,9.3,[0.,32.],element_mask=mask)
        return dict(shapes=[x.shape for x in (u,d)],norms=[float(np.linalg.norm(x)) for x in (u,d)])
    except Exception as exc:
        return dict(error=type(exc).__name__,message=str(exc))

if args.method == "edges":
    empty=SimpleNamespace(elements=[],nodes=[])
    el=SimpleNamespace(node_ids=(0,1),p0=np.array([0.,1.]),p1=np.array([1.,1.]),
                         center=np.array([.5,1.]),normal=np.array([0.,1.]),length=1.)
    one=SimpleNamespace(elements=[el],nodes=[(0.,1.),(1.,1.)])
    args.output.with_suffix(".json").write_text(json.dumps(dict(empty=low_level(empty,None),
                        all_masked=low_level(one,[False]),wrong_mask=low_level(one,[])),indent=2)+"\n")
    sys.exit()

translation=np.array([13.25,-27.5]) if args.origin=="moved" else np.zeros(2)
t=-2*np.pi*np.arange(145)/144
r=.038*(1+.14*np.sin(2*t+.4)+.11*np.cos(3*t-.7))
pts=np.column_stack((r*np.cos(t),r*.71*np.sin(t)))
alpha=.58
pts=pts@np.array([[np.cos(alpha),np.sin(alpha)],[-np.sin(alpha),np.cos(alpha)]])+translation
pts[-1]=pts[0]
subdivisions=2 if args.method=="automatic" else 16
lines=["Title: independent single lossy dielectric with asymmetric lobes","Segment: Magnetic 3",f"properties: 3 {subdivisions} 0 1 0"]
for a,b in zip(pts,pts[1:]):
    lines.append(" ".join(format(x,".17g") for x in [*a,*b]))
geo="\n".join(lines+["IBCS_Resistances:","","Dielectrics:","1 2.6 -0.12 1.12 -0.02",""])
args.output.with_suffix(".geo").write_text(geo)
snapshot=build_geometry_snapshot(*parse_geometry(geo))
f=2.45
angles=np.linspace(-87.5,102.5,241)
angles+=.08*np.sin(.27*np.arange(241))
record={"method":args.method,"translation":translation.tolist(),"GHz":f,"angles":len(angles),"native_linux":near.available()}
try:
    solve=solve_monostatic_rcs_2d_certified if args.method=="automatic" else solve_monostatic_rcs_2d
    options=dict(factorization="dense",assembly_threads=1,blas_threads=1)
    if args.method=="fixed": options["basis_order"]=1
    out=solve(snapshot,[f],angles.tolist(),geometry_units="meters",execution_options=options)
    m=out["metadata"]
    for k in ("panel_count","linear_backend","polynomial_degree","mesh_convergence_certified","published_mesh","residual_norm_max","sweep_compression","solver_method"):
        if k in m: record[k]=m[k]
    record["passed"]=m["quality_gate"]["passed"]
    record["fields"]=len(out["co_solved_samples"]["HH"])
    fields={p:np.array([complex(row["rcs_amp_real"],row["rcs_amp_imag"]) for row in rows]) for p,rows in out["co_solved_samples"].items()}
    np.savez(args.output.with_suffix(".npz"),angles=angles,**fields)
except Exception as exc:
    record["failure"]=str(exc)
record["seconds"]=time.monotonic()-start
record["peak_mib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
args.output.with_suffix(".json").write_text(json.dumps(record,indent=2,default=str)+"\n")
print(json.dumps({k:record[k] for k in ("method","translation","passed","panel_count","seconds","failure") if k in record}),flush=True)
