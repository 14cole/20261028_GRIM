"""Time two individual field evaluations from identical saved matrix blocks."""
from test import Path,HERE,time,resource,np,sys,geometry,probes,operator,drives,lu_factor,lu_solve,svd

def bench(out,mode,grid=None,points=None,tag='center',dest=HERE):
    t,w=time.process_time(),time.perf_counter()
    p,ix=geometry(56,True) if grid is None else grid
    M,L=p.shape[:2]
    h=2*L-1
    k=2*np.pi*10000/299.792458
    loc=(probes() if points is None else points)[:24 if mode=='inside' else 0]
    ops=operator(out,p,ix,k,loc,5,0)
    b,g,scale=drives(p,ix,k,loc)
    a=np.deg2rad(24)
    R=np.array([[np.cos(a),np.sin(a),0],[np.sin(a),-np.cos(a),0],[0,0,1]])
    results=[]
    for m,A in enumerate(ops):
        Z=np.memmap(out/(tag+'.raw'),mode='r',dtype=complex,shape=(h,h),offset=m*h*h*16)
        B,G,C=b[m],g[m],b[-m]
        if m not in (0,M//2):
            phase=np.ones(h,complex);phase[:L]=-np.exp(-2j*np.pi*m/M)
            B=np.hstack([B,phase[:,None]*C])
            G=np.hstack([G,(R@g[-m].reshape(len(loc),3,b.shape[-1])).reshape(G.shape)])
            C=np.hstack([C,phase[:,None].conj()*b[m]])
        lu=lu_factor(np.asfortranarray(Z),overwrite_a=True,check_finite=False)
        x=lu_solve(lu,B,check_finite=False)
        if len(loc):
            Y=lu_solve(lu,A.T,trans=1).T*scale
            U,S,V=svd(Y,full_matrices=False)
            y=V.conj().T@((S/(1+S*S))[:,None]*(U.conj().T@(G-A@x)))
            x+=lu_solve(lu,scale[:,None]*y)
        val=-np.sum(C*x,axis=0)/(M*4*np.pi)
        results.append(val.reshape(-1,3,3,2).sum(0))
        del lu,Z
    cost=[time.process_time()-t,time.perf_counter()-w,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024]
    print(mode,cost,flush=True)
    ref=np.load(dest/(tag+'.npz'))['orders'][2 if len(loc) else 0]
    np.testing.assert_allclose(results,ref,atol=2.e-10)
    prefix='' if tag=='center' else tag+'_'
    np.savez_compressed(dest/(prefix+'time_'+mode+'.npz'),cost=cost,orders=results)
if __name__=='__main__':bench(Path(sys.argv[1]),sys.argv[2])
