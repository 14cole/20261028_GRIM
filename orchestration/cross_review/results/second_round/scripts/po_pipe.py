"""FINDING pipe, as a user meets it: STL in inches, nose at +x, saved .grim read back, warnings printed.

Missile 4 m long, 0.3 m thick, open tailpipe 0.24 m wide and 0.6 m deep, 10 GHz, looks into the tail.
Right: GHOST's exact solution of the same pipe in a short shell (made here first by po_pipe_exact.py).
"""
from po_bodies import *
import time
from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
import po_reland as reland
a,R,depth,L,g=0.12,0.15,0.6,4.0,10.0
o=ogive_line(L,R,0.6,24)[:-2]; line=np.concatenate([o,[(R,0),(a,0),(a,depth),(0,depth)]])
T=revolve(refine_line(line,0.05),72); T=T if volume(T)>0 else T[:,::-1]
X=T@np.array([[0,0,1.],[1,0,0],[0,1,0]]).T                      # z -> x: nose at +x, tail toward -x
import os, subprocess, sys
if not os.path.exists("out/pipe_10.0.npy"): subprocess.run([sys.executable,"-W","ignore",os.path.join(os.path.dirname(os.path.abspath(__file__)),"po_pipe_exact.py"),"x","10","exact"],check=True)      # half a minute
off=np.arange(3,64,3.0); ex=np.load("out/pipe_10.0.npy"); az=180-off[::-1]
p=write_stl("out/missile_in.stl",X/0.0254)
for m in ("as GRIM is","split tubes put back on the skin (trial, outside GRIM)"):
    (reland.off if m.startswith("as") else reland.on)(); t=time.time()
    r=estimate_body_from_mesh(p,units="inches",output_grim="out/missile.grim",frequencies_ghz=[g],azimuths_deg=az,elevations_deg=[0.0])
    F=np.load(r["output"])["rcs_complex"][:,0,0][::-1]      # now in the order of off; V is across the plane of the look here
    E=ex[:,[1,0]]                                            # in ex, the first is in the plane of the look
    P=lambda X,q: 10*np.log10(4*np.pi*np.mean(np.abs(X[q,:2])**2,axis=0))
    print(m,f"({time.time()-t:.0f}s); warnings:",r.get("warnings"))
    for lo,hi in ((3,16),(18,31),(33,46),(48,64),(3,64)):
        q=(off>=lo)&(off<hi); print(f"   {lo:2d} to {hi-1:2d} deg off the tail: exact VV/HH {P(E,q).round(1)} dBsm, estimate {P(F,q).round(1)}, difference {(P(F,q)-P(E,q)).round(1)}")
