"""Solve all current grids using the very same stored band and drives."""
import time,resource
from scipy.linalg import lu_factor,lu_solve
from scipy.linalg.lapack import zgecon
from spaces import *

def solve(work,dest,case,grids,correction=None):
    c0,w0=time.process_time(),time.perf_counter()
    z,U=read(work)
    fields={k:z[k] for k in ('root_xyz','sides','points','ratio','audit','body_cond','assembly',
          'projected_error','cpu_s','wall_s','peak_MiB','window_check','ed','mask','N','root')}
    fields.update(what=case,az=np.arange(0,360,5),el=[-60,0,60])
    root=z['root'];D=z['drives'];N=int(z['N'])
    assert D.shape==(4,N//4,108) and len(root)==168
    counts=[];scores=[];ids=[]
    if correction is not None:
        t0,t1=time.process_time(),time.perf_counter()
        terms=correction(z,U)
        fields.update(correction_cost=[time.process_time()-t0,time.perf_counter()-t1])
    # B blocks are Schur complements on the fine band after eliminating
    # the identical GHOST ends. Stream each sector in its own address map.
    for kind in MODES:
        E,maps,checks=basis(z,kind)
        for g in grids:
            label=kind+g
            c,w=time.process_time(),time.perf_counter()
            Q,commute=sectors(U,E,maps[g])
            r=np.zeros((len(root),108),complex)
            a=np.broadcast_to(z['fixed'],(18,3,2)).copy()
            diag=[];off=np.zeros(108);drive=np.zeros(108)
            for j in range(4):
                Z=np.load(work/f'Z{j}.npy',mmap_mode='r' if correction is None else 'c')
                if correction is not None:
                    block=terms[j]
                    Z[block.row,block.col]+=block.data
                q=Q[j];h=q.conj().T
                A=h@(q.T@Z.T).T
                b=h@D[j]
                fac=lu_factor(A,check_finite=False)
                rc,info=zgecon(fac[0],np.linalg.norm(A,1))
                assert info==0 and rc>0
                u=lu_solve(fac,b,check_finite=False)
                local=np.linalg.norm(A@u-b)/np.linalg.norm(b)
                I=q@u;rr=Z@I-D[j]
                check=np.linalg.norm(h@rr)/np.linalg.norm(b)
                assert max(local,check)<1.e-8
                diag.append([1/rc,local,check])
                drive+=np.sum(abs(D[j])**2,axis=0)
                off+=np.sum(abs(rr)**2,axis=0)
                r+=U[j][idx(root)]@I
                a-=np.sum(D[-j]*I,axis=0).reshape(18,3,2)/(4*np.pi)
                del A,Z,fac,u,I,rr
            root_field=np.sign(root[:,None])*r
            fields[label+'_amp']=np.tile(a,(4,1,1))
            fields[label+'_root']=root_field.reshape(168,18,3,2)
            fields[label+'_orthogonal']=np.sqrt(off/drive).reshape(18,3,2)
            ids.append(label)
            scores.append(diag)
            counts.append([4*Q[0].shape[1],commute,*checks[g],time.process_time()-c,
                           time.perf_counter()-w,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])
            print(label,'unknowns',counts[-1][0],'CPU s',round(counts[-1][-3],2),
                  'peak MiB',round(counts[-1][-1]),'residual',np.max(diag,axis=0)[2],flush=True)
    fields.update(labels=ids,stats=counts,diag=scores,
                  projection_cost=[time.process_time()-c0,time.perf_counter()-w0,
                                   resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])
    np.savez_compressed(dest,**fields)
if __name__=='__main__':
    work,dest=map(Path,sys.argv[1:3])
    solve(work,dest,sys.argv[3],list(GRIDS) if len(sys.argv)==4 else sys.argv[4:])
