"""Run a check on the literal 24-sided polygon and log all 360 fields."""
import argparse
from pathlib import Path
import json
from time import perf_counter
import numpy as np
from scipy.special import hankel2
from scipy.linalg import lu_factor,lu_solve
from panelized import panel_operators
from nystrom import smooth
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent)
args=parser.parse_args()
out=args.output
raw=np.load(out/"fields.npz")
reference=raw["polygon_ghost_sub32"]
theta=raw["angles_deg"]
k=2*np.pi*4e9/299792458
vertices=smooth(2*np.pi*np.arange(24)/24,"asymmetric")[0]
d=np.array([np.cos(np.deg2rad(theta)),np.sin(np.deg2rad(theta))])
xy=np.array([[.012,.011],[-.020,-.013]])
strength=np.array([1+.1j,.07-.28j])
analytic=-4j*(strength@np.exp(1j*k*xy@d))
arrays={};records=[]
for p,dep,q in [(2,0,24),(3,0,24),(4,0,24),(6,0,24),(8,0,24),(4,1,24),(4,2,24),(4,3,24),(6,2,24),(6,3,24),(6,2,36)]:
    start=perf_counter()
    A,z,w,normal=panel_operators(vertices,k,p,dep,q)
    assembly=perf_counter()-start
    start=perf_counter()
    inc=np.exp(1j*k*z@d)
    projection=-w[:,None]*inc*1j*k*(normal@d+1)
    lu=lu_factor(A);sol=lu_solve(lu,-inc)
    field=np.sum(projection*sol,axis=0)
    solve=perf_counter()-start
    boundary=hankel2(0,k*np.linalg.norm(z[:,None,:]-xy,axis=2))@strength
    source=lu_solve(lu,boundary)@projection
    res=np.max(np.linalg.norm(A@sol+inc,axis=0)/np.linalg.norm(inc,axis=0))
    key=f"p{p}d{dep}q{q}"
    arrays[key]=field;arrays["source_"+key]=source
    rel=lambda got,ref:float(np.max(abs(got-ref))/np.max(abs(ref)))
    row=dict(p=p,depth=dep,q=q,n=len(z),assembly_s=assembly,lu_and_project_s=solve,
             max_residual=float(res),error_to_GHOST=rel(field,reference),error_to_exact_exterior=rel(source,analytic))
    print(json.dumps(row),flush=True);records.append(row)
    (out/"panelized.json").write_text(json.dumps(records,indent=2))
    np.savez_compressed(out/"panelized_fields.npz",angles=theta,source_exact=analytic,**arrays)
