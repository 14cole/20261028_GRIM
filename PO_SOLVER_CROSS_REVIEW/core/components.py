from runpo import *
import time
for density in [1,2]:
 m._PIECES_ACROSS=80*density
 m._TUBES_ACROSS=40*density
 m._MAX_TRACED=20000*density**2
 m._MAX_PIECES=120000*density**2
 m._MAX_TUBES=40000*density**2
 t=m.to_axis_frame(model('four',1))
 start=time.process_time()
 s=m.MeshShape(t)
 obj=m.MeshBody(s)
 D,B=radar_frame_basis(A,E,90)
 f=[1,3,5,10]
 ed=obj.edges_at(f)
 old=obj._bounces
 print('density',density,'setup',time.process_time()-start,'pieces,rays,tubes',len(obj._corners),len(obj._traced),len(old.corners),flush=True)
 assert not len(ed.low.height)
 for tag,edge,reflect in [('surface',False,False),('surface_edge',True,False),('surface_bounce',False,True),('full',True,True)]:
  obj._bounces=old if reflect else None
  e=ed if edge else ed._replace(share=ed.share*0.)
  start=time.process_time()
  F=obj.fields(D,f,workers=1,edges=e)
  z=F[:,:,[0,2,2,1]].reshape(len(D),len(f),2,2)
  X=np.einsum('nai,nfab,nbj->nfij',B,z,B).reshape(len(A),len(E),len(f),4)[...,[0,3,1]]
  print(tag,time.process_time()-start,flush=True)
  np.save('ablate_%d_%s.npy'%(density,tag),X)
