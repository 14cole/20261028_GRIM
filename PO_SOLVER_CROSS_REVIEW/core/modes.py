from runpo import *
import time,csv
from independent import grid
def trial(kind,n):
 t=m.to_axis_frame(model(kind,n));s=m.MeshShape(t)
 u=m.MeshBody(s);f=np.array([1,3,5,10])
 D,B=radar_frame_basis(A,E,90)
 ed=u.edges_at(f)
 old=u._bounces
 print(kind,n,len(s.triangles),len(u._corners),len(u._traced),len(old.corners),len(ed.length),flush=True)
 for b in [1,2,50]:
  if b==1:u._bounces=None
  else:
   u._bounces=old;u._bounces.limit=b-1
  tic=time.process_time()
  F=u.fields(D,f,workers=1,edges=ed)
  z=F[:,:,[0,2,2,1]].reshape(len(D),len(f),2,2)
  X=np.einsum('nai,nfab,nbj->nfij',B,z,B).reshape(len(A),len(E),len(f),4)[...,[0,3,1]]
  print(b, time.process_time()-tic, u.most_bounces.max(),u.left_over.max(),flush=True)
  np.savez(f'modes_{kind}_{n}_{b}.npz',amp=X,most=u.most_bounces,rest=u.left_over)
if __name__=='__main__':
 for arg in sys.argv[1:]:
  kind,n=arg.split('/');trial(kind,int(n))
