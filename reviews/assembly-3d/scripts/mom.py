"""Vector surface-current solver for homogeneous closed PEC bodies. exp(+i wt).
RWG without edge-length multiplier. Each edge carries opposite fluxes on the two
adjacent triangles. Complex symmetric Galerkin testing (no conjugation).
"""
from pathlib import Path
import numpy as np,scipy.linalg as la,ctypes as ct,time
from scipy.signal import resample
from scipy.sparse import csr_matrix
lib=ct.CDLL(str(Path(__file__).with_name('galerkin.so')))
lib.impedance.argtypes=[ct.c_int,ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_void_p,ct.c_double,ct.c_int,ct.c_void_p]
lib.impedance.restype=None
def topology(meshes):
 # Each paired triangle/edge basis is distinct. Matrices for each physical
 # vehicle are principal submatrices. Extra trial functions never enter a solve.
 vertex={};tri={};total={};systems=[]
 for V,F in meshes:
  ind=np.array([vertex.setdefault(tuple(p),len(vertex)) for p in V])
  ed={};ids=[]
  for f in ind[F].tolist():
   i=f.index(min(f));f=tuple(f[i:]+f[:i])
   t=tri.setdefault(f,len(tri))
   for j in range(3):
    x,y=f[(j+1)%3],f[(j+2)%3]
    e=3*t+j
    if (y,x) in ed:
     other=ed.pop((y,x));key=(e,other) if x<y else (other,e)
     ids.append(total.setdefault(key,len(total)))
    else:
     assert (x,y) not in ed
     ed[(x,y)]=e
  assert len(ed)==0 and len(set(ids))==len(ids)==3*len(F)//2
  systems.append(np.array(ids))
 common=sorted(set.intersection(*[set(x) for x in systems]))
 order=common+sorted(set(range(len(total)))-set(common))
 inv=np.argsort(order)
 v=np.array(list(vertex),float)
 triangles=np.ascontiguousarray(v[np.array(list(tri))])
 rwg=np.array(list(total))[order]
 nr=len(rwg)
 P=csr_matrix((np.tile([1.,-1.],nr),rwg.ravel(),np.arange(0,nr*2+1,2)),shape=(nr,len(tri)*3))
 return triangles,P,[np.sort(inv[s])[len(common):]-len(common) for s in systems],len(common)
def impedance(t,P,k,qual):
 R=P.T.tocsr();offset=np.asarray(R.indptr,np.int32);values=np.asarray((R.indices+1)*R.data,np.int32)
 N=P.shape[0];Z=np.zeros((N,N),complex,order='C')
 lib.impedance(len(t),t.ctypes.data,N,offset.ctypes.data,values.ctypes.data,k,qual,Z.ctypes.data)
 return Z
def looks(az,el):
 a,e=np.deg2rad(np.meshgrid(az,el,indexing='ij')).reshape(2,-1)
 c,s=np.cos(a),np.sin(a);h,v=np.cos(e),np.sin(e)
 return np.stack([c*h,s*h,v],1),np.stack([v*c,v*s,-h],1),np.stack([-s,c,h*0],1)
def quad():
 for r,w in [(.470142064105115,.132394152788506),(.101286507323456,.125939180544827)]:
  for i in range(3):yield np.roll([r,r,1-2*r],i),w
 yield np.ones(3)/3,.225
def excitation(t,P,k,d,V,H):
 B=np.empty((P.shape[0],len(d)*2),complex,order='F')
 # Integral over a triangle of (r-v) exp(ik d.r), evaluated about centroid.
 c=t.mean(1);dc=c[:,None,:]-t
 rule=[(np.einsum('i,jik->jk',u,t),w*.5) for u,w in quad()]
 for j in range(0,len(d),96):
  S=slice(j,j+96);m=len(d[S])
  g=np.zeros((len(t),m),complex);mom=np.zeros((len(t),3,m),complex)
  for r,w in rule:
   e=np.exp((1j*k)*(r@d[S].T))*w;g+=e
   mom+=(r-c)[:,:,None]*e[:,None,:]
  for h,pol in enumerate((V,H)):
   part=np.einsum('tij,ji->tj',mom,pol[S])
   val=part[:,None,:]+(dc.reshape(-1,3)@pol[S].T).reshape(len(t),3,m)*g[:,None,:]
   B[:,h*len(d)+j:h*len(d)+j+m]=P@val.reshape(-1,m)
 return B
def far(B,Y):
 v,h=np.hsplit(B,2);y,z=np.hsplit(Y,2)
 dot=lambda a,b:-np.einsum('ij,ij->j',a,b)
 return np.stack([dot(v,y),dot(h,z),dot(v,z),dot(h,y)],1)
def solve(meshes,k,az,el,qual=0,check=False):
 t0=time.perf_counter()
 T,P,sets,m=topology(meshes)
 Z=impedance(T,P,k,qual)
 t1=time.perf_counter()
 B=excitation(T,P,k,*looks(az,el))
 t2=time.perf_counter()
 B1=B[:m];B2=B[m:]
 # Restrict the dense solve to the shared block plus each exact Schur complement.
 rhs=np.empty((m,B.shape[1]+len(Z)-m),complex,order='F')
 rhs[:,:B.shape[1]]=B1;rhs[:,B.shape[1]:]=Z[:m,m:]
 left=Z[m:,:m]
 if check:Z0=Z.copy()
 LU=la.lu_factor(Z[:m,:m].T,overwrite_a=True,check_finite=False)
 res=la.lu_solve(LU,rhs,overwrite_b=True,trans=1,check_finite=False)
 Y=res[:,:B.shape[1]];W=res[:,B.shape[1]:]
 fixed=far(B1,Y)
 E=B2-left@Y
 M=Z[m:,m:]-left@W
 del LU
 t3=time.perf_counter()
 result=[]
 for ix in sets:
  if len(ix):
   b=E[ix]
   lu=la.lu_factor(M[np.ix_(ix,ix)].T,overwrite_a=True,check_finite=False)
   y=la.lu_solve(lu,b,trans=1,check_finite=False)
   add=far(b,y)
  else:add=0.
  f=fixed+add
  result.append(f.reshape(len(az),len(el),4))
  if check:
   I=np.r_[np.arange(m),m+ix]
   y0=la.solve(Z0[np.ix_(I,I)],B[I])
   fd=far(B[I],y0)
   print('direct error',abs(f-fd).max(),'linear rel',la.norm(Z0[np.ix_(I,I)]@y0-B[I])/la.norm(B[I]),flush=True)
 result=np.array(result)
 print('T',len(T),'union',len(Z),'shared',m,'extra',max(map(len,sets)),'seconds Z B LU rest',np.round(np.diff([t0,t1,t2,t3,time.perf_counter()]),3),'reciprocity',abs(result[...,2]-result[...,3]).max(),flush=True)
 return result[...,:3]
