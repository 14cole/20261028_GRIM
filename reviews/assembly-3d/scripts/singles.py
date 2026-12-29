from batch import *
def singles(freq,level,qual=1):
 dest=path(freq,level,'single',qual)
 if dest.exists():return
 print('starting',dest.name,flush=True)
 t=time.perf_counter()
 M={f'{fin}{j}':mesh(fin,level=level,enabled={(fin,j)}) for fin in FINS[1:] for j in ([0,6] if fin=='wing' else [0,3,6,9])}
 M['wingpair']=mesh('wing',level=level,enabled={('wing',0),('wing',6)})
 M['control']=mesh(level=level)
 for m in M.values():check(*m)
 k=2*np.pi*freq*1e9/299792458
 F=solve(list(M.values()),k,np.arange(0,360,4.),el,qual)
 U=resample(F,len(az),axis=1)
 d=dict(zip(M,U));tail=np.max(abs(np.fft.fft(F,axis=1)[:,42:49]))/90
 print(dest.name,'total s',round(time.perf_counter()-t,2),'peak MiB',round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,2),'Fourier tail',tail,flush=True)
 np.savez(dest,**d,az=az,el=el,freq=freq,N=90,tail=tail)
if __name__=='__main__':
 for f in sys.argv[1].split(','):
  for l in sys.argv[2].split(','):singles(float(f),float(l))
