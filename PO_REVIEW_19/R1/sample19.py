"""Recover selected full-size cross columns through the wall and re-integrate."""
from project19 import *
def selected():
    v=draw('C')
    p,i,a,j,t,meta=v
    ids=np.unique(abs(j[meta['fin_panels_per_arm']:]))[1:]
    choose=ids[[0,19,39,40,59,79,80,83]]
    # Also test interior broad-face, edge and tip supports.
    other=np.setdiff1d(np.arange(1,abs(j).max()+1),ids)
    return v,np.r_[choose,other[[230,1640,2570,2770]]]
def run(out):
    whole.library(out/'enhanced')
    start=time.process_time(),time.perf_counter()
    (p,i,a,j,t,meta),chosen=selected()
    jj=np.zeros_like(j)
    for r,k in enumerate(chosen):
        hit=abs(j)==k
        assert hit.sum()==2 and j[hit].sum()==0
        jj[hit]=np.sign(j[hit])*(r+1)
    use=np.any(jj!=0,axis=1)
    h=2*len(i[0])-1
    K=int(abs(j).max())
    direct=whole.matrix(a[use],jj[use],p,i,K0,RULE).reshape(len(chosen),M,h)
    active=108+3*85
    r=RANK+len(np.unique(t%h))
    modes=[0,1,-1,17,-17,52,-52,95,-95,96]
    stats=[]
    for m in modes:
        # Construct the signed harmonic by explicit summation.
        coef=np.exp(-2j*np.pi*m*np.arange(M)/M)
        measured=np.einsum('imh,m->hi',direct,coef)
        with path(out,m).open('rb') as f:
            f.seek(active*h*16)
            y=np.fromfile(f,dtype=complex,count=h*r).reshape(h,r)
            B=np.fromfile(f,dtype=complex).reshape(RANK,K)
        wall=np.memmap(out/'wall',dtype=complex,mode='r',offset=abs(m)*h*h*16,shape=(h,h))
        recovered=(wall.T if m<0 else wall)@(y[:,:RANK]@B[:,chosen-1])
        err=np.linalg.norm(recovered-measured,axis=0)
        size=np.linalg.norm(measured,axis=0)
        stats.append(np.stack([err,size]))
        del wall
    data=np.stack(stats)
    ratio=np.linalg.norm(data[:,0])/np.linalg.norm(data[:,1])
    assert ratio<1.e-8,ratio
    print('C support audit',ratio,elapsed(*start),flush=True)
    np.savez_compressed(HERE/'sample.npz',modes=modes,selected=chosen,error=data[:,0],size=data[:,1],
                        ratio=ratio,cost=elapsed(*start))
if __name__=='__main__':run(Path(sys.argv[1]))
