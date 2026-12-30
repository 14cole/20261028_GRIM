"""One method at a time, each solving the actual automatic-bounce implementation."""
import csv
import resource
import sys
import time
from prepare import handed
from inputs import HERE, align, get, m, np, planar, r, rotate

CASES = ("39","example","101","136")


def field(t,az,el):
    shape = m.MeshShape(m.to_axis_frame(t))
    body = m.MeshBody(shape)
    order = np.argsort(az%360)
    d,basis = r.radar_frame_basis((az%360)[order],[el],90.)
    arr = body.fields(d,[10.],workers=1)
    scatter = arr[:,:,[0,2,2,1]].reshape(len(az),1,2,2)
    data = np.einsum("nai,nfab,nbi->nfi",basis,scatter,basis)[np.argsort(order),0]
    if not np.isfinite(data).all() or not (np.abs(data)>0).all():
        raise ValueError("invalid response")
    return data,(shape.part_count,shape.open_part_count,float(shape.area.sum()),
                 len(body._corners),len(body._traced),len(body._bounces.corners))


def run(method):
    outputs = {}
    with (HERE/f"cost_{method}.csv").open("w",newline="") as f:
        log = csv.writer(f,lineterminator="\n")
        log.writerow(["shape","method","version","faces","flips","alignment_deg","exchanges","parts","open",
                      "area_m2","pieces","traced","tubes","reflected","vertex_tie","pre_cpu_s","cpu_s","peak_MiB","wall_s"])
        for case in CASES:
            if method in ("planar","both","signed") and case=="39":
                continue
            base,az,el = get(case)
            modes = ["base"]
            if method!="planar":
                modes.append("turn")
            modes.append("mirror")
            if method not in ("align","hand") and case!="39":
                modes.append("diagonal")
            for version in modes:
                t,a,n = base,az,0
                if version=="diagonal":
                    t,n = r.flip_diagonals(base)
                if version=="mirror":
                    t,a=base*[-1.,1.,1.],180.-az
                if version=="turn":
                    t,a = rotate(t,33.),az+33.
                start,wt = time.process_time(),time.perf_counter()
                angle,count=0.,0
                reflected = tie = False
                if method in ("signed","hand"):
                    aligned,a,angle = align(t,a)
                    aligned,a,reflected,tie = handed(aligned,a)
                    if method=="signed":
                        t,count = planar(t,aligned)
                    else:
                        t = aligned
                if method=="both":
                    aligned,a,angle = align(t,a)
                    t,count = planar(t,aligned)
                if method=="align":
                    t,a,angle = align(t,a)
                if method=="planar":
                    t,count = planar(t)
                pre = time.process_time()-start
                v,details = field(t,a,el)
                duration = time.process_time()-start
                rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
                log.writerow([case,method,version,len(t),n,angle,count,*details,int(reflected),int(tie),pre,duration,rss,time.perf_counter()-wt])
                f.flush()
                key = case+"_"+version
                print(method,key,details,round(duration,2),round(rss,1),flush=True)
                if version=="base":
                    ref_t,ref_a = t,a%360
                elif method!="stock":
                    print("  same prepared mesh and angles",np.array_equal(t,ref_t),np.array_equal(a%360,ref_a),flush=True)
                outputs[key] = v
    np.savez_compressed(HERE/f"fields_{method}.npz",**outputs)


if __name__=="__main__":
    run(sys.argv[1])
