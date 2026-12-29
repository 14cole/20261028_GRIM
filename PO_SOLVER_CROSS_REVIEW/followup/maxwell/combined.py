"""Compare electric, magnetic and equal-weight combined boundary equations for closed PEC targets."""
from cyclic import *
from scipy.linalg.lapack import zgecon
from mie_ref import mie
import csv
magnetic=ct.CDLL(str(Path(__file__).with_name('magnetic.so').absolute())).magnetic
magnetic.argtypes=orbit.argtypes;magnetic.restype=None
def system(tri,frequency,N=1,az=A,el=E,quality=0,weights=(0.,.5,1.),cond=False):
 t,ed,ne=mesh(tri)
 if N>1:perm,idx,sign=order(t,N)
 else:
  perm=np.arange(1,ne+1,dtype=np.int32)
  idx=np.arange(ne)[None,:];sign=np.ones_like(idx)
 count=ne//N
 d,v,h=grid(az,el);k=2*np.pi*frequency/.299792458
 f,g,hi=(q7,quad(4),quad(14)) if quality else (q3,q7,quad(8))
 tic=time.process_time()
 def assemble(operator):
  Z=np.zeros((count,N,count),complex)
  operator(t.ctypes.data,len(t),ne,ed.ctypes.data,f.ctypes.data,len(f),g.ctypes.data,len(g),hi.ctypes.data,len(hi),k,Z.ctypes.data,perm.ctypes.data,count)
  return Z
 TM=assemble(magnetic) if min(weights)<1 else None
 TE=assemble(orbit) if max(weights)>0 else None
 if TE is not None:TE*=1j*k
 form=time.process_time()-tic
 print('matrix',ne,N,round(form,3),flush=True)
 # Test plane wave E and testing right side n cross H for propagation along -d.
 B=np.zeros((ne,2,len(d)),complex);H=np.zeros_like(B)
 normals=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
 normals/=np.linalg.norm(normals,axis=1)[:,None]
 nd=normals@d.T
 nb=[normals@e.T for e in (v,h)]
 for r,s,u,w in quad(4) if quality else q7:
  x=t[:,0]*r+t[:,1]*s+t[:,2]*u
  phase=np.exp(1j*k*(x@d.T))*w*.5
  for j in range(3):
   edge=abs(ed[:,j])-1
   base=phase*np.sign(ed[:,j,None])
   a=x-t[:,j]
   ad=a@d.T
   for p,e in enumerate([v,h]):
    ae=a@e.T
    np.add.at(B[:,p],edge,base*ae)
    np.add.at(H[:,p],edge,base*(ae*nd-ad*nb[p]))
 B=B[idx]*sign[:,:,None,None]; H=H[idx]*sign[:,:,None,None]
 rx=np.fft.fft(B,axis=0);ry=np.fft.fft(H,axis=0)
 out=[];diagnostics=[]
 def diagonal(T,j):
  U=np.array(T[:,0],order='F',copy=True)
  for i in range(1,N):U+=T[:,i]*np.exp(2j*np.pi*i*j/N)
  return U
 for alpha in weights:
  X=np.empty_like(rx)
  RHS=alpha*rx+(1-alpha)*ry
  worst=1
  for j in range(N):
   if alpha==1:U=diagonal(TE,j)
   else:
    U=diagonal(TM,j)
    if alpha>0:
     U*=1-alpha
     U+=diagonal(TE,j)*alpha
   if cond:norm=np.linalg.norm(U,1)
   fac=lu_factor(U,overwrite_a=True,check_finite=False)
   if cond:worst=min(worst,zgecon(fac[0],norm)[0])
   X[j]=lu_solve(fac,RHS[j].reshape(count,-1),check_finite=False).reshape(RHS[j].shape)
   del U,fac
  J=np.fft.ifft(X,axis=0)
  F=-1j*k*np.einsum('kiam,kibm->mab',B,J)/(4*np.pi)
  out.append(F.reshape(len(az),len(el),4)[...,[0,3,1,2]])
  diagnostics.append([alpha,ne,form,time.process_time()-tic,worst if cond else np.nan,np.linalg.norm(J)/np.sqrt(2*len(d)),np.abs(F[:,0,1]-F[:,1,0]).max()])
  print('solution',alpha,round(time.process_time()-tic,2),np.round(diagnostics[-1][-3:],8),flush=True)
 return np.array(out),np.array(diagnostics)
def balls():
 import trimesh
 aa=[0,23,45,85,137,240];ee=[0,20,60]
 with open('spheres.csv','w') as out:
  w=csv.writer(out);w.writerow('GHz n method az el pol exact_dBsm result_dBsm delta_dB ref_depth complex_diff_m'.split())
  for freq in (1,3,5):
   r=mie(.05,freq)
   for n in (1,2,3):
    t=trimesh.creation.icosphere(n,.05).triangles
    y,q=system(t,freq,az=aa,el=ee,cond=True)
    for l,s in enumerate(['MFIE','CFIE','EFIE']):
     print(freq,n,s,np.round([abs(level(y[l,:,:,:2])-level(r)).max(),abs(y[l,:,:,:2]-r).max()],8))
     for i,j,p in np.ndindex(len(aa),len(ee),2):
      z=y[l,i,j,p]
      w.writerow([freq,n,s,aa[i],ee[j],['VV','HH'][p],level(r),level(z),level(z)-level(r),0,abs(z-r)])
    out.flush()
if __name__=='__main__':
 for query in sys.argv[1:]:
  if query=='sphere':balls();continue
  name,freq,n,group=query.split('/')
  N=4 if name in ['plain','four','cup','straight'] else (2 if name=='wing' else 1)
  if group=='dense':N=1
  wts={'both':(0.,.5,1.),'m':(0.,),'e':(1.,),'fine':(0.,.5,1.),'dense':(0.,.5,1.)}[group]
  print(query,flush=True)
  amps,info=system(model(name,int(n)),float(freq),N,quality=group=='fine',weights=wts,cond=True)
  np.savez(query.replace('/','_')+'.npz',amp=amps,info=info)
