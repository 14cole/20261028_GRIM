from independent import *
from models import *
orbit=ct.CDLL(str(Path(__file__).with_name('orbit.so').absolute())).orbit
orbit.argtypes=[*fill.argtypes,D,I];orbit.restype=None
def order(t,N=4):
 # Orbit of directed unit-flux RWGs under a rotation about y
 v,ix=np.unique(t.reshape(-1,3).round(11),axis=0,return_inverse=True)
 vmap={tuple(a):i for i,a in enumerate(v)}
 rot=v[:,[2,1,0]]*[-1,1,1] if N==4 else v*[-1,1,-1]
 turns=np.array([vmap[tuple(a)] for a in rot])
 ix=ix.reshape(-1,3)
 edges=np.unique(np.sort(np.stack([np.roll(ix,1,1),np.roll(ix,-1,1)],2).reshape(-1,2),1),axis=0)
 emap={tuple(a):i for i,a in enumerate(edges)}
 orig=np.array([emap[tuple(sorted(e))] for e in turns[edges]])
 # Check triangular connectivity under the proposed symmetry
 assert {tuple(sorted(t)) for t in ix}=={tuple(sorted(t)) for t in turns[ix]}
 sign=np.sign(np.diff(turns[edges],axis=1).ravel())
 perm=np.zeros(len(edges),dtype='i')
 # Prefer consecutive angular sectors to avoid forming rows twice
 index=np.argsort((np.arctan2(v[edges].mean(1)[:,2],v[edges].mean(1)[:,0])+np.pi/16)%(2*np.pi))
 count=len(edges)//N
 i=0
 for j in index:
  if perm[j]:continue
  i+=1;s=1
  for r in range(N):
   assert not perm[j]
   perm[j]=s*(i+count*r);s*=sign[j];j=orig[j]
 assert i==count
 ids=np.argsort(abs(perm)).reshape(N,-1)
 return perm,ids,np.sign(perm[ids])
def cyclic(kind,n,f,modes=4):
 t,ed,ne=mesh(model(kind,n))
 perm,idx,sign=order(t,modes);count=ne//modes
 l,v,h=grid(A,E);k=2*np.pi*f/.299792458
 far,near,hi=q3,q7,quad(8)
 Z=np.zeros((count,modes,count),complex)
 now=time.perf_counter()
 orbit(t.ctypes.data,len(t),ne,ed.ctypes.data,far.ctypes.data,len(far),near.ctypes.data,len(near),hi.ctypes.data,len(hi),k,Z.ctypes.data,perm.ctypes.data,count)
 print('form',kind,n,f,ne,time.perf_counter()-now,flush=True)
 B=np.zeros((ne,2,len(l)),complex)
 for r,s,u,w in q7:
  x=t[:,0]*r+t[:,1]*s+t[:,2]*u
  phase=np.exp(1j*k*(x@l.T))*w*.5
  for j in range(3):
   for p,b in enumerate([v,h]):
    np.add.at(B[:,p],abs(ed[:,j])-1,((x-t[:,j])@b.T)*phase*np.sign(ed[:,j,None]))
 B=B[idx]*sign[:,:,None,None]
 R=np.fft.fft(B,axis=0)
 X=np.empty_like(R)
 for j in range(modes):
  U=np.asfortranarray(Z[:,0])
  for i in range(1,modes):U+=Z[:,i]*np.exp(2j*np.pi*i*j/modes)
  X[j]=lu_solve(lu_factor(U,overwrite_a=True,check_finite=False),R[j].reshape(count,-1),check_finite=False).reshape(R[j].shape)
 J=np.fft.ifft(X,axis=0)
 F=-np.einsum('kiam,kibm->mab',B,J)/(4*np.pi)
 print('end',time.perf_counter()-now,flush=True)
 return F.reshape(len(A),len(E),4)[...,[0,3,1]]
if __name__=='__main__':
 for arg in sys.argv[1:]:
  kind,f,n=arg.split('/')
  y=cyclic(kind,int(n),int(f),2 if kind=='wing' else 4)
  q=Path('ref_'+arg.replace('/','_')+'.npy')
  if q.exists():print('match',abs(y-np.load(q)).max(),flush=True)
  else:np.save(q,y)
