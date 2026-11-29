"""Keep a target circle fixed and double the number of its actual literal GHOST sides."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter
import numpy as np
from coated_reference import bare_fields


def geometry(n):
    theta=-2*np.pi*np.arange(n)/n
    directions=np.column_stack([np.cos(theta),np.sin(theta)])
    center=np.array([.011,-.007])
    lines=["Title: concentric inscribed coated polygons"]
    for radius,kind,label in ((.05,3,"outer"),(.035,4,"PEC core")):
        points=center+radius*directions
        lines.extend([f"Segment: {label}",f"properties: {kind} 1 0 1 0"])
        lines.extend(" ".join(f"{v:.17g}" for v in (*p,*q)) for p,q in zip(points,np.roll(points,-1,axis=0)))
    return "\n".join(lines+["IBCS_Resistances:","","Dielectrics:","1 2.6 -0.12 1.15 -0.04",""])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("checkout",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    args.output.mkdir(exist_ok=False)
    sys.path.insert(0,str(args.checkout.resolve()/"tools/GHOST"))
    from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
    from ghost_backend.execution.options import cpu_allocation_scope
    from ghost_backend.io.solver_export import export_solver_result
    from ghost_backend.twod import solver
    angles=np.arange(0.,360.,2.)
    B=bare_fields(2.5e9,.035,.050,2.6-.12j,1.15-.04j,angles,(.011,-.007))
    data={}
    for n in (32,64,128,256):
        txt=geometry(n)
        geo=args.output/f"inscribed_{n}.geo"
        geo.write_text(txt)
        snap=build_geometry_snapshot(*parse_geometry(txt))
        with cpu_allocation_scope(1):
            t0=perf_counter()
            res=solver.solve_monostatic_rcs_2d(snap,[2.5],angles.tolist(),geometry_units="meters",strict_quality_gate=True,
                 compute_condition_number=True,execution_options=dict(mesh_strategy="global",basis_order=1,factorization="dense",
                 assembly_threads=1,blas_threads=1,rhs_compression="off",angle_batch_size=256))
            seconds=perf_counter()-t0
        md=res["metadata"]
        assert md["quality_gate"]["passed"]
        path=args.output/f"inscribed_{n}.grim"
        export_solver_result(res,str(path),source_path=geo.name)
        row=dict(panels=md["panel_count"],seconds=seconds,max_solver_relative_residual=md["residual_norm_max"])
        with np.load(path) as z:
            for i,p in enumerate(z["polarizations"]):
                pol={"HH":"TM","VV":"TE"}[str(p)]
                field=z["rcs_complex"][:,0,0,i]
                ref=B[pol]
                row[pol+"_relative_field_error"]=float(np.max(abs(field-ref))/np.max(abs(ref)))
                row[pol+"_max_phase_error_deg"]=float(np.max(abs(np.angle(field/ref,deg=True))))
        data[n]=row
        print(n,row,flush=True)
        (args.output/"results.json").write_text(json.dumps(data,indent=2)+"\n")
    for pol in ("TE","TM"):
        errors=[row[pol+"_relative_field_error"] for row in data.values()]
        assert all(x>y for x,y in zip(errors,errors[1:]))

if __name__=="__main__":
    main()
