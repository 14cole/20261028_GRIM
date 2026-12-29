"""back_faces.py TREE KIND GHZ ...: a trial, not in GRIM. What if the faces of a low step count too that look away from the radar, with the sign that their
PO integral has (n . look < 0), and those that only the low step hides? For a step much lower than the wavelength there is no shadow, so a step down returns what a step up does, with the other sign.
Same bodies as low_steps.py and KIND ring (a collar as wide as WIDTH heights). Printed is PO without bounces less GHOST's exact solution, 0 to 10 | 10 to 30 degrees."""
from lib import *
from GRIM_Backend.po.calculation.mesh_estimate import _phase_integral, C0
TEXT=(Path(__file__).with_name('low_steps.py')).read_text().split("\nkind=sys.argv[2]")[0].split('from lib import *')[1]; exec(TEXT)
LIMIT=(.1,.14)     # a step counts as low up to the first height in wavelengths, and not at all from the second on
def missing(body,tri,looks,ghz,parts):
    """What PO leaves out at low steps: their faces that look away from the radar (with the sign of n . look), and those that a low step hides, such as the
    rear wall of a groove. Both count where the skin beside them is lit. parts: ((from z, to z) in m, height in m)."""
    k=2*math.pi*ghz*1e9/C0; out=np.zeros(len(looks),complex); mid=body._corners.mean(axis=1); size=np.maximum(np.linalg.norm(body._normals,axis=1),1e-300); radial=mid*[1,1,0]; radial/=np.maximum(np.linalg.norm(radial,axis=1),1e-12)[:,None]; occ=body._occluder
    for (low,high),h in parts:
        share=float(np.clip((LIMIT[1]-h/(C0/ghz/1e9))/(LIMIT[1]-LIMIT[0]),0,1)); some=np.flatnonzero((mid[:,2]>low)&(mid[:,2]<high)&(np.abs(body._normals[:,2])>.01*size))
        if not share or not len(some): continue
        for row,look in enumerate(looks):
            faced=body._normals[some]@look; up=radial[some]; lit=faced>0; group=body._group[some]; traced=lit&(group>=0)
            lit[traced]&=occ._rays_clear(body._traced[group[traced]],np.repeat(look[None],traced.sum(),0),occ.bias,None)
            clear=(up@look)>-.02; clear[clear]&=occ._rays_clear(mid[some][clear]+(1.01*h+1e-6)*up[clear],look+np.maximum(.02-up[clear]@look,0)[:,None]*up[clear],occ.bias,None)
            change=clear.astype(float)-lit; at=change*(clear|lit)!=0; at&=clear        # what is lit already and what stays hidden is as before
            path=2*k*(body._corners[some[at]]@look); out[row]+=share*(-1j*k/(2*math.pi))*np.sum(change[at]*faced[at]*_phase_integral(*path.T))
    return out
if __name__=='__main__':
    kind=sys.argv[2]; asp=np.arange(0,31,2.)
    for g in [float(v) for v in sys.argv[3:]]:
        for h in (1/32,1/16,1/8,1/4):
            wide={'ring':(1.,8.)}.get(kind,(1.,))
            for w in wide:
                if kind=='ring': l=ogive(4,20,40)+[(4,-30),(4+h,-30),(4+h,-30-w*h),(4,-30-w*h),(4,-48),(0,-48)]
                else: l=line(kind,h,0,0)
                ex=exact3(l,g,asp); tri=turned(l,36); body=MeshBody(MeshShape(tri),bounces=1); L=looks3(asp)
                old,new=(field(body,L,g,r)[:,0,:2] for r in (False,True)); more=missing(body,tri,L,g,[((-47.9*INCH,-29.9*INCH),h*INCH)])
                row=[]
                for name,f in (('main',old),('new',new),('with back faces',new+more[:,None])):
                    d=db(f)-ex; row.append(f'{name} '+', '.join(f'{p} {d[asp<=10,c].mean():+5.1f} {100*np.mean(np.abs(d[asp<=10,c])<=3):3.0f}% | {d[asp>10,c].mean():+5.1f} {100*np.mean(np.abs(d[asp>10,c])<=3):3.0f}%' for p,c in (('HH',1),('VV',0))))
                print(f'{kind} {h:.3f} in{f" x {w*h:.2f}" if kind=="ring" else ""} = {h*g/11.80285:.3f} wl at {g:g} GHz, exact {ex[0,0]:6.1f}: '+'  ||  '.join(row),flush=True)
