"""Continuity check at a roll-choice boundary, using two angular separations."""
from experiments import *
from intrinsic import candidate,prepare
def db(x):return 10*np.log10(4*np.pi*abs(x)**2+1e-100)
def probe(k):
 t,a,e,f=get(k)
 p,c,frames=candidate(t)
 R=frames[0];z=R[:,2];x=R[:,0];y=R[:,1]
 # For a quadruply symmetric mesh the two minimal x projections tie along the negative diagonal.
 aspects=np.array([0,15,30,60,75,85])
 epsilons=[1.e-5,1.e-8]
 rays=[]
 for eps in epsilons:
  for aspect in aspects:
   for side in [-1,1]:
    q=np.deg2rad(225.+side*eps)
    w=np.deg2rad(aspect)
    d=np.cos(w)*(np.cos(q)*x+np.sin(q)*y)+np.sin(w)*z
    h=np.cross([0.,0.,1.],d);h/=np.linalg.norm(h)
    rays.append([d,np.cross(h,d),h])
 U=np.array(rays)
 for method in ['raw','new']:
  if method=='raw':pts,D,B,c,n=raw(t,U,a,e,'compound')
  else:pts,D,B,c,n=prepare(t,U)
  H=m.MeshBody(m.MeshShape(pts))
  field=H.fields(D,f,workers=1)
  J=field[:,:,[0,2,2,1]].reshape(len(D),len(f),2,2)
  data=np.einsum('nai,nfab,nbj->nfij',B,J,B).reshape(len(D),len(f),4)[:,:,[0,3,1]]*phase(U,c,f)
  X=db(data)
  for i in range(0,len(U),2):
   az,el=np.rad2deg(np.arctan2(U[i:i+2,0,1],U[i:i+2,0,0])),np.rad2deg(np.arcsin(U[i:i+2,0,2]))
   for l,p in np.ndindex(X.shape[1:]):
    a0=X[i,l,p];a1=X[i+1,l,p]
    yield [k,method,epsilons[(i//2)//len(aspects)],aspects[(i//2)%len(aspects)],f[l],['VV','HH','VH'][p],az[0]%360,el[0],az[1]%360,el[1],a0,a1,a1-a0,X.max()-a0,X.max()-a1,abs(data[i+1,l,p]-data[i,l,p]),np.linalg.norm(D[i]-D[i+1])]
with open('seam.csv','w') as fp:
 w=csv.writer(fp);w.writerow('model method eps_deg aspect GHz pol az_minus el_minus az_plus el_plus minus_dBsm plus_dBsm change_dB minus_depth plus_depth amp_diff_m internal_dir_distance'.split())
 for k in ['rocket','four']:
  w.writerows(probe(k));fp.flush()
