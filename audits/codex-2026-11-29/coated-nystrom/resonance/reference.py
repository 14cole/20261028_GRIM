"""Independent square-core reference solves through the GHOST numerical entry point."""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
from scan import core, outer, angles, mode_frequency

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("checkout",type=Path)
p.add_argument("material",choices=["vacuum","lossless","lossy"])
p.add_argument("mode",choices=["core","outer"])
p.add_argument("sub",type=int)
p.add_argument("--order",type=int,default=2)
p.add_argument("--ratios",nargs="+",type=float,default=[.98,1.,1.02])
args=p.parse_args()
sys.path.insert(0,str(args.checkout.resolve()/"tools/GHOST"))
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d

eps={"vacuum":1.,"lossless":2.25,"lossy":2.25-.0225j}[args.material]
out=Path(__file__).resolve().parent/"results";out.mkdir(exist_ok=True)
# For a vacuum coating, *remove the fictitious outer interface entirely*.
loops=[(2,"metal",core,0)] if args.material=="vacuum" else [(3,"outside",outer,1),(4,"metal",core,1)]
ll=["Title: Square core exact-domain frequency response"]
for ty,name,points,region in loops:
    ll += ["Segment: "+name,f"properties: {ty} {args.sub} 0 {region} 0"]
    cw=points[::-1]
    for a,b in zip(cw,np.roll(cw,-1,axis=0)):
        ll.append(" ".join(f"{x:.17g}" for x in (*a,*b)))
ll+=["IBCS_Resistances:", "", "Dielectrics:"]
if len(loops)>1: ll.append(f"1 {np.real(eps)} {np.imag(eps)} 1.0 0.0")
geometry="\n".join(ll)+"\n"
(out/f"ghost_{args.material}_s{args.sub}.geo").write_text(geometry)
snap=build_geometry_snapshot(*parse_geometry(geometry))
opts=dict(factorization="dense",basis_order=args.order,mesh_strategy="global",assembly_threads=1,blas_threads=1,
          rhs_compression="off",angle_batch_size=64)
for ratio in args.ratios:
    f=ratio*mode_frequency(args.mode,eps)
    with cpu_allocation_scope(1):
        r=solve_monostatic_rcs_2d(snap,[f],angles.tolist(),geometry_units="meters",strict_quality_gate=True,
                                  compute_condition_number=True,execution_options=opts)
    data=dict(angles_deg=angles)
    for pol,ch in [("TE","VV"),("TM","HH")]:
        rows=r["co_solved_samples"][ch]
        assert np.array_equal(angles,np.array([row['theta_inc_deg'] for row in rows]))
        data[pol]=np.array([complex(row["rcs_amp_real"],row["rcs_amp_imag"]) for row in rows])
    m=r['metadata']
    key=f"ghost_{args.mode}_e{args.material}_r{ratio:g}_s{args.sub}_p{args.order}"
    np.savez_compressed(out/(key+".npz"),**data)
    (out/(key+".json")).write_text(json.dumps(dict(f=f,degree=m["basis_order"] if "basis_order" in m else args.order,
        panels=m["panel_count"],n=m["dense_largest_system"],max_residual=m["residual_norm_max"],
        gates=m["quality_gate"]),indent=2)+"\n")
    print(key,m["panel_count"],m["dense_largest_system"],flush=True)
