"""The tailpipe at 10 GHz (0.24 m wide, 0.6 m deep) in a missile 4 m long: GRIM as it is, with the parts of split tubes put back on the skin, and GHOST's exact solution of the pipe (in a short shell)."""
import sys, os, time
from po_bodies import *
from GRIM_Backend.geometry.frames import to_axis_frame, CAD2AXIS
from GRIM_Backend.po.calculation import mesh_estimate as me, round_body as rb
import po_reland as reland
g=float(sys.argv[2]); mode=sys.argv[3]; a,R,depth,L=0.12,0.15,0.6,4.0
ghz=np.array([g]); off=np.arange(3,64,3.0); th=np.radians(180-off)
short=np.array([(0,0.66),(R,0.66),(R,0),(a,0),(a,depth),(0,depth)])
key=f"out/pipe_{g}.npy"
look=lambda r: (np.stack([np.sin(th),0*th,np.cos(th)],1)@rot((0,0,1),r).T)@CAD2AXIS.T
if mode=="exact":
    body=rb.RoundBody(np.array([1.,0,0]),np.zeros(3),short,np.zeros(5,int),1.,0.,72); print("expected",rb.seconds_of(body,ghz)); t0=time.time()
    np.save(key,rb.solved_fields(body,look(0),ghz)[:,0]); print("exact in",round(time.time()-t0)); sys.exit()
ex=np.load(key)
o=ogive_line(L,R,0.6,24)[:-2]; line=np.concatenate([o,[(R,0),(a,0),(a,depth),(0,depth)]])
parts=((1,16),(16,31),(31,46),(46,64)); P=lambda X,q: 10*np.log10(4*np.pi*np.mean(np.abs(X[...,q,:2])**2,axis=tuple(range(X.ndim-1))))
sel=[(off>=lo)&(off<hi) for lo,hi in parts]; print(g,"GHz: pipe",round(2*a*g*1e9/C0,1),"wavelengths wide; exact dBsm at 3-15, 18-30, 33-45, 48-63 off the tail:",*[P(ex,q).round(1) for q in sel],flush=True)
for c in sys.argv[4:]:
    m,s,st=c.split(","); (reland.on if m=="fix" else reland.off)()
    T=revolve(refine_line(line,float(st)),int(s)); T=T if volume(T)>0 else T[:,::-1]; t=time.time()
    b=me.MeshBody(me.MeshShape(to_axis_frame(T)),bounces=None); F=np.array([b.fields(look(r),ghz,workers=1)[:,0] for r in (0.7,2.9)])
    one=np.abs(db(F[...,:2])-db(ex[None,:,:2]))
    print(f"  {'put back on the skin' if m=='fix' else 'as in GRIM':20s} {s} sides, rings {st} m, {len(T)} triangles: less exact",*[(P(F,q)-P(ex,q)).round(1) for q in sel],f"within 3 dB {100*np.mean(one<3):.0f}%  {time.time()-t:.0f}s",flush=True)
