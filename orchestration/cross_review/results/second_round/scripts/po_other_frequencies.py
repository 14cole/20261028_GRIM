"""The tailpipe at 4 GHz alone and in one run with 10 GHz: does the answer at 4 GHz stay?"""
import sys
from po_bodies import *
from GRIM_Backend.geometry.frames import to_axis_frame, CAD2AXIS
from GRIM_Backend.po.calculation import mesh_estimate as me
import po_reland as reland
a,R,depth,L=0.12,0.15,0.6,4.0
o=ogive_line(L,R,0.6,24)[:-2]; line=np.concatenate([o,[(R,0),(a,0),(a,depth),(0,depth)]])
T=revolve(refine_line(line,0.05),72); T=T if volume(T)>0 else T[:,::-1]
off=np.arange(31,64,1.5); th=np.radians(180-off); dd=(np.stack([np.sin(th),0*th,np.cos(th)],1)@rot((0,0,1),2.9).T)@CAD2AXIS.T
shape=me.MeshShape(to_axis_frame(T))
for m in ("as GRIM is","parts put back"):
    (reland.off if m[0]=="a" else reland.on)()
    run=lambda g: me.MeshBody(shape,bounces=None).fields(dd,np.array(g),workers=1)[:,0,:2]
    A,B=run([4.]),run([4.,10.]); P=lambda X: 10*np.log10(4*np.pi*np.mean(np.abs(X)**2,0))
    print(m,": 4 GHz alone",P(A).round(1),"dBsm; in one run with 10 GHz",P(B).round(1),"; single looks differ by up to",np.abs(db(A)-db(B)).max().round(1),"dB, median",np.median(np.abs(db(A)-db(B))).round(1),flush=True)
