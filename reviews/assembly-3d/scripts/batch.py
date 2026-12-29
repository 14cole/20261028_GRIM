from mom import *
from solid import FINS,PORTS,AFT,mesh,check
import itertools,sys,resource,os
out=Path(__file__).resolve().parents[1]/'data'
out.mkdir(exist_ok=True)
az=np.arange(360.);el=np.array([0.,15.,30.])
def path(freq,level,fin,qual=1):return out/f's{int(round(freq*1000))}_m{int(level*2)}_q{qual}_{fin}.npz'
def run(freq,level,fin,qual=1,samples=90):
 dest=path(freq,level,fin,qual)
 if dest.exists():return
 print('starting',dest.name,flush=True)
 t=time.perf_counter()
 pairs=list(itertools.product(PORTS,AFT))
 meshes=[mesh(fin,i,e,level) for i,e in pairs]
 for v,f in meshes:check(v,f)
 k=2*np.pi*freq*1e9/299792458
 a=np.arange(samples)*360/samples
 F=solve(meshes,k,a,el,qual)
 U=resample(F,len(az),axis=1)
 d={i+'_'+e:u for (i,e),u in zip(pairs,U)}
 tail=np.max(abs(np.fft.fft(F,axis=1)[:,samples//2-3:samples//2+4]))/samples
 print(dest.name,'total s',round(time.perf_counter()-t,2),'peak MiB',round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,2),'Fourier tail',tail,flush=True)
 np.savez(dest,**d,az=az,el=el,freq=freq,N=samples,tail=tail)
if __name__=='__main__':
 for level in map(float,sys.argv[2].split(',')):
  for fin in sys.argv[3].split(',') if len(sys.argv)>3 and sys.argv[3]!='all' else FINS:
   run(float(sys.argv[1]),level,fin,int(sys.argv[4]) if len(sys.argv)>4 else 1)
