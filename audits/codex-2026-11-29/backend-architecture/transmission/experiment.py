"""Run off-centre cylinder references and a literal asymmetric 12-gon comparison."""
import argparse
import json
import sys
from pathlib import Path
from time import perf_counter
import numpy as np
from transmission import C0, RADIUS, EPS, MU, DEGREES, vertices, solve, mie, relative

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("checkout",type=Path)
parser.add_argument("output",type=Path)
args=parser.parse_args()
args.output.mkdir(exist_ok=False,parents=True)
sys.path.insert(0,str(args.checkout.resolve()/"tools/GHOST"))
from ghost_backend.execution.options import cpu_allocation_scope
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.io.solver_export import export_solver_result
from ghost_backend.twod import solver
from ghost_backend.validation.cylinder import sigma_dielectric_cylinder

fields={"angles_degrees":DEGREES}
records={}
def save(name, fields_here, **items):
    fields[name]=fields_here
    records[name]=items
    (args.output/"results.json").write_text(json.dumps(records,indent=2)+"\n")
    print(name,*(f"{k}={v:.3g}" for k,v in items.items() if k in ("field_error","heldout_scaled_flux_jump_peak","seconds","rank","condition_all_columns")),flush=True)


def ghost(panels_per_edge):
    xy=vertices()[::-1]
    geo="\n".join(["title: literal asymmetric dielectric polygon","segment: loop",
                   f"properties: 3 {panels_per_edge} 0 1 0",
                   *[" ".join(f"{v:.17g}" for v in (*p,*q)) for p,q in zip(xy,np.roll(xy,-1,axis=0))],
                   "ibcs:","dielectrics:",f"1 {EPS.real} {EPS.imag} {MU.real} {MU.imag}",""])
    (args.output/f"polygon_{panels_per_edge}.geo").write_text(geo)
    snap=build_geometry_snapshot(*parse_geometry(geo))
    with cpu_allocation_scope(1):
        start=perf_counter()
        data=solver.solve_monostatic_rcs_2d(snap,[4.],DEGREES.tolist(),geometry_units="meters",strict_quality_gate=True,
                                          compute_condition_number=True,execution_options=dict(mesh_strategy="global",basis_order=1,
                                          factorization="dense",assembly_threads=1,blas_threads=1,rhs_compression="off",angle_batch_size=256))
        seconds=perf_counter()-start
    md=data["metadata"]
    assert md["quality_gate"]["passed"]
    export_solver_result(data,str(args.output/f"polygon_{panels_per_edge}.grim"),source_path=f"polygon_{panels_per_edge}.geo")
    with np.load(args.output/f"polygon_{panels_per_edge}.grim") as g:
        for i,pol in enumerate(g["polarizations"]):
            channel={"VV":"TE","HH":"TM"}[str(pol)]
            name=f"ghost_{channel}_{panels_per_edge}"
            field=g["rcs_complex"][:,0,0,i].copy()
            previous=f"ghost_{channel}_{panels_per_edge//2}"
            save(name,field,seconds=seconds,panels=md["panel_count"],reference_residual=md["residual_norm_max"],
                 adjacent_error=relative(field,fields[previous]) if previous in fields else None)

for freq in (4.,12.):
    k=2*np.pi*freq*1e9/C0
    for pol in ("TE","TM"):
        ref=mie(freq,pol)
        sigma=sigma_dielectric_cylinder(RADIUS,EPS,MU,freq*1e9,pol)
        assert abs(sigma - abs(ref[0])**2/(4*k)) / sigma < 1e-12
        assert relative(ref,mie(freq,pol,terms=39)) < 1e-13
        save(f"mie_{pol}_{freq:g}",ref,sigma=sigma)
        for count in (24,48,96):
            for offset in (.12,.30):
                start=perf_counter()
                amp,stats=solve("circle",count,offset,freq,pol)
                save(f"circle_{pol}_{freq:g}_{count}_{offset:g}",amp,seconds=perf_counter()-start,
                     field_error=relative(amp,ref),**stats)
np.savez_compressed(args.output/"fields.npz",**fields)
for per_edge in (4,8,16,32):
    ghost(per_edge)
for pol in ("TE","TM"):
    ref=fields[f"ghost_{pol}_32"]
    for count in (24,48,96,144):
        for offset in (.12,.30):
            start=perf_counter()
            amp,stats=solve("polygon",count,offset,4.,pol)
            save(f"polygon_{pol}_4_{count}_{offset:g}",amp,seconds=perf_counter()-start,
                 field_error=relative(amp,ref),**stats)
np.savez_compressed(args.output/"fields.npz",**fields)
