"""One bounce and automatic with identical STL inputs and solver flags."""
from bend import HERE,ROOT,mesh,store,AZ,FREQ,np,sys,csv,time,resource,tempfile,Path

sys.path[:0]=[str(ROOT),str(ROOT/"tools/GHOST")]
from GRIM_Backend.po.calculation import mesh_estimate as m, round_body
from ghost_backend.execution import options


def run():
    options.fresh_cpu_budget=lambda **kwargs:1
    with tempfile.TemporaryDirectory() as directory,(HERE/"tab.csv").open("w") as out, \
            (HERE/"costs.csv").open("w") as log:
        w=csv.writer(out,lineterminator="\n")
        w.writerow("method n triangles GHz az_deg el_deg pol re_m im_m".split())
        d=csv.writer(log,lineterminator="\n")
        d.writerow("n method seconds peak_MiB actual_bounces all_bounces recognized_round".split())
        path=Path(directory)/"bend.stl"
        for n in (1,2):
            t=mesh(n)
            recognized=round_body.find_round_body(m.to_axis_frame(t)) is not None
            with path.open("w") as stl:
                stl.write("solid bend\n")
                for tri in t:
                    stl.write("facet normal 0 0 0\nouter loop\n")
                    for v in tri:
                        stl.write("vertex %.17g %.17g %.17g\n"%tuple(v))
                    stl.write("endloop\nendfacet\n")
                stl.write("endsolid bend\n")
            for mode,b in [("one",1),("auto",None)]:
                start=time.perf_counter()
                info=m.estimate_body_from_mesh(path,units="meters",output_grim=Path(directory)/"out.grim",
                        frequencies_ghz=FREQ,azimuths_deg=AZ,elevations_deg=[0],bounces=b)
                elapsed=time.perf_counter()-start
                print(mode,n,elapsed,info["warnings"],flush=True)
                assert info["triangle_count"]==len(t)
                with np.load(info["output"]) as z:
                    import json
                    rec=json.loads(str(z[m.RECORD_KEY]))
                    for j,f in enumerate(FREQ):
                        store(w,mode,n,f,z["rcs_complex"][:,0,j,:2])
                d.writerow([n,mode,elapsed,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
                            rec["bounces"],rec["all_bounces"],recognized])
                out.flush()
                log.flush()


if __name__=="__main__":
    run()
