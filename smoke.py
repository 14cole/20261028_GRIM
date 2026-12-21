import trial,numpy as np,radial,time
def scene(n):
    rng=np.random.default_rng(5001)
    shared=rng.integers(0,2,(n,2),dtype='u1').astype(bool)
    corner=rng.normal(size=(n,2))
    a=rng.random(n)*2*np.pi
    b=a+rng.uniform(.06,2*np.pi-.06,n)
    x,y=rng.uniform(.001,.03,(2,n))
    p=corner+x[:,None]*np.c_[np.cos(a),np.sin(a)]
    q=corner+y[:,None]*np.c_[np.cos(b),np.sin(b)]
    po=np.where(shared[:,0:1],corner,p)
    pe=np.where(shared[:,0:1],p,corner)
    qo=np.where(shared[:,1:2],corner,q)
    qe=np.where(shared[:,1:2],q,corner)
    for obs in (True,False):
        v=(pe-po)/x[:,None] if obs else (qe-qo)/y[:,None]
        yield shared,(po,pe,qo,qe,x,y,np.c_[v[:,1],-v[:,0]]),obs
if __name__=='__main__':
    for bits,geo,obs in scene(360):
        for k in (1.,21.,19-10j):
            meta=[];v=[]
            for call in (radial.base,radial.batch):
                t=time.perf_counter();v.append(call(None,bits,k,obs,9,geometry=geo));meta.append(time.perf_counter()-t)
            print(obs,k,meta,[np.max(np.max(abs(x-y),axis=(1,2))/np.maximum(1.e-20,np.max(abs(x),axis=(1,2)))) for x,y in zip(*v)],radial.counter,flush=True)
