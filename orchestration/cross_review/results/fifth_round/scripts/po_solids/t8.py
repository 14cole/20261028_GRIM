"""t8.py TREE: a conduit along the tube, or a wide lug, of one solid with the tube. Does GHOST's outline take it for a sleeve all the way around?"""
from t6 import *
L,R=2.,.1; H=1.6; nose=ogive(L,R,L-H,12); print(TREE)
def body(z1,z2,h,ws,split,n=36,step=None,cen=(.6,),ch=0.):
    low=[(R,z2),(R,z1),(R,0),(0,0)]; line=[(0,H),(R,H),*low] if split else [*nose,*low]; lz=np.array(line); line2=[]
    for p,q in zip(lz[:-1],lz[1:]): line2+= [tuple(p)] if abs(p[1]-z2)<1e-12 and abs(q[1]-z1)<1e-12 and step is None else [tuple(x) for x in rows([p,q],step)[:-1]]
    line2+= [tuple(lz[-1])]; z=np.array(line2)[:,1]; js=np.flatnonzero((z[:-1]<=z2+1e-12)&(z[1:]>=z1-1e-12)&(np.array(line2)[:-1,0]>.99*R)); j=int(js[0]) if len(js)==1 else None
    if j is None: raise SystemExit('rows')
    front=[*nose,(0,H)]; F=finned2(line2,j,cen,ws/2/R,n,.013,h,-ch,ch); return ([('body',rev(front,36,3),front)] if split else [])+[('body',F,line)]
for z1,z2,h,w,cen,what in ((.2,1.4,.02,.04,(.6,),'conduit 1.2 m, 40 mm wide, 20 mm high'),(.2,1.4,.02,.08,(.6,),'conduit 1.2 m, 80 mm wide, 20 mm high'),(.2,1.4,.01,.04,(.6,),'conduit 1.2 m, 40 mm wide, 10 mm high'),(.2,1.4,.01,.04,(.6,.6+np.pi),'two conduits 1.2 m, 40 mm wide, 10 mm high'),(.2,1.4,.01,.06,(.6,),'conduit 1.2 m, 60 mm wide, 10 mm high'),(.7,.8,.02,.04,(.6,),'lug 100 mm long, 40 mm wide, 20 mm high'),(.7,.8,.01,.04,(.6,),'lug 100 mm long, 40 mm wide, 10 mm high')):
    for split in (False,True):
        parts=body(z1,z2,h,w,split); T=np.concatenate([p[1] for p in parts])
        try: b=rb.find_round_body(MeshShape(np.asarray(T,np.float32).astype(float)).triangles)
        except Exception as e: print(what,split,type(e).__name__,str(e)[:80]); continue
        o=b.outline; q=(o[:,1]>z1-.01)&(o[:,1]<z2+.01); print(f"{what:46s} {'nose + tube' if split else 'one solid  '}: {'WRONG, a sleeve all around of' if o[q,0].max()>R+.6*h else 'right, radius there'} {1e3*o[q,0].max():.0f} mm, length {np.ptp(o[:,1]):.2f}, shown {b.shown:.3f}, taken out {len(getattr(b,'drawn',()))} of {len(T)}",flush=True)
