"""Finding A in numbers, on GRIM's own example rocket: a straight 20 in seam (seam.grim) along the tube, 1 degree off the top.
Right value: the look is square to the seam, so |F| = L*sqrt(4k)/(4pi)*|2-D value at the angle above the skin|, for every look above the skin (the tube is convex)."""
import sys; from assembly_lab import *
from GRIM_Backend.assembly.headless import Vehicle
d=fresh("t13"); E=W/"ex"; k=2*np.pi*3e9/C0; I=0.0254
z=np.load(E/"seam.grim",allow_pickle=True); print("seam.grim:",z["azimuths"][[0,1,-1]],z["elevations"][:2],z["frequencies"],z["polarizations"],z["rcs_complex"].shape)
pol2=[str(x) for x in z["polarizations"]]; fi=int(np.argmin(np.abs(np.asarray(z["frequencies"],float)-3.0))); val=z["rcs_complex"][:,0,fi,:]
def two_d(phi,name): 
    v=val[:,pol2.index(name)]; a=np.asarray(z["azimuths"],float); return np.interp(phi,a,v.real)+1j*np.interp(phi,a,v.imag)
el=np.array([0.,.5,1,1.25,1.5,2,2.5,3,3.5,4,5]); az=np.array([0.,90.,180.,270.]); body(d/"b.grim",az,el,[3.0])
for a in (91.,91.25,91.9):
    c,s=np.cos(np.radians(a)),np.sin(np.radians(a)); csv(d/"l.csv",[("a",[(3*c,-15,3*s),(3*c,5,3*s)])])
    v=Vehicle(d/"b.grim",E/"rocket.stl",units="inches"); v.add_line(E/"seam.grim",d/"l.csv",correct_slant=True); v.build(d/"v.grim"); F=field(d/"v_parts.grim")[4]
    print("seam at %.2f deg around the tube, seen from az 0 (the skin there is seen from elevation %.2f up)"%(a,a-90)); L=20*I
    for j,e in enumerate(el):
        rise=e-(a-90); right=[max(L*np.sqrt(4*k)/(4*np.pi)*abs(two_d(p_,n)) for p_ in (rise,)) if rise>=-.25 else 0 for n in ("HH","VV")] if rise>=0 else [0,0]
        if -.25<=rise<0: right=[L*np.sqrt(4*k)/(4*np.pi)*abs(two_d(0,n)) for n in ("HH","VV")]
        g=[abs(F[0,j,0,1]),abs(F[0,j,0,0])]; show=lambda x: "  none" if x<1e-9 else "%6.1f"%db(x)
        print("   el %5.2f  HH right %s GRIM %s | VV right %s GRIM %s"%(e,show(right[0]),show(g[0]),show(right[1]),show(g[1])))
