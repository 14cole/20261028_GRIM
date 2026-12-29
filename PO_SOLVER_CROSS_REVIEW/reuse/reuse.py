"""Off-tree numerical prototype for commit 91c53fe8c1774ec8b623cfed70f16566618f332d.
Only run with pinned sources, one worker and unchanged geometry, coated block map,
frequency vector, directions and bounce limit. See README.md.
"""
from pathlib import Path
from types import FunctionType, MethodType, SimpleNamespace
import csv, time, resource, sys, hashlib
import numpy as np
from GRIM_Backend.po.calculation import mesh_estimate as m, coated_skin as cs
from GRIM_Backend.geometry.surface import read_surface_blocks
from ghost_backend.assembly.fields import radar_frame_basis

EX=Path(m.__file__).parents[1]/'example'
AZ=[0,3,12,30,45,60,81,89,90,144,222,265,270,310]
EL=[0,20,60]
F=np.array([1.,3,5,10])
MULT=np.array([[1.,1.],[1.,.8],[1.2,1.],[1.2,.8]])
def read_input(f):
 t,b,n=read_surface_blocks(str(EX/'rocket.exo'))
 assert n==('nose','body','fins')
 z=np.array([cs.skin_impedance(str(EX/file),f)
             for file in ('magnetic_100mil.csv','dielectric_100mil.csv')])
 return m.to_axis_frame(t)*.0254,b,n,cs.bounded(z)
def prep(t,b,n,f,bounces):
 s=m.MeshShape(t,skin=np.array([1,0,2])[b],blocks=(b,n))
 u=m.MeshBody(s,bounces=bounces)
 return u,u.edges_at(f)
def tables(e,z,store):
 # Same construction as MeshBody.fields. Slices from different spectrum chunks
 # must be kept separate. Duplicate material-pair tables are deduplicated.
 imp=np.vstack([np.zeros((1,z.shape[1]),complex),cs.bounded(cs.bounded(z))])
 out={}
 for a,b in np.unique(e.skins,axis=0).tolist():
  if a==0: continue
  data=imp[[a,b]]
  key=(a,b,data.tobytes())
  if key not in store:
   angles=e.angle[np.all(e.skins==(a,b),axis=1)]
   store[key]=cs.CoatedEdges(angles,data)
  out[a,b]=store[key]
 return imp,out

def change_globals(fn,**kw):
 result=FunctionType(fn.__code__,dict(fn.__globals__,**kw),fn.__name__,fn.__defaults__,fn.__closure__)
 result.__kwdefaults__=fn.__kwdefaults__
 return result

def digest(items):
 b=hashlib.sha256()
 for item in items:
  if item is None: continue
  a=np.ascontiguousarray(item)
  b.update(str((a.dtype,a.shape)).encode());b.update(a)
 return b.digest()

class Replay:
 """A tape scoped to one group of up to four looks. The guard checks every
 call's geometry before serving a hit in validation mode. Never share the
 tape across schedules, topologies, block partitions, meshes or bands.
 """
 def __init__(self,u,verify):
  self.verify=verify
  self.peak=self.hits=0
  # Record free-space integral calls for both surface and bounce radiation.
  phase=self.cached('phase',m._phase_integral)
  u._some=MethodType(change_globals(m.MeshBody._some,_phase_integral=phase),u)
  o=u._occluder
  o._rays_clear=self.cached('clear',o._rays_clear,copy=True)
  if u._bounces is None:return
  r=u._bounces
  r._radiate=MethodType(change_globals(m._Bounces._radiate,_phase_integral=phase),r)
  # Capture normals used in the material-specific reflection operation.
  def capture(E,q,N,z):
   self.normals=N
   return cs.reflect(E,q,N,z)
  nxt=change_globals(m._Bounces._next,coated_skin=SimpleNamespace(reflect=capture))
  def geometric(tubes,look,cancel):
   # The argument order and the illumination/visibility/termination rules do
   # not depend on carried fields. Keep the actual geometry, not those fields.
   on,landed,size,bend,fan=nxt(r,tubes,look,self.z,cancel)
   self.carried=landed.carried
   return on,landed._replace(carried=None),size,bend,fan,self.normals
  def fingerprint(tubes,look,cancel):
   return (*tubes._replace(carried=None),look)
  geom=self.cached('hit',geometric,key=fingerprint)
  def trace(tubes,look,impedance,cancel):
   self.z=impedance
   self.carried=None
   on,landed,size,bend,fan,N=geom(tubes,look,cancel)
   if self.carried is None:
    self.carried=cs.reflect(tubes.carried[on],tubes.ray[on],N,impedance[r._skin_of[tubes.face[on]]])
   return on,landed._replace(carried=self.carried),size,bend,fan
  r._next=trace
 def cached(self,label,fn,copy=False,key=lambda *args:args):
  def call(*args):
   def payload(v):
    if isinstance(v,tuple):return sum(map(payload,v))
    return v.nbytes if isinstance(v,np.ndarray) else 0
   signature=digest(key(*args)) if self.verify else None
   if self.record:
    x=fn(*args)
    size=payload(x)
    if self.used+size > self.budget:
     self.tape.append((label,signature,None))
     return x
    self.used+=size
    self.peak=max(self.peak,self.used)
    self.tape.append((label,signature,x.copy() if copy else x))
    return x
   l,s,x=self.tape[self.index];self.index+=1
   assert l==label and s==signature
   if x is None:return fn(*args)
   self.hits+=1
   return x.copy() if copy else x
  return call
 def begin(self,budget):
  self.tape=[];self.used=0;self.record=True;self.budget=budget
 def rewind(self):
  self.record=False;self.index=0
 def end(self):
  assert self.record or len(self.tape)==self.index

