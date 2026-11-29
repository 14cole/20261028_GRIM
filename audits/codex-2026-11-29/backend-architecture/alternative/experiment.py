"""Exercise a scalar exterior Dirichlet Nyström method against exact and GHOST references."""
import argparse
import json
import sys
from pathlib import Path
from time import perf_counter
import numpy as np
from scipy.linalg import lu_factor, lu_solve
from scipy.special import hankel2, jn_zeros
from nystrom import field, operators, smooth

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("checkout", type=Path)
parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent)
args = parser.parse_args()
sys.path.insert(0, str(args.checkout.resolve() / "tools/GHOST"))
from ghost_backend.execution.options import cpu_allocation_scope, execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import solver
from ghost_backend.validation.cylinder import pec_cylinder_backscatter_amplitude

out = args.output
out.mkdir(exist_ok=True, parents=True)
angles = np.arange(360)
direction = np.vstack((np.cos(np.deg2rad(angles)), np.sin(np.deg2rad(angles))))
arrays = {"angles_deg": angles}
rows = []
def error(computed, reference):
    return float(np.max(np.abs(computed-reference))/np.max(abs(reference)))

def report(**kwargs):
    rows.append(kwargs)
    print(json.dumps(kwargs), flush=True)
    (out/"results.json").write_text(json.dumps(rows, indent=2))
    np.savez_compressed(out/"fields.npz", **arrays)

for ghz in [4.,15.]:
    k = 2*np.pi*ghz*1e9/299792458.
    analytic_circle = pec_cylinder_backscatter_amplitude(.055, ghz*1e9, 'TM')
    arrays[f"circle_exact_{ghz:g}"] = np.full(len(angles), analytic_circle)
    asym_ref = None
    for shape in ["circle","asymmetric"]:
        for n in ([24,32,48,64,96,128] if shape=="circle" else [384,24,32,48,64,96,128]):
            start = perf_counter()
            A,z,v,normal = operators(n,k,shape)
            time_assemble=perf_counter()-start
            start=perf_counter()
            bare, residual=field(A,z,v,normal,k,angles)
            time_apply=perf_counter()-start
            if shape=="asymmetric" and asym_ref is None:
                asym_ref=bare
            arrays[f"{shape}_{ghz:g}_{n}"]=bare
            row=dict(case=shape,ghz=ghz,n=n,angles=len(angles),assemble_s=time_assemble,
                     lu_solve_project_residual_s=time_apply,residual=residual,
                     error=error(bare, analytic_circle if shape=="circle" else asym_ref))
            if shape=="asymmetric":
                # Two unequal, off-centre interior point sources. Independent analytic
                # Dirichlet boundary data and outgoing far field, no fitted constant.
                xy=np.array([[.012,.011],[-.020,-.013]])
                weights=np.array([1+.1j,.07-.28j])
                dist=np.linalg.norm(z[:,None,:]-xy[None,:,:],axis=2)
                datum=hankel2(0,k*dist)@weights
                den=lu_solve(lu_factor(A), datum)
                prefactor=1j*k*(normal@direction+1)*np.exp(1j*k*z@direction)
                actual=-(2*np.pi/n)*((v*den)@prefactor)
                exact=-4j*(weights@np.exp(1j*k*xy@direction))
                row["manufactured_error"]=error(actual,exact)
                arrays[f"manufactured_{ghz:g}_{n}"]=actual
                arrays[f"manufactured_exact_{ghz:g}"]=exact
            report(**row)

for ratio in (float(jn_zeros(0,1)[0]), float(jn_zeros(0,1)[0]*1.01)):
    k=ratio/.055
    for combined in [False,True]:
        A,z,v,normal=operators(96,k,'circle',combined=combined)
        sv=np.linalg.svd(A,compute_uv=False)
        bare,residual=field(A,z,v,normal,k,angles,combined)
        ref=pec_cylinder_backscatter_amplitude(.055,k*299792458/(2*np.pi),'TM')
        report(case="resonance",kR=ratio,combined=combined,condition=float(sv[0]/sv[-1]),
               min_sv=float(sv[-1]),residual=residual,error=error(bare,ref))

ghz=4.
k=2*np.pi*ghz*1e9/299792458.
m=24
# GHOST uses clockwise input loops; the integral code uses the outward normal of a
# CCW loop. Subsampling the identical vertices in reverse order preserves all edges.
xy=smooth(2*np.pi*np.arange(m)/m,'asymmetric')[0][::-1]
ghost_fields={}
for sub in [2,4,8,16,32]:
    lines=["Title: Unequal-sided irregular PEC polygon","Segment: perimeter",f"properties: 2 {sub} 0 0 0"]
    lines+=[" ".join(f"{v:.17g}" for v in [*p,*q]) for p,q in zip(xy,np.roll(xy,-1,axis=0))]
    geo="\n".join(lines+["IBCS_Resistances:","","Dielectrics:",""])
    (out/f"polygon_p{sub}.geo").write_text(geo)
    snap=build_geometry_snapshot(*parse_geometry(geo))
    opts=dict(mesh_strategy="global",basis_order=1,assembly_threads=1,blas_threads=1,
              factorization="dense",rhs_compression="off",angle_batch_size=128)
    with cpu_allocation_scope(1),execution_scope(opts):
        start=perf_counter()
        res=solver.solve_monostatic_rcs_2d_single_polarization(snap,[ghz],angles.tolist(),"TM",
                    geometry_units="meters",compute_condition_number=True,strict_quality_gate=True)
        elapsed=perf_counter()-start
    md=res["metadata"];samples=res["samples"]
    assert md["quality_gate"]["passed"]
    b=np.array([complex(s["rcs_amp_real"],s["rcs_amp_imag"]) for s in samples])
    sigma=np.array([s["rcs_linear"] for s in samples])
    assert np.allclose(abs(b)**2/(4*k),sigma,rtol=1e-12,atol=1e-16)
    arrkey=f"polygon_ghost_sub{sub}"
    arrays[arrkey]=ghost_fields[sub]=b
    report(case="polygon_GHOST_P1",sub=sub,panels=md["panel_count"],seconds=elapsed,
           solver_reported_residual=float(max(s["linear_residual"] for s in samples)),
           adjacent_error=(error(b,ghost_fields[sub//2]) if sub//2 in ghost_fields else None))
ref=ghost_fields[32]
report(case="geometry_model_discrepancy",faceted_vs_smooth_error=error(arrays["asymmetric_4_384"],ref),
       ghost_last_two_error=error(ghost_fields[16],ref))
for n in [48,96,192,384,768]:
    start=perf_counter()
    A,z,v,normal=operators(n,k,"asymmetric",polygon_sides=m)
    assemble_s=perf_counter()-start
    start=perf_counter()
    b,res=field(A,z,v,normal,k,angles)
    solve_s=perf_counter()-start
    arrays[f"polygon_nystrom_{n}"]=b
    report(case="polygon_Nystrom",n=n,assemble_s=assemble_s,lu_solve_project_residual_s=solve_s,
           error_to_ghost=error(b,ref),residual=res)
