"""FINDING two solids, as a user meets it: a rocket body exported as nose + tube, "Solve the round body with GHOST", saved .grim, warnings.

Rocket body 1.6 m long, 0.2 m thick, no fins, 1.5 GHz. Right: GHOST's solution of the whole outline (the case "one solid").
"""
from po_bodies import *
import time
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
L,R,nose=1.6,0.1,0.4; H=L-nose
line=ogive_line(L,R,nose,14)
def side(line,step=0.05):
    out=[line[0]]
    for p,q in zip(line[:-1],line[1:]):
        m=1 if abs(p[1]-q[1])<1e-12 else max(1,int(math.ceil(np.linalg.norm(q-p)/step)))
        out+=[p+(q-p)*(i+1)/m for i in range(m)]
    return np.array(out)
front=np.concatenate([line[:-2],[[0,H]]]); back=np.array([[0,H],[R,H],[R,0],[0,0]])
plug=np.concatenate([line[:-2],[[0.96*R,H],[0.96*R,H-0.1],[0,H-0.1]]])
cup=np.array([[0,H-0.1],[0.96*R,H-0.1],[0.96*R,H],[R,H],[R,0],[0,0]])
tilt=lambda t,deg:t@rot((0,0,1),deg).T
cases={"one solid":revolve(side(line),36),
 "nose and tube, flat faces that touch, not the same triangles":np.concatenate([revolve(side(front),36),tilt(revolve(side(back),40),3.)]),
 "nose with a shoulder in the bored tube, 0.1 mm play":np.concatenate([revolve(side(plug),36),tilt(revolve(side(cup*[1.001,1]),36),3.)])}
az=np.arange(0,181,1.0); ref=None
for name,T in cases.items():
    p=write_stl("out/two.stl",T@np.array([[0,0,1.],[1,0,0],[0,1,0]]).T/0.0254); F={}
    for rnd in (False,True):
        try: r=estimate_body_from_mesh(p,units="inches",output_grim="out/two.grim",frequencies_ghz=[1.5],azimuths_deg=az,elevations_deg=[0.0],round_body=rnd)
        except Exception as e: print(name,"round_body",rnd,"REFUSED:",e); continue
        F[rnd]=np.load(r["output"])["rcs_complex"][:,0,0,:2]
        print(f"{name}; round_body={rnd}; warnings {r.get('warnings')}; shape {({k:v for k,v in r.items() if k not in ('warnings','output')})}" if rnd else f"{name}; round_body=False; warnings {r.get('warnings')}")
    if ref is None: ref=F[True]
    P=lambda X,q: 10*np.log10(4*np.pi*np.mean(np.abs(X[q])**2,axis=0))
    for lo,hi in ((0,30),(31,75),(76,105),(150,180)):
        q=(az>=lo)&(az<=hi)
        print(f"    {lo:3d}-{hi:3d} deg from the nose: right {P(ref,q).round(1)}",*[f"  {'with GHOST' if k else 'PO alone'} off by {(P(v,q)-P(ref,q)).round(1)}, within 3 dB {100*np.mean(np.abs(db(v[q])-db(ref[q]))<3):.0f}%" for k,v in F.items()],flush=True)
