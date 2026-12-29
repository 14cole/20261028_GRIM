"""FINDING shadows: once a mesh has more than 20,000 pieces, GRIM traces only one in ten or so. Finned rocket, one bounce, against GRIM's own answer with pieces four times finer, each traced."""
import sys, time
from po_bodies import *
from GRIM_Backend.geometry.frames import to_axis_frame, CAD2AXIS
from GRIM_Backend.po.calculation import mesh_estimate as me
g=float(sys.argv[2]); L=float(sys.argv[3])
az=np.arange(0,181,1.5); d,_,_=looks(np.tile(az,2),np.repeat([0.,15.],len(az))); dd=(d@np.array([[0,0,1.],[1,0,0],[0,1,0]]))@CAD2AXIS.T; A=np.tile(az,2)
P0,T0,M0=me._PIECES_ACROSS,me._MAX_TRACED,me._MAX_PIECES
def run(Y,pieces,traced,most):
    me._PIECES_ACROSS,me._MAX_TRACED,me._MAX_PIECES=pieces,traced,most
    t=time.time(); m=me.MeshBody(me.MeshShape(Y),bounces=1); F=m.fields(dd,np.array([g]),workers=1)[:,0,:2]
    return F,len(m._group),len(m._chosen),time.time()-t
for a_ in sys.argv[4:]:
    sides,step=int(a_.split(",")[0]),float(a_.split(",")[1])
    T,line,n=rocket(sides=sides,fins=4,L=L,R=0.1,nose=0.4,step=step); X=to_axis_frame(T@rot((0,0,1),3.).T)
    fine,*f=run(X,4*P0,10**7,4_000_000); print(f"{sides} sides, rings {step} m, {len(X)} triangles, {g:g} GHz, {L} m long; fine: {f[1]} points traced, {f[2]:.0f}s",flush=True)
    for name,tr in (("GRIM",T0),("GRIM with every piece traced",10**6)):
        F,*f=run(X,P0,tr,M0); out=[]
        for lo,hi in ((0,30),(31,75),(76,105),(106,149),(150,180)):
            s=(A>=lo)&(A<=hi); a=np.abs(db(F[s])-db(fine[s])); e=np.sqrt(np.mean(np.abs(F[s]-fine[s])**2)/np.mean(np.abs(fine[s])**2))
            out.append(f"{lo}-{hi}: {100*np.mean(a<3):.0f}% ({20*np.log10(e):.0f} dB)")
        a=np.abs(db(F)-db(fine)); print(f"   {name}: {f[0]} pieces, {f[1]} traced, {f[2]:.1f}s; looks within 3 dB (field off):",*out,f"  all {100*np.mean(a<3):.0f}%",flush=True)
