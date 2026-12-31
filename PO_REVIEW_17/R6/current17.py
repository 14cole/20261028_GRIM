"""Complete projected solutions and a singular-direction diagnostic in sector 0."""
import sys,time,resource
from pathlib import Path
from scipy.linalg import lu_factor,lu_solve,qr,svd
from scipy.linalg.lapack import zgecon
P=Path(__file__).resolve().parent
R16=P.parents[1]/'PO_REVIEW_16'
sys.path.insert(0,str(R16/'R1'))
from spaces import *

TAGS={'low':9.9999,'center':10.,'high':10.0001}
TRIALS={'T':['8','8c','12'],'L':['12'],'G':['12']}

def weakest(A,fac,I,b,u,q,root_map,dr):
    # Apply inverse subspace iteration without forming normal equations.
    # SVD of the inverse restricted to six orthonormal left-hand sides.
    rng=np.random.default_rng(1701)
    n=len(A)
    v=rng.normal(size=(n,6))+1j*rng.normal(size=(n,6))
    def ortho(x):return qr(x,mode='economic',check_finite=False)[0]
    v=ortho(v)
    for step in range(1,25):
        Y=lu_solve(fac,v,check_finite=False)
        R,s,W=svd(Y,full_matrices=False,check_finite=False)
        L=v@W.conj().T
        r=R[:,0];l=L[:,0];sigma=1/s[0]
        # Check both defining equations of the identified triplet.
        pair=np.array([np.linalg.norm(A@r-sigma*l),np.linalg.norm(A.conj().T@l-sigma*r)])/sigma
        if max(pair)<2.e-7:break
        v=ortho(lu_solve(fac,R,trans=2,check_finite=False))
    coeff=r.conj()@u
    target=(l.conj()@b)/sigma
    root=root_map@(q@r)
    amp=-np.sum(dr*(q@r)[:,None],axis=0)*coeff/(4*np.pi)
    assert np.linalg.norm(root)>0.
    return dict(projected=q@r,vector=root,coeff=coeff,field=amp,fit=np.linalg.norm(coeff-target)/np.linalg.norm(coeff),
        singular=sigma,gap=s[0]/s[1],resid=pair,iterations=step,
        root_fraction=np.linalg.norm(root[:,None]*coeff)/np.linalg.norm(root_map@I),
        transpose=np.linalg.norm(A-A.T)/np.linalg.norm(A))

def project(work,tag):
    c0,w0=time.process_time(),time.perf_counter()
    z,U=read(work)
    F={k:z[k] for k in ('root_xyz','sides','points','ratio','audit','body_cond','assembly','raw',
        'projected_error','cpu_s','wall_s','peak_MiB','window_check','ed','mask','N','root','GHz')}
    root=z['root'];D=z['drives'];assert F['GHz']==TAGS[tag]
    assert D.shape==(4,4938,108)
    F.update(az=np.arange(0,360,5),el=[-60,0,60],fixed=z['fixed'])
    counts=[];scores=[];ids=[];currents={};cost=[]
    for kind,grids in TRIALS.items():
        E,maps,checks=basis(z,kind)
        for g in grids:
            k=kind+g
            start,clock=time.process_time(),time.perf_counter()
            Q,commute=sectors(U,E,maps[g])
            roots=[];components=[];diag=[];sums=np.zeros(108);den=np.zeros(108)
            diagtime=[0.,0.]
            for j in range(4):
                Z=np.load(work/f'Z{j}.npy',mmap_mode='r')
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
                den+=np.sum(abs(D[j])**2,axis=0)
                sums+=np.sum(abs(rr)**2,axis=0)
                M=U[j][idx(root)].multiply(np.sign(root)[:,None]).tocsr()
                roots.append(M@I)
                components.append(-np.sum(D[-j]*I,axis=0)/(4*np.pi))
                if j==0:
                    currents[k]=I.copy()
                    if k in ('T8','T8c','T12'):
                        c,w=time.process_time(),time.perf_counter()
                        data=weakest(A,fac,I,b,u,q,M,D[0])
                        currents[k+"_sv"]=data.pop("projected")
                        diagtime=[time.process_time()-c,time.perf_counter()-w]
                        F.update({k+'_sv_'+key:v for key,v in data.items()})
                        print(k,'sigma',data['singular'],'gap',data['gap'],'residual',data['resid'],flush=True)
                del A,Z,fac,u,I,rr
            F[k+'_component']=np.array(components)
            F[k+'_root0']=roots[0]
            F[k+'_root']=np.sum(roots,axis=0).reshape(168,18,3,2)
            a=z['fixed']+np.sum(components,axis=0).reshape(18,3,2)
            F[k+'_amp']=np.tile(a,(4,1,1))
            F[k+'_orthogonal']=np.sqrt(sums/den).reshape(18,3,2)
            ids.append(k);scores.append(diag);cost.append(diagtime)
            counts.append([4*Q[0].shape[1],commute,*checks[g],time.process_time()-start,
                           time.perf_counter()-clock,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])
            print(tag,k,'unknowns',counts[-1][0],'CPU s',round(counts[-1][-3],2),'peak MiB',round(counts[-1][-1]),flush=True)
    F.update(labels=ids,stats=counts,diag=scores,diagnostic_cost=cost,what=tag,
             projection_cost=[time.process_time()-c0,time.perf_counter()-w0,
                              resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024])
    np.savez_compressed(work/'current0.npz',**currents)
    np.savez_compressed(P/(tag+'.npz'),**F)
if __name__=='__main__':project(Path(sys.argv[1]),sys.argv[2])
