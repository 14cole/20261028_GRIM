"""Keep the original full-band highest frequency when streaming coating tables."""
from reuse import *
class Band(np.ndarray):
 def max(self):
  # Only used for geometric subdivision in _Bounces._follow.
  return self.high

def tiled(u,e,L,f,z,width,retain):
 k=2*np.pi*f*1e9/m.C0
 v,h=m._pol_unit_vectors(L)
 vals=np.empty((len(L),len(k),3),complex)
 most=np.zeros(len(L),int)
 left=np.zeros(len(L))
 table_bytes=0
 for i in range(0,len(k),width):
  cols=slice(i,i+width)
  sub=e._replace(rungs=e.rungs[:,cols])
  q=k[cols].view(Band)
  q.high=k.max() if retain else np.asarray(q).max()
  if u._bounces is not None and retain:
   # Preserve the original total frequency count in the tube group size as
   # well. This fixes reduction order even when the band is processed in tiles.
   u._bounces.field=MethodType(change_globals(m._Bounces.field,
     _MAX_CARRIED=(m._MAX_CARRIED//len(k))*len(q)),u._bounces)
  store={}
  c=tables(sub,z[:,cols],store)
  table_bytes=max(table_bytes,sum(t.table.nbytes for t in store.values()))
  for j in range(0,len(L),4):
   sl=slice(j,j+4)
   vals[sl,cols],mx,lf=u._some(L[sl],q,v[sl],h[sl],c,sub,None)
   most[sl]=np.maximum(most[sl],mx)
   left[sl]=np.maximum(left[sl],lf)
  del c,store
 return vals,most,left,table_bytes

def trial(case,mode):
 if case=='hull':
  from scipy.spatial import ConvexHull
  r=np.random.default_rng(1).normal(size=(28,3))
  p=.15*r/np.linalg.norm(r,axis=1)[:,None]
  t=p[ConvexHull(p).simplices]
  for i,tri in enumerate(t):
   if np.cross(tri[1]-tri[0],tri[2]-tri[0])@tri[0]<0:t[i]=tri[::-1]
  s=m.MeshShape(t)
  u=m.MeshBody(s)
  az=[0,60];el=[0]
  f=np.linspace(1,10,128)
  z=np.array([.4+.015j*f])
  e=u.edges_at(f)
  width=32
 elif case=='rocket':
  az=[60,222]
  el=[0]
  f=np.array([1.,3.,5.,10.])
  t,b,n,z=read_input(f)
  u,e=prep(t,b,n,f,None)
  width=1
 elif case=='band':
  az=[60];el=[0]
  f=np.linspace(1,10,16)
  t,b,n,z=read_input(f)
  u,e=prep(t,b,n,f,None)
  width=8
 elif case=='pec':
  # Keep all paths effectively bare with the coating topology on nose/fins
  # for a probe. The real bare result is in the prior review P4.
  az=[60];el=[0]
  f=np.array([1.,5.,10.])
  t,b,n,z=read_input(f)
  u,e=prep(t,b,n,f,None)
  z=np.full_like(z,1e-4)
  width=1
 L,B=radar_frame_basis(az,el,90)
 cpu=time.process_time();wall=time.perf_counter()
 if mode=='base':
  # Track table footprint directly, using a local copy of the method namespace.
  total=[0]
  class Track(cs.CoatedEdges):
   def __init__(self,*args,**kw):
    super().__init__(*args,**kw)
    total[0]+=self.table.nbytes
  replacement=SimpleNamespace(bounded=cs.bounded,CoatedEdges=Track)
  vals=change_globals(m.MeshBody.fields,coated_skin=replacement)(
       u,L,f,impedance=cs.bounded(z),edges=e,workers=1)
  most,left,bs=u.most_bounces,u.left_over,total[0]
 else:
  vals,most,left,bs=tiled(u,e,L,f,z,width,mode=='tile')
 y=to_radar(vals[None],B)[0]
 times=time.process_time()-cpu,time.perf_counter()-wall,resource.getrusage(0).ru_maxrss/1024
 key='tile_'+case
 if mode=='base':np.savez(key+'.npz',rad=y,most=most,left=left)
 ref=np.load(key+'.npz')
 x=ref['rad']
 db=lambda x:10*np.log10(4*np.pi*abs(x)**2+1e-100)
 diff=db(y)-db(x)
 err=abs(y-x)
 row=[case,mode,len(L),len(f),width if mode!='base' else len(f),*times,bs/2**20,err.max(),abs(diff).max(),np.count_nonzero(err),np.sum(abs(diff)>3),abs(most-ref['most']).max(),abs(left-ref['left']).max()]
 print(row,flush=True)
 with open('tiles.csv','a') as out:csv.writer(out).writerow(row)
 if mode!='base':
  with open(key+'_'+mode+'.csv','w') as out:
   w=csv.writer(out)
   w.writerow('az el GHz pol baseline_dBsm tiled_dBsm delta_dB baseline_depth_dB tiled_depth_dB abs_error_m'.split())
   peak=db(x).max()
   for i,h,p in np.ndindex(y.shape):
    a,b=divmod(i,len(el))
    w.writerow([az[a],el[b],f[h],['VV','HH','VH'][p],db(x[i,h,p]),db(y[i,h,p]),diff[i,h,p],peak-db(x[i,h,p]),peak-db(y[i,h,p]),err[i,h,p]])
if __name__=='__main__':
 if len(sys.argv)==1:
  with open('tiles.csv','w') as out:
   csv.writer(out).writerow('case mode looks frequencies tile_size cpu_s wall_s peak_process_MiB max_table_MiB max_abs_error_m max_abs_delta_dB nonidentical count_above_3dB most_change left_change'.split())
 else:trial(*sys.argv[1:])
