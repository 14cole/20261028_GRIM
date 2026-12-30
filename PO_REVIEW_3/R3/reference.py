"""Solve the whole closed surface directly, without cyclic or block reduction."""
from controls import (BASE,AZ,EL,POLS,Path,np,cases,load,make,put,tempfile)
import resource
import time


def run():
    stats=[]
    samples=[]
    with tempfile.TemporaryDirectory() as folder:
        _,fw=load(Path(folder))
        for name,n,f in cases():
            t=make(name,n)
            start=time.perf_counter()
            amp,diag=fw.system(t,f,az=AZ,el=EL,weights=(1.,.5),cond=True)
            elapsed=time.perf_counter()-start
            assert np.isfinite(amp).all()
            print(name,n,f,round(elapsed,2),flush=True)
            for method,field,d in zip(("EFIE","CFIE"),amp,diag):
                stats.append(dict(shape=name,n=n,GHz=f,form=method,triangles=len(t),edges=int(d[1]),
                                  condition=1/d[4],max_cross_defect_m=d[6],wall_both_s=elapsed,
                                  peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
                for i,j,p in np.ndindex(len(AZ),len(EL),2):
                    v=field[i,j,p]
                    samples.append(dict(shape=name,n=n,GHz=f,form=method,az_deg=AZ[i],el_deg=EL[j],
                                        pol=POLS[p],re_m=v.real,im_m=v.imag))
            put("direct.csv",stats)
            put("fields.csv",samples)


if __name__=="__main__":
    run()
