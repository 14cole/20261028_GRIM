"""Exact reuse of RWG supports for a family of changed closed PEC boundaries."""
from independent import *
from models import *
import csv,resource
part=ct.CDLL(str(Path(__file__).with_name('part.so').absolute())).part
part.argtypes=fill.argtypes+[I];part.restype=None
def prepare(kind,n):
 t,ed,ne=mesh(model(kind,n))
 supports=[[] for i in range(ne)]
 for j,row in enumerate(ed):
  for a,e in enumerate(row):
   # Exact numerical identity, orientation and vertex numbering of each incident panel.
   supports[abs(e)-1].append((int(np.sign(e)),a,t[j].tobytes()))
 return t,ed,{tuple(sorted(s)):j for j,s in enumerate(supports)}
def data(t,ed,ne,freq,blocked):
 k=2*np.pi*freq/.299792458
 Z=np.zeros((ne,ne),complex,order='F')
 hi=quad(8)
 part(t.ctypes.data,len(t),ne,ed.ctypes.data,q3.ctypes.data,len(q3),q7.ctypes.data,len(q7),hi.ctypes.data,len(hi),k,Z.ctypes.data,blocked)
 # Build all RHS on first call, only those with changed support thereafter.
 d,v,h=grid(A,E);B=np.zeros((ne,2,len(d)),complex)
 keep=(abs(ed)>blocked).any(1)
 t=t[keep];ed=ed[keep]
 for r,s,u,w in q7:
  x=t[:,0]*r+t[:,1]*s+t[:,2]*u
  wave=np.exp(1j*k*(x@d.T))*w*.5
  for j in range(3):
   for p,b in enumerate([v,h]):
    np.add.at(B[:,p],abs(ed[:,j])-1,((x-t[:,j])@b.T)*wave*np.sign(ed[:,j,None]))
 return Z,B.reshape(ne,-1)
def bilinear(L,J):
 return -np.einsum('ipm,iqm->mpq',L.reshape(len(L),2,-1),J.reshape(len(J),2,-1))/(4*np.pi)
def solve_family(kinds,n,freq,share):
 tic=time.process_time();w0=time.perf_counter()
 shared=set()
 if share:
  geos=[prepare(k,n) for k in kinds]
  shared=set.intersection(*[set(p[-1]) for p in geos])
 K=len(shared)
 acc=[];timer=[]
 for i,k in enumerate(kinds):
  if share:
   t,ed,supp=geos[i];ne=len(supp)
   order=np.array([supp[s] for s in sorted(shared)]+[j for s,j in supp.items() if s not in shared])
   perm=np.argsort(order)+1
   ed=np.ascontiguousarray(perm[abs(ed)-1]*np.sign(ed),dtype='i')
  else:t,ed,ne=mesh(model(k,n))
  Z,B=data(t,ed,ne,freq,K if i else 0)
  if not share:
   y=bilinear(B,lu_solve(lu_factor(Z,overwrite_a=True,check_finite=False),B,check_finite=False))
  else:
   if not i:
    # Factor the unchanged submatrix once. The off-diagonal reciprocal blocks are transposes.
    L=lu_factor(Z[:K,:K],check_finite=False)
    x0=lu_solve(L,B[:K],check_finite=False)
    base=bilinear(B[:K],x0)
   C=Z[:K,K:]
   S=np.asfortranarray(Z[K:,K:]-C.T@lu_solve(L,C,check_finite=False))
   R=B[K:]-C.T@x0
   y=base+bilinear(R,lu_solve(lu_factor(S,overwrite_a=True,check_finite=False),R,check_finite=False))
  acc.append(y.reshape(len(A),len(E),4)[...,[0,3,1]])
  timer.append([k,n,freq,share,ne,K,time.process_time()-tic,time.perf_counter()-w0,resource.getrusage(0).ru_maxrss/1024])
  print(*timer[-1],flush=True)
  del Z,B
 return np.array(acc),timer
if __name__=='__main__':
 n=int(sys.argv[1]);freq=1 if n==1 else 3
 kinds=['four','fore','aft','cup','combined']
 for repeat,mode in enumerate([False,True,True,False] if n==1 else [False,True]):
  a,t=solve_family(kinds,n,freq,mode)
  if repeat==0:baseline=a
  print('complex error m',abs(a-baseline).max(),'dB',abs(level(a)-level(baseline))[...,:2].max())
  np.save(f'family{n}_{repeat}.npy',a)
  with open(f'family{n}.csv','w' if repeat==0 else 'a') as f:
   w=csv.writer(f)
   if not repeat:w.writerow('repeat kind n GHz Schur N K cpu_cumulative wall_cumulative maxRSS_MiB complex_error_m max_abs_copol_dB'.split())
   for j,row in enumerate(t):w.writerow([repeat,*row,abs(a[j]-baseline[j]).max(),abs(level(a[j])-level(baseline[j]))[...,:2].max()])
