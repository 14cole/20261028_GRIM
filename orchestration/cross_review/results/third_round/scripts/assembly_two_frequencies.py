"""The value at 1 GHz with and without 3 GHz in the body's file, with GRIM's example seam and fastener on a flat deck behind a low wall."""
import sys; from assembly_lab import *
from GRIM_Backend.assembly.headless import Vehicle
d=fresh("t19"); E=W/"ex"; az=np.array([90.,270.]); el=np.array([-.2,0.,.2,.3,1,2,3,4,5.]); I=.0254
csv(d/"l.csv",[("a",[(-6,-3,0),(6,-3,0)])]); (d/"p.csv").write_text("x,y,z,roll_x,roll_y,roll_z\n0,-3,0,1,0,0\n"); show=lambda x: " none" if x<1e-9 else "%5.1f"%db(x)
z=np.load(E/"seam.grim",allow_pickle=True); f=list(np.round(z["frequencies"],6)); v2=z["rcs_complex"][0,0,f.index(2.),:]; k=2*np.pi*2e9/C0
print("my sum for the line at 2 GHz, elevation 0, no shadow: %.1f dBsm (the wall is %.3f wavelengths high)"%(max(db(12*I*np.sqrt(4*k)/(4*np.pi)*abs(x)) for x in v2),.3*I*2e9/C0)); print("elevations",el.tolist())
stl(d/"m.stl",np.concatenate([box([-20,-10,-5],[20,10,0]),box([-15,5,0.001],[15,6,.3])]))
for fr in ([2.],[2.,3.]):
    body(d/"b.grim",az,el,fr)
    for what in ("line","3-D part"):
        v=Vehicle(d/"b.grim",d/"m.stl",units="inches"); v.add_line(E/"seam.grim",d/"l.csv",correct_slant=True) if what=="line" else v.add_3d_part(E/"fastener.grim",d/"p.csv"); v.build(d/"v.grim"); F=np.abs(field(d/"v_parts.grim")[4][0]).max(axis=2)
        print("  2 GHz from a body with %-10s %-8s wall between: %s"%(fr,what," ".join(show(x) for x in F[:,0])),flush=True)
