"""Test a two-frame co-polar average only for tied reflected vertex sets."""
import csv
from pathlib import Path
import resource
import sys
import time

OUT = Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent))
from inputs import align, get, m, np, planar, r, rotate
from prepare import handed
from solve import field

MIRROR = np.array([-1.,1.,1.])
CASES = ("example","channel","101")


def channel():
    """A closed, symmetric U-shaped extrusion, dimensions in millimeters."""
    p = np.array([[-90,-240],[90,-240],[90,240],[60,240],[60,-198],
                  [-60,-198],[-60,240],[-90,240]],float)
    q = np.concatenate([np.column_stack([p,np.full(8,z)]) for z in (-48.,48.)])/1000.
    cap = [[0,1,4,5],[1,2,3,4],[5,6,7,0]]
    quads = [v[::-1] for v in cap]+[[i+8 for i in v] for v in cap]
    for i in range(8):
        j=(i+1)%8
        quads.append([i,j,j+8,i+8])
    return q[np.array(quads)[:,[[0,1,2],[0,2,3]]]].reshape(-1,3,3)


def quarter(t):
    a,b,c = t.transpose(1,0,2)
    d,e,h = (a+b)/2,(b+c)/2,(c+a)/2
    return np.concatenate([np.stack(v,axis=1) for v in ((a,d,h),(b,e,d),(c,h,e),(d,e,h))])


def fixture(case):
    if case=="channel":
        return channel(), np.array([0.,11,27,43,58,75,85,90,97,110,134,161,207,262,270,313]), 27.
    return get(case)


def versions(case):
    t,az,el = fixture(case)
    yield "base",t,az,0
    if case=="101":
        return
    # Use the published R9 swap. Shuffle all triangles of the separate channel.
    if case=="example":
        index = np.arange(len(t))
        index[0],index[26]=26,0
    else:
        index = np.random.default_rng(812026).permutation(len(t))
        x = t[:,0,0]
        at = np.flatnonzero(x[index]*x[0]<0)[0]
        index[0],index[at] = index[at],index[0]
    yield "order",t[index],az,0
    yield "mirror",t*MIRROR,180.-az,0
    yield "turn",rotate(t,33.),az+33.,0
    flip,n = r.flip_diagonals(t)
    yield "diagonal",flip,az,n
    if case=="channel":
        yield "quarter",quarter(t),az,0


def radar(az,el):
    order=np.argsort(az%360)
    d,b = r.radar_frame_basis((az%360)[order],[el],90.)
    e = np.einsum("nai,nak->nik",b,np.stack(m._pol_unit_vectors(d),axis=1))
    undo = np.argsort(order)
    return d[undo],e[undo]


def check_coordinates(points,a0,a1,el):
    # Both frames share the origin. In vehicle-axis coordinates the reflected
    # component of any vector is found by mapping the three lab signs.
    sign = m.to_axis_frame(MIRROR)
    d,e = radar(a0,el)
    u,g = radar(a1,el)
    expected = e*sign*np.array([1.,-1.])[None,:,None]
    basis_error = max(np.max(abs(u-d*sign)),np.max(abs(g-expected)))
    q = m.to_axis_frame(np.unique(points.reshape(-1,3),axis=0))
    delta = 4*np.pi*1e10/m.C0*np.max(abs(d@q.T-u@(q*sign).T))
    if basis_error>1e-12 or delta>1e-9:
        raise ValueError((basis_error,delta))
    return basis_error,delta


def pair(t,az,el):
    p,a,_ = align(t,az)
    other = p*MIRROR
    q,h = [np.unique(v.reshape(-1,3),axis=0) for v in (p,other)]
    if not np.array_equal(q,h):
        # The original sign choice is unambiguous, so only one frame is used.
        v,angles,_,tie = handed(p,a)
        if tie:
            raise RuntimeError("tie classification mismatch")
        return [(planar(t,v)[0],angles)],(None,None)
    reflected_az = np.round(180.-a,9)
    errors = check_coordinates(p,a,reflected_az,el)
    return [(planar(t,p)[0],a),(planar(t,other)[0],reflected_az)],errors


def run(method):
    saved = {}
    with (OUT/f"cost_{method}.csv").open("w",newline="") as fp:
        w = csv.writer(fp,lineterminator="\n")
        w.writerow(["mesh","test","triangles","flipped","calls","first_reflected","basis_error","phase_error_rad",
                    "max_area_fraction_error","prep_cpu_s","cpu_s","wall_s","peak_MiB"])
        for case in CASES:
            base,az,el = fixture(case)
            original_area = np.linalg.norm(np.cross(base[:,1]-base[:,0],base[:,2]-base[:,0]),axis=1).sum()/2
            for mode,t,a,n in versions(case):
                cpu,start = time.process_time(),time.perf_counter()
                reflected,basis,phase = None,None,None
                if method=="stock":
                    frames=[(t,a)]
                elif method=="signed":
                    p,u,_ = align(t,a)
                    p,u,reflected,_ = handed(p,u)
                    frames=[(planar(t,p)[0],u)]
                elif method=="pair":
                    frames,(basis,phase)=pair(t,a,el)
                else:
                    raise ValueError(method)
                prep = time.process_time()-cpu
                fields=[]
                area_error=0.
                for points,angles in frames:
                    v,detail = field(points,angles,el)
                    area_error=max(area_error,abs(detail[2]/original_area-1))
                    if detail[:2]!=(1,0) or area_error>1e-8:
                        raise ValueError("surface changed")
                    fields.append(v)
                key = case+"_"+mode
                if len(fields)==2:
                    saved[key+"_a"],saved[key+"_b"] = fields
                    v = (fields[0]+fields[1])*.5
                saved[key]=v
                total,wall = time.process_time()-cpu,time.perf_counter()-start
                rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
                w.writerow([case,mode,len(t),n,len(fields),reflected,basis,phase,area_error,prep,total,wall,rss])
                fp.flush()
                print(method,key,len(fields),round(total,3),round(rss,1),flush=True)
    np.savez_compressed(OUT/f"fields_{method}.npz",**saved)


if __name__=="__main__":
    run(sys.argv[1])
