"""A seam along the top of a nose, from the tip back. The body and the seam are symmetric about x=0: seen from the left and right (az 180 and 0) it must read the same."""
import sys; from assembly_lab import *
from GRIM_Backend.assembly.headless import Vehicle
d=fresh("t14"); E=W/"ex"; I=0.0254
raw=open(E/"rocket.stl","rb").read(); n=struct.unpack("<I",raw[80:84])[0]
tri=np.frombuffer(raw[84:],dtype=np.dtype([("n","<3f4"),("v","<9f4"),("a","<u2")]),count=n)["v"].reshape(-1,3,3).astype(float)
V=np.unique(np.round(tri.reshape(-1,3),5),axis=0); r=np.hypot(V[:,0],V[:,2]); nose=V[:,1]>13.99
prof=np.unique(np.round(np.stack([V[nose,1],r[nose]],1),3),axis=0); print("nose rings (y, radius):",len(prof),prof[[0,1,-3,-2,-1]].tolist())
el=np.array([-1.,-.5,-.25,0,.25,.5,1,2,3,5,10]); az=np.array([0.,180.]); body(d/"b.grim",az,el,[3.0])
show=lambda x: " none" if x<1e-9 else "%5.1f"%db(x)
def run(name,mesh,points):
    csv(d/"l.csv",[("a",points)]); 
    try:
        v=Vehicle(d/"b.grim",mesh,units="inches"); v.add_line(E/"seam.grim",d/"l.csv",correct_slant=True); v.build(d/"v.grim")
    except Exception as e: print(name,"refused",str(e)[:250]); return
    F=np.abs(field(d/"v_parts.grim")[4][:,:,0,:2]).max(axis=2)
    for i,a in enumerate(az): print("%-34s az %3g:"%(name,a)," ".join(show(x) for x in F[i]))
print("%-34s        "%"elevation"," ".join("%5g"%e for e in el))
top=[(0,float(y),float(q)) for y,q in prof[::-1]]
run("rocket, tip to the shoulder",E/"rocket.stl",top[:]); run("rocket, tip to 1/3",E/"rocket.stl",top[:max(2,len(top)//3)])
def rot(tri,deg):
    a=np.radians(deg); R=np.array([[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]]); return tri@R.T
M=lambda t: np.stack([t[...,1],-t[...,0],t[...,2]],-1)       # axis x -> -y, tip ahead
for nt in (24,36,72,180):
    for turn,word in ((0,"seam on an edge"),(.5,"mid facet")):
        t=rot(revolve([(-20,0),(0,5),(20,5),(20,0)],nt),turn*360/nt); stl(d/"c.stl",M(t)); 
        q=np.abs(t[...,1])<1e-9
        rad=1. if turn==0 else np.cos(np.pi/nt)
        run("cone, %d sides, %s"%(nt,word),d/"c.stl",[(0,20,0),(0,4,4*rad)])
