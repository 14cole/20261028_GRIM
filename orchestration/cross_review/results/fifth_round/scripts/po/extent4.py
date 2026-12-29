"""edges at the tip of the fin, alone and with a far body"""
from flat import *
thick,n,far,g=.06,6,240,3.
P=np.array([(0,0),(-6,0),(-7,5),(-4,5)],float)
t=slab(P,thick/2,n,None,inner=False,corner_deg=45); tet=np.array([[(0,0,0),(0,1,0),(1,0,0)],[(0,0,0),(1,0,0),(0,0,1)],[(0,0,0),(0,0,1),(0,1,0)],[(1,0,0),(0,1,0),(0,0,1)]],float)*.05*INCH+np.array([-3*INCH,far*INCH,0]); both=np.r_[t,tet]
np.set_printoptions(linewidth=250,suppress=True,precision=4)
for name,x in (('alone',t),('far',both)):
    B=MeshBody(MeshShape(x),bounces=1); r=B.shape.roundings
    for rule in (True,False):
        SR.Roundings.joined=JOINED if rule else none; e=B.edges_at([g]); SR.Roundings.joined=JOINED
        near=np.abs(e.middle[:,1]/INCH-5)<.1; lx=np.einsum('ij,ij->i',e.along,[[1,0,0]]*len(e.length)); s=near&(np.abs(lx)>.9)&(np.abs(e.middle[:,0]/INCH+5.5)<1.4); tot=(e.share[:,0]*e.length)[s].sum()/INCH
        print(name,'rule' if rule else 'old','edges along the tip',int(s.sum()),'share*length in',tot.round(3))
        key=np.round(np.c_[e.middle[s][:,1:]/INCH,e.faces[s][:,0],e.faces[s][:,1],np.degrees(e.angle[s]),np.degrees(e.doubt[s])],4); u,i=np.unique(key,axis=0,return_inverse=True); w=np.bincount(i.ravel(),(e.share[:,0]*e.length)[s]/INCH)
        for a,b in list(zip(u,w))[:14]: print('   y,z',a[:2],'n1',a[2:5],'n2',a[5:8],'angle',a[8],'doubt',a[9:],'share*length',b.round(3))
    tip=(np.abs(r.middle[:,1]/INCH-5)<.1)&(np.abs(r.side[:,0])>.99)&(np.abs(r.middle[:,0]/INCH+5.5)<1.4); print('   bends at the tip (z, turn, sharp, drawn):',sorted({(round(z,4),round(q,1),bool(a),bool(b)) for z,q,a,b in zip(r.middle[tip,2]/INCH,np.degrees(r.turn[tip]),r.sharp[tip],r.drawn[tip])}))
