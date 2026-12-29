"""t10.py TREE: blocks with materials: does each piece of the outline get the material of the solid that lies there? thin coated layers of their own, coated nose, coated sleeve"""
from bod import *
L,R=1.6,.1; nose=ogive(L,R,.4); H=1.2; front=[*nose,(0,H)]; back=[(0,H),(R,H),(R,0),(0,0)]; print(TREE)
def one(name,parts,mats,true):
    """mats: material number of each part; true(z, r) -> material that the radar sees there"""
    T=np.concatenate([p[1] for p in parts]); s=np.repeat(mats,[len(p[1]) for p in parts])
    try: sh=MeshShape(np.asarray(T,np.float32).astype(float),skin=s); b=rb.find_round_body(sh.triangles,sh.skin)
    except Exception as e: print(f'{name:58s} {type(e).__name__} {str(e)[:90]}',flush=True); return
    if b is None: print(f'{name:58s} no round body'); return
    o=b.outline; m=(o[1:]+o[:-1])/2; ln=np.linalg.norm(np.diff(o,axis=0),axis=1); a=2*np.pi*m[:,0]*ln; want=np.array([true(z,r) for r,z in m]); bad=want!=b.skin
    long=ln>.002; print(f"{name:58s} {'REFUSED: materials that go around only in part' if b.mixed>.03 else 'taken'}, mixed {b.mixed:.3f}, wrong material on {100*a[bad].sum()/a.sum():.1f}% of the outline"+(f" (longest such piece {1e3*ln[bad].max():.0f} mm)" if bad.any() else '')+f", radius at the layer {1e3*o[(o[:,1]>.35)&(o[:,1]<.85),0].max() if ((o[:,1]>.35)&(o[:,1]<.85)).any() else 0:.1f}",flush=True)
F,B=('body',rev(front,36,3),front),('body',rev(back,40,3),back)
one('coated nose, bare tube',[F,B],[1,0],lambda z,r: 1 if z>H-1e-6 else 0)
one('bare nose, coated tube in long triangles',[F,('body',rev(back,40,3,None),back)],[0,1],lambda z,r: 0 if z>H-1e-6 else 1)
for t in (.3,.5,1.,1.5,2.,3.,5.):
    for step in (.05,None):
        lay=tube(R,R+t/1e3,.3,.9); S=('body',rev(lay,40,5,step),lay)
        one(f'coated layer of {t} mm around a bare rocket of one solid'+(', long triangles' if step is None else ''),[('body',rev([*nose,(R,0),(0,0)],36,3,step),None),S],[0,1],lambda z,r: 1 if .3-1e-6<=z<=.9+1e-6 and r>R+1e-7 else 0)
for t in (.5,1.,2.,5.):
    lay=tube(R,R+t/1e3,.0,1.2); one(f'coated layer of {t} mm around the whole tube, nose bare',[F,B,('body',rev(lay,40,5),lay)],[0,0,1],lambda z,r: 0 if z>H-1e-6 or r<R+1e-7 else 1)
