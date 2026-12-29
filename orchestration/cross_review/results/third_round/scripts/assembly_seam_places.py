"""A straight line exactly on top of a tube of 3 in radius (mesh of nt flat sides, turned by a share of one side).
Right: seen from both sides at every elevation from 0 up. Counts the places at which it is lost from one side."""
import sys; from assembly_lab import *
from GRIM_Backend.assembly.headless import Vehicle
d=fresh("t9"); az=np.array([60.,90.,120.,240.,270.,300.]); el=np.array([0.,.25,.5,1.,1.5,2.,3.,4.,5.,7.])
fr=3.0 if len(sys.argv)<4 else float(sys.argv[3])
tm=lambda p,f=3: 0.4+0*p; body(d/"b.grim",az,el,[fr]); line2d(d/"g.grim",[fr],tm,tm,1.0); csv(d/"l.csv",[("a",[(-12,0,3.0),(12,0,3.0)])]); open(d/"p.csv","w").write("x,y,z\n0,0,3\n")
offs=np.arange(0.025,1,.05)
def rot(tri,deg):
    a=np.radians(deg); R=np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]]); return tri@R.T
print("share of",len(offs),"places at which the line is lost from one side, at elevations",el.tolist())
for nt in (24,30,36,48,72,120):
    lost=np.zeros(len(el)); lp=np.zeros(len(el))
    for o in offs:
        stl(d/"m.stl",rot(revolve([(-20,0),(-20,3),(20,3),(20,0)],nt),o*360/nt))
        v=Vehicle(d/"b.grim",d/"m.stl",units="inches"); v.add_line(d/"g.grim",d/"l.csv")
        try: v.build(d/"v.grim")
        except Exception as e: print(nt,o,"refused",str(e)[:100]); continue
        G=np.abs(field(d/"v_parts.grim")[4][:,:,0,:2]).max(axis=2); lost+=(G<1e-9).any(axis=0)
        v=Vehicle(d/"b.grim",d/"m.stl",units="inches"); v.add_3d_part(W/"ex"/"fastener.grim",d/"p.csv"); v.build(d/"w.grim")
        P=np.abs(field(d/"w_parts.grim")[4][:,:,0,:2]).max(axis=2); lp+=(P<1e-9).any(axis=0)
    print("%3d sides (%.1f deg each): line"%(nt,360/nt)," ".join("%3.0f%%"%(100*x/len(offs)) for x in lost)," | 3-D part"," ".join("%3.0f%%"%(100*x/len(offs)) for x in lp),flush=True)
