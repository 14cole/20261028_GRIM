"""Single pass over all fin-wall interactions. Independent algebraic holdout."""
from design19 import *
from scipy.sparse import csr_matrix
from scipy.linalg import qr,solve_triangular
RANK=272
TESTS=10
WIDTH=416
def sketch(n,width,rng):
    assert width%4==0
    w=width//4
    # Four independent signed bucketings. Equalize occupancy within a row.
    a=np.concatenate([rng.permutation(n)%w+j*w for j in range(4)])
    b=np.tile(np.arange(n),4)
    return csr_matrix((rng.choice([-1.,1.],4*n),(a,b)),shape=(width,n))

def randoms(h,K):
    rng=np.random.default_rng(14019)
    P=sketch(h,WIDTH,rng)
    O=sketch(K,RANK,rng)
    hold=rng.standard_normal((TESTS,K))
    return P,O,hold
def path(out,m):return out/f'm{int(m)%M:03d}'
def assemble(out,case):
    whole.library(out/'enhanced')
    start=time.process_time(),time.perf_counter()
    p,i,a,j,t,meta=draw(case)
    h=2*len(i[0])-1
    K=int(abs(j).max())
    print('cross',case,K,meta,flush=True)
    P,O,hold=randoms(h,K)
    y=np.zeros((RANK+TESTS,M,h),complex)
    for m in range(M):
        with path(out,m).open('wb') as f:f.truncate(16*K*WIDTH)
    step=32
    for lo in range(0,len(a),step):
        sub=slice(lo,lo+step)
        ids=np.unique(abs(j[sub]));ids=ids[ids>0]
        local=np.sign(j[sub])*(np.searchsorted(ids,abs(j[sub]))+1)
        raw=whole.matrix(a[sub],local,p,i,K0,RULE).reshape(len(ids),M,h)
        b=fft(raw,axis=1,overwrite_x=True)
        ids=ids-1
        # Every arm basis comprises two halves, possibly in different slabs.
        coo=O[:,ids].tocoo()
        for row,col,w in zip(coo.row,coo.col,coo.data):
            if w>0:y[row]+=b[col]
            else:y[row]-=b[col]
        for s in range(0,M,8):
            u=np.ascontiguousarray(b[:,s:s+8])
            y[RANK:,s:s+8]+=(hold[:,ids]@u.reshape(len(ids),-1)).reshape(TESTS,8,h)
            z=(P@u.reshape(-1,h).T).T.reshape(len(ids),8,WIDTH)
            for k in range(8):
                v=np.memmap(path(out,s+k),mode='r+',dtype=complex,shape=(K,WIDTH))
                v[ids]+=z[:,k]
                del v
            del u,z
        del b,raw
        if lo%(step*4)==0:print('cross',case,lo,elapsed(*start),flush=True)
    for m in range(M):
        with path(out,m).open('ab') as f:np.ascontiguousarray(y[:,m]).tofile(f)
    disk=sum(path(out,m).stat().st_size for m in range(M))
    cost=elapsed(*start)
    assert disk==M*16*(K*WIDTH+(RANK+TESTS)*h)
    np.savez(out/'cross_info.npz',h=h,K=K,case=case,cost=cost,disk=disk)
    print('built',case,cost,disk,flush=True)

def factor(out,m,h,K,P,hold):
    with path(out,m).open('rb') as f:
        x=np.fromfile(f,dtype=complex,count=K*WIDTH).reshape(K,WIDTH).T
        y=np.fromfile(f,dtype=complex).reshape(RANK+TESTS,h).T
    return compress(x,y,P,hold)
def compress(x,y,P,hold):
    Q,_=qr(y[:,:RANK],mode='economic',overwrite_a=True,check_finite=False)
    T,R=qr(P@Q,mode='economic',overwrite_a=True,check_finite=False)
    B=solve_triangular(R,T.conj().T@x,check_finite=False)
    err=whole.relative(Q@(B@hold.T),y[:,RANK:])
    return Q,B,err
if __name__=='__main__':assemble(Path(sys.argv[1]),sys.argv[2])
