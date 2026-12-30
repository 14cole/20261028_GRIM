"""Full PEC T-junction solves for short flat-capped variants of the R2 bodies."""
from pathlib import Path
import sys,os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import numpy as np
import time,resource
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R2'))
import fixtures as fx
import direct # reads sys.argv[1] for the pinned external Maxwell library
from direct import fw
from fixtures import R,AZ,EL,CASES,panel

def body(n,length,shift,flip):
    # Keep the exact R2 plate-root profile and radial grid. Shorten both end sections.
    sides=12*n
    half=length/2
    k=max(1,round((half-10)*n/10))
    z=.001*(shift+np.r_[np.linspace(-half,-10,k+1)[:-1],
                          np.linspace(-10,10,2*n+1),
                          np.linspace(10,half,k+1)[1:]])
    if length==50:
        # Move the lower cap back to its true position. Same blank for all three.
        assert shift==-5
        z=np.linspace(-.030,.020,5*n+1)
    radii=np.linspace(0,R,2*n+1)
    tri=[]
    def xyz(a,r,z):
        p=2*np.pi*(a%sides)/sides
        return [r*np.cos(p),r*np.sin(p),z]
    for a in range(sides):
        for u,v in zip(z,z[1:]):
            tri.extend(panel(xyz(a,R,u),xyz(a+1,R,u),xyz(a+1,R,v),xyz(a,R,v),flip))
        for h in [z[0],z[-1]]:
            cap=[[[0,0,h],xyz(a,radii[1],h),xyz(a+1,radii[1],h)]]
            for u,v in zip(radii[1:],radii[2:]):
                cap.extend(panel(xyz(a,u,h),xyz(a,v,h),xyz(a+1,v,h),xyz(a+1,u,h),flip))
            tri.extend(cap if h==z[-1] else [t[::-1] for t in cap])
    t=np.array(tri)
    expected=.5*sides*np.sin(2*np.pi/sides)*R**2*length*.001
    np.testing.assert_allclose(np.linalg.det(t).sum()/6,expected,rtol=1.e-10)
    return t

def generate(key,n,length,f,flip=False):
    bare=key in ('bare','shifted')
    shift=-5 if length==50 else (-10 if key in ('four','shifted') else 0)
    start,wall=time.process_time(),time.perf_counter()
    def local(n,flip=False):
        return body(n,length,shift,flip)
    if bare:
        tri=local(n,flip)
        amp=fw.solve(tri,AZ,EL,f)[...,:2]
        assert np.isfinite(amp).all()
        result=dict(amp=amp,triangles=len(tri),count=len(tri)*3//2,roots=0)
    else:
        previous=fx.body
        fx.body=local
        try:
            result=direct.solve(key,n,f,flip)
        finally:
            fx.body=previous
        result.pop('root')
        result.pop('n_z') # full-body default in direct.solve
    result.update(length_mm=length,center_mm=shift,n=n,n_phi=12*n,
        n_z=5*n if length==50 else 2*n+2*round((length/2-10)*n/10),flip=flip,
        cpu_s=time.process_time()-start,wall_s=time.perf_counter()-wall,
        peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    return result

if __name__=='__main__':
    for job in sys.argv[2:]:
        key,n,length,f,*options=job.split('_')
        result=generate(key,int(n),int(length),int(f),'flip' in options)
        print('saved',job,result['cpu_s'],result['wall_s'],result['peak_MiB'],flush=True)
        np.savez(HERE/(job+'.npz'),**result)
