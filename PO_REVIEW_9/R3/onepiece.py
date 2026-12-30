"""Retain the coupled shell meridians but replace the strip by the exact conical ring."""
from smooth import *
from ghost_backend.bor.solver import solve_bor
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_6/R7'))
import long

def meridian(n,p):
    # Both seams lie at existing stations of the two selected end meshes.
    lo,hi=.0381,.2159
    strip=long.profile(n)
    ring=strip[(strip[:,1]>.0508-1e-10)&(strip[:,1]<.2032+1e-10)]
    assert len(ring)==3*n+1
    end=long.profile(p)
    m=np.concatenate([end[end[:,1]<lo+1e-10],ring,end[end[:,1]>hi-1e-10]])
    np.testing.assert_allclose(m[(m[:,1]>lo-1e-10)&(m[:,1]<hi+1e-10),1][[0,-1]],[lo,hi])
    return m[::-1]
def run(f,n,p,M,form):
    t,w=time.process_time(),time.perf_counter()
    line=meridian(n,p)
    out=solve_bor(line,f*1.e9,90-EL,formulation=form,n_modes=M,workers=1,stream_budget_gb=.15)
    amp=np.stack([out['amp_vv'],out['amp_hh']],axis=-1)
    record=dict(unknowns=out['n_unknowns'],intervals=len(line)-1,modes=out['modes_used'],
        residual=out['linear_residual'],cond=out['max_cond'],warning=str(out.get('warnings',[])),
        cpu_s=time.process_time()-t,wall_s=time.perf_counter()-w,
        peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    print(f,n,form,record,flush=True)
    np.savez_compressed(HERE/f'ring_{n}_{f}_{form}.npz',GHz=f,line=line,cap=M,
        amp=np.tile(amp[None,:,:],(len(AZ),1,1)),**record)

if __name__=='__main__':
    f,n=map(int,sys.argv[1:3])
    p,M={4:(8,16 if f==3 else 24),5:(12,24)}[n]
    run(f,n,p,M,sys.argv[3])
