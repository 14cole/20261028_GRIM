"""Compare literal sharp concave polygon with a narrow open slot to GHOST P1."""
import argparse
import json
import sys
from pathlib import Path
from time import perf_counter
import numpy as np
from scipy.linalg import lu_factor,lu_solve
from scipy.special import hankel2
from panelized import panel_operators

p=argparse.ArgumentParser(description=__doc__)
p.add_argument("checkout",type=Path)
p.add_argument("--output",type=Path,default=Path(__file__).resolve().parent)
args=p.parse_args()
sys.path.insert(0,str(args.checkout.resolve()/"tools/GHOST"))
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.execution.options import cpu_allocation_scope,execution_scope
from ghost_backend.twod import solver
out=args.output
vertices=np.array([[-.065,-.04],[.065,-.04],[.065,.038],[.024,.043],[.022,-.019],[.012,-.019],[.013,.041],[-.044,.047],[-.065,.022]])
ghz=4.
k=2*np.pi*ghz*1e9/299792458
theta=np.arange(360)
d=np.array([np.cos(np.deg2rad(theta)),np.sin(np.deg2rad(theta))])
xy=np.array([[-.035,-.007],[.042,.004]])
strength=np.array([1+.1j,.07-.28j])
analytic=-4j*(strength@np.exp(1j*k*xy@d))
fields={"degrees":theta,"source_exact":analytic}
records=[]
def emit(r):
    print(json.dumps(r),flush=True)
    records.append(r)
    (out/"sharp.json").write_text(json.dumps(records,indent=2))
    np.savez_compressed(out/"sharp_fields.npz",**fields)

def err(x,r): return float(np.max(abs(x-r))/np.max(abs(r)))

for sub in (8,16,32,64,128):
    xy_cw=vertices[::-1]
    lines=["Title: Deep open slot PEC","Segment: narrow","properties: 2 %d 0 0 0"%sub]
    lines+=[" ".join(f"{v:.17g}" for v in [*p,*q]) for p,q in zip(xy_cw,np.roll(xy_cw,-1,axis=0))]
    geo="\n".join(lines+["IBCS_Resistances:","","Dielectrics:",""])
    (out/f"slot_p{sub}.geo").write_text(geo)
    snap=build_geometry_snapshot(*parse_geometry(geo))
    opts=dict(mesh_strategy="global",basis_order=1,assembly_threads=1,blas_threads=1,
              factorization="dense",rhs_compression="off",angle_batch_size=128)
    with cpu_allocation_scope(1),execution_scope(opts):
        st=perf_counter()
        res=solver.solve_monostatic_rcs_2d_single_polarization(snap,[ghz],theta.tolist(),"TM",
                   geometry_units="meters",compute_condition_number=True,strict_quality_gate=True)
        wall=perf_counter()-st
    md=res["metadata"];samples=res["samples"]
    assert md["quality_gate"]["passed"]
    cur=np.array([complex(s["rcs_amp_real"],s["rcs_amp_imag"]) for s in samples])
    fields[f"ghost_{sub}"]=cur
    emit(dict(case="GHOST",input_sub=sub,panels=md["panel_count"],time_s=wall,
              successive=err(fields[f"ghost_{sub//2}"],cur) if sub>8 else None))
ref=fields["ghost_128"]
for order,depth,q in [(4,0,24),(8,0,24),(6,1,24),(6,2,24),(6,3,24),(6,4,24),(6,5,24),(6,6,24),(6,7,24),(6,8,24),(6,6,40)]:
    st=perf_counter()
    A,z,w,normal=panel_operators(vertices,k,order,depth,q)
    build=perf_counter()-st
    st=perf_counter()
    inc=np.exp(1j*k*z@d)
    projection=-w[:,None]*inc*1j*k*(normal@d+1)
    factors=lu_factor(A)
    sol=lu_solve(factors,-inc)
    b=np.sum(projection*sol,axis=0)
    solve=perf_counter()-st
    datum=hankel2(0,k*np.linalg.norm(z[:,None,:]-xy,axis=2))@strength
    source=lu_solve(factors,datum)@projection
    key=f"p{order}d{depth}q{q}"
    fields[key]=b;fields["source_"+key]=source
    emit(dict(case="Nystrom",nodes=len(z),order=order,depth=depth,q=q,build_s=build,solve_s=solve,
              error_to_GHOST=err(b,ref),exact_point_source_error=err(source,analytic),
              residual=float(np.max(np.linalg.norm(A@sol+inc,axis=0)/np.linalg.norm(inc,axis=0)))))
