"""sweep.py TREE: fine frequency sweep. Largest second difference (kink/jump) of the complex field and of dB between neighbors, new vs old;
alone vs in sweep; single looks vs many"""
from my import *
shapes=load(R/'PO_thin_edges/shapes.py'); box=load(R/'UPD-212/rounded_block.py')['block']
from shapes17 import *

C={'fin r=1 chord 12':(extruded(plate(12,2,12),1.),np.geomspace(2.5,7.5,221)),
   'fin r=1 chord 12, 4 steps':(extruded(plate(12,2,4),1.),np.geomspace(2.5,7.5,221)),
   'disk 6x1':(turned(disk(6,1.,.5,8),48),np.geomspace(5,15,221)),
   'block r.3 4x3x1':(box((4,3,1.),.3,6),np.geomspace(8,24,221)),
   'rocket rim r.5':(turned(ogive(4,20,30)+[(4,-39.5)]+[tuple(p) for p in arc(3.5,-39.5,.5,0,-90,6)[1:]]+[(0,-40)],48),np.geomspace(5,15,221))}
az=np.radians(np.array([0,3,7,15,25,40,60,80,95,120,150,175,180.])); 
Lxy=np.r_[[ (math.cos(a),0,math.sin(a)) for a in az],[(math.cos(a)*math.cos(.4),math.sin(.4),math.sin(a)*math.cos(.4)) for a in az]]
Lz=np.r_[[ (math.sin(a),0,math.cos(a)) for a in az],[(math.sin(a)*math.cos(.4),math.sin(a)*math.sin(.4),math.cos(a)) for a in az]]
for name,(t,F) in C.items():
    L=Lz if name[0] in 'dr' else Lxy
    B=MeshBody(MeshShape(t),bounces=1); t0=time.time()
    o,n=(field(B,L,F,r)[...,:2] for r in (False,True)); 
    peak=np.abs(o).max(axis=0,keepdims=True)
    dif=n-o                       # what the rule adds
    step=np.abs(np.diff(np.log(np.abs(n)+1e-12),axis=1))*8.686; stepo=np.abs(np.diff(np.log(np.abs(o)+1e-12),axis=1))*8.686
    strong=(np.abs(n[:,1:])>peak[:,1:]*.1)&(np.abs(n[:,:-1])>peak[:,:-1]*.1)
    jump=np.where(strong,step-stepo,0); i=np.unravel_index(np.argmax(jump),jump.shape)
    # second difference relative to local size
    dd=np.abs(np.diff(dif,2,axis=1)); rel=dd/np.maximum(np.abs(n[:,1:-1]),.1*peak[:,1:-1]); j=np.unravel_index(np.argmax(rel),rel.shape)
    print(f'{name}: {len(t)} tri {time.time()-t0:.0f} s; largest extra step {jump[i]:.2f} dB (old there {stepo[i]:.2f}) at look {i[0]} {F[i[1]]:.2f} GHz pol {i[2]}; largest kink of new-old {rel[j]:.3f} of level at look {j[0]} {F[j[1]+1]:.2f} GHz pol {j[2]}',flush=True)
    # alone
    some=[0,37,111,150,220]
    a=np.concatenate([field(B,L,[F[f]],True)[...,:2] for f in some],1); d=np.abs(np.abs(a)-np.abs(n[:,some]))/peak[:,some]; print(f'   alone against in sweep, of peak: {d.max():.2e}')
    one=np.concatenate([field(B,L[k:k+1],F[some],True)[...,:2] for k in range(len(L))],0); print(f'   single looks against many, of peak: {(np.abs(one-n[:,some])/peak[:,some]).max():.2e}',flush=True)
    np.savez(f'sweep_{name[:9].replace(" ","_")}.npz',F=F,o=o,n=n)
