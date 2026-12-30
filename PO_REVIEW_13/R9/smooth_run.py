"""GHOST's electric and combined operators in one explicitly streamed fixed-node sweep."""
from pathlib import Path
import sys,time,resource,tempfile
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R2'))
from ghost import bor,mf,PREV,EL

def run():
    t,w=time.process_time(),time.perf_counter()
    MHz=10000.028
    f=MHz/1000.
    with np.load(PREV/'R2/cfie_10_12.npz') as z:
        nodes=z['points']
    cap=34
    s=bor._prepared_surface(nodes,f*1.e9,gauss_order=bor.FAR_GAUSS_ORDER)
    theta=90-EL[::-1]
    phase=np.exp(4j*np.pi*f/mf.C0*1.2192*np.sin(np.radians(EL)))[:,None]
    fields=np.empty((2,cap+1,3,2),complex)
    diag=np.empty((2,cap+1,2))
    try:
        s.enable_streaming(cap,efie=True,mfie=True,workers=1,mode_block=1,tile_budget_gb=.12,spill=tempfile.gettempdir())
        spill_gb=s._stream.spilled_gb()
        s.prepare_operators(cap,efie=True,mfie=True,ibc=False,workers=1)
        for m in range(cap+1):
            mask=s.basis_mask(m)
            E=s.assemble_mode(m,cap)
            H=s.assemble_mfie_mode(m,cap,scale=bor.ETA0)
            for j,alpha in enumerate((.5,1.)):
                a=(alpha*E+(1-alpha)*H)[np.ix_(mask,mask)]
                b=s.rhs_vv_hh_batch(m,theta,efie_scale=alpha,mfie_scale=(1-alpha)*bor.ETA0)
                lu,piv,info=mf.zgetrf(a)
                assert info==0
                X,info=mf.zgetrs(lu,piv,b[mask])
                assert info==0
                rc,info=mf.zgecon(lu,np.linalg.norm(a,1))
                assert info==0 and rc>0
                residual=np.linalg.norm(a@X-b[mask])/np.linalg.norm(b[mask])
                diag[j,m]=[1/rc,residual]
                full=np.zeros_like(b)
                full[mask]=X
                fields[j,m]=(2 if m else 1)*s.farfield_vv_hh_batch(m,full,theta).T[::-1]*phase
                del a,lu
            del E,H
            if m%3==0:
                print(m,time.process_time()-t,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
                      np.max(abs(fields[:,m])),np.max(diag[:,m,1]),flush=True)
    finally:s.close_streaming()
    times=dict(cpu_s=time.process_time()-t,wall_s=time.perf_counter()-w,
               peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    print(times,flush=True)
    np.savez_compressed(HERE/'smooth.npz',MHz=MHz,nodes=nodes,orders=fields,amp=fields.sum(1),
        diag=diag,el=EL,spill_gb=spill_gb,methods=['C12','E12'],**times)

if __name__=='__main__':run()
