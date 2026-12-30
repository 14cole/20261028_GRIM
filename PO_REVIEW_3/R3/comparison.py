"""Timing controls. One thread. PO uses the public calculation entry point."""
from controls import (AZ, EL, FREQ, POLS, BASE, MESH, CONTROLS, np, sys, make, put,
                      load, Path, tempfile)
import argparse
import resource
from time import perf_counter


def dense():
    from scipy.linalg import lu_factor,lu_solve
    timing=[]
    fields={}
    with tempfile.TemporaryDirectory() as folder:
        f4,_=load(Path(folder))
        for name in CONTROLS:
            n=max(MESH)
            f=3
            start=perf_counter()
            t,ed,N=f4.mesh(make(name,n))
            z,b=f4.data(t,ed,N,f,0)
            lu=lu_factor(z,overwrite_a=True,check_finite=False)
            j=lu_solve(lu,b,check_finite=False)
            response=f4.bilinear(b,j).diagonal(axis1=1,axis2=2)
            elapsed=perf_counter()-start
            fields[name]=response.reshape(len(AZ),len(EL),2)
            timing.append(dict(shape=name,n=n,GHz=f,seconds=elapsed,
                               process_peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
            print(name,elapsed,flush=True)
            del z,b,lu
    put("dense_timing.csv",timing)
    np.savez_compressed(BASE/"dense_timing_fields.npz",**fields)


def po():
    root=BASE.parents[1]
    sys.path[:0]=[str(root),str(root/"tools/GHOST")]
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    from ghost_backend.execution import options
    options.fresh_cpu_budget=lambda **kw:1
    timing=[]
    fields={}
    with tempfile.TemporaryDirectory() as folder:
        for name in CONTROLS:
            n=2
            path=Path(folder)/f"{name}.stl"
            t=make(name,n)
            with path.open("w") as h:
                h.write("solid piece\n")
                for face in t:
                    h.write("facet normal 0 0 0\nouter loop\n")
                    for point in face:
                        h.write("vertex %.17g %.17g %.17g\n"%tuple(point))
                    h.write("endloop\nendfacet\n")
                h.write("endsolid piece\n")
            start=perf_counter()
            info=estimate_body_from_mesh(path,units="meters",output_grim=Path(folder)/f"{name}.grim",
                    frequencies_ghz=FREQ,azimuths_deg=AZ,elevations_deg=EL)
            elapsed=perf_counter()-start
            assert len(t)==info["triangle_count"]
            with np.load(info["output"]) as z:
                fields[name]=z["rcs_complex"][...,:2]
                assert fields[name].shape==(len(AZ),len(EL),len(FREQ),2)
            timing.append(dict(shape=name,n=n,triangles=len(t),seconds=elapsed,
                               process_peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
                               warnings=" ".join(info["warnings"])))
            print(name,elapsed,flush=True)
    put("po.csv",timing)
    np.savez_compressed(BASE/"po_fields.npz",**fields)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("kind",choices=("dense","po"))
    args=parser.parse_args()
    (po if args.kind=="po" else dense)()
