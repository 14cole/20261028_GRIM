"""Higher-frequency limited study and thinner-panel study."""
from study import *
from mom import solve,resample
import time,resource
def thin_solve(f,l):
 from thin import mesh
 d=out/f'thin_{round(f*1000)}_{int(2*l)}.npz'
 if d.exists():return
 t=time.perf_counter()
 # Group the shared fuselage, one fin and the corresponding full set so
 # the unused part of the global union remains small.
 M={B:mesh(level=l)}
 M.update({key(g):mesh(g,level=l) for g in FINS[1:]})
 for g in FINS[1:]:
  for n in ([0,6] if g=='wing' else [0,3,6,9]):
   M[g+str(n)]=mesh(g,level=l,enabled={(g,n)})
 M['wingpair']=mesh('wing',level=l,enabled={('wing',0),('wing',6)})
 s=solve(list(M.values()),2*np.pi*f*1e9/299792458,np.arange(0.,360.,4.),el,1)
 tail=abs(np.fft.fft(s,axis=1)[:,42:49]).max()/90
 T=dict(zip(M,resample(s,len(az),axis=1)))
 np.savez(d,**T)
 print('thin',d.name,'seconds',time.perf_counter()-t,'RSS MiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,'Fourier tail',tail,flush=True)
def extra(kind,j):
 if kind in ['upper','high']:
  levels=(.5,1,1.5);fr=[.75 if kind=='upper' else 1.5];W=read(levels[j],fr,kinds=['none','wing'])
 elif kind=='thin':
  levels=(0,.5,1);fr=[.15,.3,.45]
  L=[]
  for f in fr:
   with np.load(out/f'thin_{round(f*1000)}_{j}.npz') as z:L.append(dict(z))
  W={k:np.stack([x[k] for x in L],axis=2) for k in L[0]}
 else:raise ValueError(kind)
 M={k:v for k,v in plans().items() if k.split('_',1)[1] in W and all(u in W for u in v)}
 return W,M,fr
def secondary_bridge(kind,j):
 from bridge import run
 W,M,fr=extra(kind,j)
 with tempfile.TemporaryDirectory() as folder:result=run(Path(folder),dict(az=az,el=el,freq=np.array(fr),models=np.array(json.dumps(M)),**W))
 for k,v in M.items():assert abs(result[k]-predict(W,v)).max()<1e-12
 np.savez(out/f'assembly_{j}_{kind}.npz',**result)
if __name__=='__main__':
 if sys.argv[1]=='runthin':
  for freqvalue in sys.argv[2:]:
   for lev in (0,.5,1):thin_solve(float(freqvalue),lev)
 else:secondary_bridge(sys.argv[1],int(sys.argv[2]))
