"""One additional refinement at the least settled frequency."""
from bend import HERE, mesh, store, build, AZ, tempfile, csv, resource, time, Path


def run():
    with tempfile.TemporaryDirectory() as folder,(HERE/"reference10.csv").open("w") as out, \
            (HERE/"diagnostics10.csv").open("w") as log:
        fw=build(Path(folder))
        w=csv.writer(out,lineterminator="\n")
        w.writerow("method n triangles GHz az_deg el_deg pol re_m im_m".split())
        d=csv.writer(log,lineterminator="\n")
        d.writerow("n GHz method unknowns condition_estimated max_nonreciprocity_m both_seconds peak_MiB".split())
        tri=mesh(4)
        start=time.perf_counter()
        amp,diag=fw.system(tri,10,az=AZ,el=[0],weights=(1.,.5),cond=True)
        elapsed=time.perf_counter()-start
        for name,vals,info in zip(("EFIE","CFIE"),amp,diag):
            store(w,name,4,10,vals[:,0,:2])
            d.writerow([4,10,name,int(info[1]),1/info[4],info[6],elapsed,
                        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])


if __name__=="__main__":
    run()