def cached_solve(u,e,L,f,Z,verify=False,use_tape=True,budget=32<<20):
 k=2*np.pi*f*1e9/m.C0
 v,h=m._pol_unit_vectors(L)
 store={}
 coated=[tables(e,z,store) for z in Z]
 res=np.empty((len(Z),len(L),len(f),3),complex)
 most=np.empty((len(Z),len(L)),int)
 left=np.empty_like(most,float)
 replay=Replay(u,verify) if use_tape else None
 for i in range(0,len(L),4):
  sl=slice(i,i+4)
  if replay:replay.begin(budget)
  for j,c in enumerate(coated):
   if j and replay:replay.rewind()
   res[j,sl],most[j,sl],left[j,sl]=u._some(L[sl],k,v[sl],h[sl],c,e,None)
   if replay:replay.end()
 return res,most,left, sum(t.table.nbytes for t in store.values()), replay.peak if replay else 0,replay.hits if replay else 0

def to_radar(data,B):
 J=data[...,[0,2,2,1]].reshape(*data.shape[:-1],2,2)
 return np.einsum("nai,snfab,nbj->snfij",B,J,B).reshape(*data.shape[:-1],4)[...,[0,3,1]]

def full(mode,az=AZ,el=EL,f=F,bounces=None):
 t,b,n,z=read_input(f)
 L,B=radar_frame_basis(az,el,90.)
 Z=MULT[:,:,None]*z
 cpu=time.process_time();wall=time.perf_counter()
 body_time=0.
 table_bytes=tape_bytes=hits=0
 if mode in ('base','setup'):
  vals=[];ms=[];ls=[]
  for j,imp in enumerate(Z):
   if j==0 or mode=='base':
    start=time.process_time()
    u,e=prep(t,b,n,f,bounces)
    body_time+=time.process_time()-start
   vals.append(u.fields(L,f,impedance=cs.bounded(imp),edges=e,workers=1))
   ms.append(u.most_bounces.copy());ls.append(u.left_over.copy())
  data,most,left=map(np.array,(vals,ms,ls))
 else:
  start=time.process_time()
  u,e=prep(t,b,n,f,bounces)
  body_time=time.process_time()-start
  data,most,left,table_bytes,tape_bytes,hits=cached_solve(u,e,L,f,Z,mode=='guard',mode!='tables')
 radar=to_radar(data,B)
 stats=[mode,len(az)*len(el),len(f),len(Z),body_time,time.process_time()-cpu,time.perf_counter()-wall,resource.getrusage(0).ru_maxrss/1024,table_bytes/2**20,tape_bytes/2**20,hits]
 return radar,most,left,stats

def compare(mode,group):
 cfg={'all':{},'one':dict(bounces=1),'wide':dict(az=[0,45,60,267],el=[0,30],f=np.linspace(1,10,20))}[group]
 freq=cfg.get('f',F)
 rad,most,left,row=full(mode,**cfg)
 if mode=='base':np.savez(group+'.npz',rad=rad,most=most,left=left)
 ref=np.load(group+'.npz')
 err=np.abs(rad-ref['rad'])
 db=lambda x:10*np.log10(4*np.pi*abs(x)**2+1e-100)
 diff=db(rad)-db(ref['rad'])
 row+= [np.max(err),np.max(abs(diff)),np.count_nonzero(err),np.sum(abs(diff)>3),np.max(abs(most-ref['most'])),np.max(abs(left-ref['left']))]
 print(group,row,flush=True)
 with open('timings.csv','a') as out:csv.writer(out).writerow([group]+row)
 if mode=='guard':
  az=cfg.get('az',AZ);el=cfg.get('el',EL)
  peak=db(ref['rad']).max(axis=(1,2,3))
  with open(group+'_looks.csv','w') as out:
   w=csv.writer(out)
   w.writerow('magnetic_scale dielectric_scale az el GHz pol base_dBsm guarded_dBsm delta_dB base_depth_dB peak_complex_error_m'.split())
   for j,i,h,p in np.ndindex(rad.shape):
    a,b=divmod(i,len(el))
    x=ref['rad'][j,i,h,p]
    w.writerow([*MULT[j],az[a],el[b],freq[h],['VV','HH','VH'][p],db(x),db(rad[j,i,h,p]),diff[j,i,h,p],peak[j]-db(x),err[j,i,h,p]])
if __name__=='__main__':
 if len(sys.argv)==1:
  with open('timings.csv','w') as out:
   csv.writer(out).writerow('group mode looks frequencies variants setup_cpu_s total_cpu_s wall_s peak_process_MiB tables_MiB max_tape_payload_MiB replay_hits max_complex_error_m max_dB_delta nonidentical count_above_3dB most_change left_change'.split())
 else:compare(*sys.argv[1:])
