"""Use the unmodified GHOST bare inverse to eliminate every retained modal support."""
from common import *
import sys,resource,time
from scipy.linalg import lu_factor,lu_solve
from scipy.linalg.lapack import zgecon
sys.path.insert(0,str(ROOT/'tools/GHOST'))
from ghost_backend.bor.solver import BorPecSolver,ETA0
M=16
TH=90.-EL

def solver(case,f,attached):
    points=mesh(path(case,attached),.299792458/(14*f),4)
    s=BorPecSolver(points,f*1.e9)
    s.enable_streaming(M,efie=True,mfie=True,workers=1,tile_budget_gb=.05)
    s.prepare_operators(M,efie=True,mfie=True,workers=1)
    return s

def matrix(s,m):
    Z=s.assemble_mode(m,M,scale=.5)
    s.assemble_mfie_mode(m,M,out=Z,scale=.5*ETA0,accumulate=True)
    q=s.basis_transform(m)
    return q.conj().T@Z@q

def basis(s,m,support):
    """Treat both components at a corner as changed if either neighbor has changed."""
    node=[tuple(x) for x in np.round(s.gen.nodes,12)]
    out={}
    for j,i in enumerate(np.flatnonzero(s.basis_mask(m))):
        k=i%s.Nn
        patch=tuple(node[max(k-1,0):k+2]) if support else ()
        out[(i//s.Nn,node[k],patch)]=j
    assert len(out)==s.basis_transform(m).shape[1]
    return out

def mapping(b,t,m,support):
    old,new=basis(b,m,support),basis(t,m,support)
    kept=[k for k in old if k in new]
    u=np.array([old[k] for k in kept])
    r=np.array([new[k] for k in kept])
    l=np.array([old[k] for k in old if k not in new])
    p=np.array([new[k] for k in new if k not in old])
    assert len(l)>0 and len(p)>0
    return u,r,l,p

def factor(z):
    lu=lu_factor(z)
    reciprocal,info=zgecon(lu[0],np.linalg.norm(z,1))
    assert info==0 and reciprocal>0
    return lu,1/reciprocal

def apply(H,old,Z,B,idx,correct):
    u,r,l,p=idx
    C=Z[np.ix_(r,p)]
    R=Z[np.ix_(p,r)]
    D=Z[np.ix_(p,p)]
    n=B.shape[1]
    work=np.zeros((len(old),n+len(p)+(len(l) if correct else 0)),complex)
    work[u,:n]=B[r]
    work[u,n:n+len(p)]=C
    if correct:work[l,np.arange(len(l))+n+len(p)]=1
    val=lu_solve(H,work)
    x=val[u,:n+len(p)]
    cond=0.
    if correct:
        # Solve on the retained supports by forcing the deleted currents to zero.
        inverse_restriction=val[l,n+len(p):]
        lhs,cond=factor(inverse_restriction)
        x-=val[u,n+len(p):]@lu_solve(lhs,val[l,:n+len(p)])
    T,Y=x[:,n:],x[:,:n]
    S,condition=factor(D-R@T)
    J=np.empty_like(B)
    J[p]=lu_solve(S,B[p]-R@Y)
    J[r]=Y-T@J[p]
    return J,cond,condition

def run(case,f):
    start,wall=time.process_time(),time.perf_counter()
    bare=solver(case,f,False)
    split=time.process_time()
    attached=solver(case,f,True)
    prepared=time.process_time()
    timings=[]
    labels=['whole','coupled','unconstrained','node_only']
    sums={k:np.zeros((len(EL),2),complex) for k in labels}
    records=[]
    for m in range(M+1):
        tick=time.process_time()
        old=matrix(bare,m)
        lu,bc=factor(old)
        old_time=time.process_time()-tick
        tick=time.process_time()
        Z=matrix(attached,m)
        Q=attached.basis_transform(m)
        B=Q.conj().T@attached.rhs_vv_hh_batch(m,TH,efie_scale=.5,mfie_scale=.5*ETA0)
        form_s=time.process_time()-tick
        idx=mapping(bare,attached,m,True)
        wrong=mapping(bare,attached,m,False)
        u,r,l,p=idx
        assert len(wrong[0])==len(u)+4
        changes=[]
        for a,b,*_ in (idx,wrong):
            A=Z[np.ix_(b,b)]
            changes.append(np.linalg.norm(old[np.ix_(a,a)]-A)/np.linalg.norm(A))
        for label in labels:
            tick=time.process_time()
            if label=='whole':
                exact,sc=factor(Z)
                J=lu_solve(exact,B)
                lc=0.
                J0=J
            else:
                J,lc,sc=apply(lu,old,Z,B,wrong if label=='node_only' else idx,label!='unconstrained')
            solve_s=time.process_time()-tick
            residual=np.linalg.norm(Z@J-B)/np.linalg.norm(B)
            current_delta=np.linalg.norm(J-J0)/np.linalg.norm(J0)
            tick=time.process_time()
            a=(1 if m==0 else 2)*attached.farfield_vv_hh_batch(m,Q@J,TH).T
            receive_s=time.process_time()-tick
            sums[label]+=a
            keep,_,delete,local=wrong if label=="node_only" else idx
            records.append(dict(case=case,GHz=f,m=m,method=label,
                bare=len(old),attached=len(Z),retained=len(keep),removed=len(delete),local=len(local),
                retained_change=changes[0],node_only_change=changes[1],bare_cond=bc,
                restriction_cond=lc,local_or_full_cond=sc,residual=residual,relative_current_change=current_delta,
                largest_modal_m=np.max(abs(a)),cpu_bare_assembly_lu_s=old_time,cpu_attached_assembly_load_s=form_s,
                cpu_solve_s=solve_s,cpu_receive_s=receive_s))
        timings.append(np.stack([a.copy() for a in sums.values()]))
    bare.close_streaming()
    attached.close_streaming()
    info=dict(case=case,GHz=f,meridian=attached.Nn-1,bare_meridian=bare.Nn-1,
              cpu_bare_preparation_s=split-start,cpu_attached_preparation_s=prepared-split,
              cpu_s=time.process_time()-start,wall_s=time.perf_counter()-wall,
              peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    print(info,flush=True)
    ref=np.load(HERE/f'bor_{case}_{f}.npz')['c_56_60_1']
    for label in labels:
        y=sums[label][IDX]
        print(label,'max field',abs(y-ref).max(),'max dB',abs(db(y)-db(ref)).max(),flush=True)
    print('A change worst',max(r['retained_change'] for r in records),flush=True)
    np.savez(HERE/f'seam_{case}_{f}.npz',labels=labels,elevation=EL,partial_sums=np.array(timings))
    return info,records

if __name__=='__main__':
    costs,rows=[],[]
    for case in CASES:
        for f in FREQ:
            s,r=run(case,f)
            costs.append(s)
            rows.extend(r)
            write('seam_cost.csv',costs)
            write('systems.csv',rows)
