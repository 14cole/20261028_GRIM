"""sect1.py TREE SEED [GHZ]: one of the random sections in detail"""
import sys; a=list(sys.argv); sys.argv=[a[0],a[1],'0','0']
from sect import *
seed=int(a[2]); kinds=(a[4] if len(a)>4 else 'box,trap,wedge,facet,step,rib,notch').split(','); kind=kinds[seed%len(kinds)]; P,Rr,st=make(kind,seed); g=float(np.random.default_rng(seed+10**6).choice([1.,1.5,2,3,4,6])); g=float(a[3]) if len(a)>3 and float(a[3]) else g
wl=11.80285/g; print(kind,g,'GHz; corners in wavelengths',np.round(P/wl,3).tolist(),'radii',np.round(Rr/wl,3).tolist(),'steps',st.tolist())
ang=np.arange(0,360,10.); p=orient(fillet(P,Rr,st)); ex=exact2(orient(fillet(P,Rr,np.maximum(st,12))),g,ang); B=MeshBody(MeshShape(extruded(p,2.)),bounces=1); o,w=(db(field(B,looks2(ang),g,r)[:,0,:2],2.) for r in (False,True)); S=MeshBody(MeshShape(extruded(orient(P),2.)),bounces=1); so,sn=(db(field(S,looks2(ang),g,r)[:,0,:2],2.) for r in (False,True))
print('ang',row(ang)); 
for k,pol in ((1,'HH'),(0,'VV')): print(pol); print(' ex',row(ex[:,k])); print(' old',drow((o-ex)[:,k])); print(' new',drow((w-ex)[:,k])); print(' sharp old',drow((so-ex)[:,k])); print(' sharp new',drow((sn-ex)[:,k]))
