"""Stress the vertex-order tie break on the reflection-symmetric example."""
import csv
from inputs import HERE, get, np, align, planar
from prepare import handed
from solve import field

t,az,el = get("example")
p,a,_ = align(t,az)
_,_,sign,tie = handed(p,a)
if not tie:
    raise ValueError("expected a symmetric vertex set")
# Move the first face with opposite first nonzero x to the front.
for at in range(1,len(p)):
    x = p[at,:,0]
    if np.any(x) and (x[x!=0][0]>0)!=sign:
        break
order = np.arange(len(t))
order[0], order[at] = at,0
def db(v):
    return 10*np.log10(4*np.pi*abs(v)**2)
with (HERE/"order.csv").open("w",newline="") as fp:
    w=csv.writer(fp,lineterminator="\n")
    w.writerow(["method","swapped_with_0","az_deg","el_deg","GHz","pol","base_dBsm","reordered_dBsm","change_dB","depth_dB"])
    for method in ("stock","signed"):
        base = db(np.load(HERE/f"fields_{method}.npz")["example_base"])
        mesh, angles = t[order],az
        if method=="signed":
            v,angles,_ = align(mesh,az)
            v,angles,other,tie = handed(v,angles)
            if not tie or sign==other:
                raise ValueError("expected handedness reversal")
            mesh = planar(mesh,v)[0]
        y = db(field(mesh,angles,el)[0])
        for (i,j),b in np.ndenumerate(base):
            w.writerow([method,at,az[i],el,10,("VV","HH")[j],b,y[i,j],y[i,j]-b,max(base[:,j])-b])
        print(method,"worst order shift",np.max(abs(y-base)),">3",int((abs(y-base)>3).sum()))
