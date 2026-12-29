"""Slender round bodies with irregular triangles whose own radius is a small part of a wavelength: no edge may be found on them. m1.py TREE"""
from lib import *
t0=time.time()
def tell(name,line,tri,ghzs,reg=None,exact=True,asp=np.arange(0,181,3.)):
    body=MeshBody(MeshShape(tri),bounces=1); L=looks3(asp,.3)
    for g in ghzs:
        j,alone=JOINED(body.shape.roundings,np.array([WAVE/g])); w=(j.share[:,0]*j.length).sum()/INCH
        o,n=(db(field(body,L,g,r)[:,0,:2]) for r in (False,True)); ex=exact3(line,g,asp) if exact else o; some=ex>ex.max(0)-25
        print(f'{name:44s} {len(tri):6d} tri {g:4.1f} GHz: joined edges {w:6.2f} in (whole body {-line[-1][1]:.0f} in); '+' | '.join(f'{p} old {np.mean((o-ex)[some[:,k],k]):+.1f} max {np.abs((o-ex)[some[:,k],k]).max():.1f}, new {np.mean((n-ex)[some[:,k],k]):+.1f} max {np.abs((n-ex)[some[:,k],k]).max():.1f}, new-old max {np.abs((n-o)[some[:,k],k]).max():.1f}' for k,p in ((1,'HH'),(0,'VV')))+f'  {time.time()-t0:.0f} s',flush=True)
mk=lambda line,sides,sh,seed: RIMS['rings']([tuple(map(float,p)) for p in line],sides,sh,seed)
# a missile 5 in wide, ogive nose, sharp rear rim, at 0.5 to 1.5 GHz: radius 0.1 to 0.3 wavelengths
m=[tuple(p) for p in ogive(2.5,10,24)]+[(2.5,-40.),(0.,-40.)]
for sides,sh in ((24,.35),(40,.35),(14,.35)): tell(f'missile, 5 in wide, {sides} around, shaken {sh}',m,mk(m,sides,sh,1),(.5,1.,1.5),exact=False)
# a probe: 0.25 in wide, 4 in long, blunt tip
pr=[tuple(p) for p in arc(0,0,.125,90,-90,6)]+[(.125,-4.),(0.,-4.)]; pr[0]=(0.,.125)
for sides,sh in ((12,.35),(20,.35),(8,.3)): tell(f'probe, 0.25 in wide, {sides} around, shaken {sh}',pr,mk(pr,sides,sh,2),(3.,6.,10.),exact=False)
# a cone with a small round tip
r,half=.1,math.radians(8.); s=arc(0,0,r,90,-(90-8),6); L=6.; e=s[-1]; co=[(0.,r)]+[tuple(p) for p in s[1:]]+[(e[0]+L*math.tan(half),e[1]-L),(0.,e[1]-L)]
for sides,sh in ((24,.35),(40,.35)): tell(f'cone 8 deg, tip radius 0.1 in, {sides} around',co,mk(co,sides,sh,3),(1.5,3.,6.),exact=False)
