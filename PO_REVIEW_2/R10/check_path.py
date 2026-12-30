"""Cross-check radar basis against the PO tab entry point on both fine meshes."""
import csv
from pathlib import Path
import resource
import tempfile
import time

from reference import AZ,FREQ,SHAPES,HERE,POLS,np
from rays import surface,m
from GRIM_Backend.geometry.frames import CAD2AXIS
from ghost_backend.execution import options


def stl(path,t):
    with path.open("w") as out:
        out.write("solid t\n")
        for tri in t:
            out.write("facet normal 0 0 0\nouter loop\n")
            for pt in tri:
                out.write("vertex %.17g %.17g %.17g\n"%tuple(pt))
            out.write("endloop\nendfacet\n")
        out.write("endsolid t\n")


def run():
    options.fresh_cpu_budget=lambda **kwargs: 1
    with (HERE/"rays.csv").open() as handle:
        first={(r["shape"],int(r["GHz"]),int(r["az_deg"]),r["pol"]):
                 complex(float(r["re_m"]),float(r["im_m"]))
               for r in csv.DictReader(handle) if r["sides"]=="80" and r["cap"]=="1"}
    with tempfile.TemporaryDirectory() as folder, (HERE/"tab.csv").open("w") as handle, \
            (HERE/"tab_times.csv").open("w") as log:
        writer=csv.writer(handle,lineterminator="\n")
        writer.writerow("shape GHz az_deg el_deg pol one_re_m one_im_m box_re_m box_im_m".split())
        info=csv.writer(log,lineterminator="\n")
        info.writerow("shape triangles round_body seconds peak_MiB one_max_difference_m".split())
        for name in SHAPES:
            mesh=Path(folder)/(name+".stl")
            stl(mesh,surface(name,80).triangles @ CAD2AXIS)
            values=[]
            for hybrid in (False,True):
                start=time.perf_counter()
                result=m.estimate_body_from_mesh(mesh,units="meters",output_grim=Path(folder)/"out.grim",
                         frequencies_ghz=FREQ,azimuths_deg=AZ,elevations_deg=[0],bounces=1,round_body=hybrid)
                elapsed=time.perf_counter()-start
                with np.load(result["output"]) as z:
                    values.append(z["rcs_complex"][:,0,:,:2])
                if not hybrid:
                    expected=np.array([[[first[name,f,az,pol] for pol in POLS] for f in FREQ] for az in AZ])
                    error=abs(values[0]-expected).max()
                    assert error<1e-10,error
                info.writerow([name,result["triangle_count"],int(hybrid),elapsed,
                               resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,error if not hybrid else ""])
                print(name,hybrid,elapsed,result["warnings"],flush=True)
            for i,az in enumerate(AZ):
                for j,f in enumerate(FREQ):
                    for p,pol in enumerate(POLS):
                        a,b=(v[i,j,p] for v in values)
                        writer.writerow([name,f,az,0,pol,a.real,a.imag,b.real,b.imag])


if __name__=="__main__":
    run()
