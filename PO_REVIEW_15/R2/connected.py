"""Solve the closed EFIE and use reciprocity to impose interior equations."""
from interior import *
from scipy.linalg import lu_factor,lu_solve
from scipy.linalg.lapack import zgecon

def run(out,name):
    cpu,w=time.process_time(),time.perf_counter()
    whole.library(out/'enhanced')
    built=np.load(out/'built.npz')
    assert built['name']==name
    model=vehicle(name)
    case,MHz,rule,_=sets[name]
    p,i,arm,ie,touched,meta=model
    compact=name=='compact'
    physical=geometry.physical if case=='A' else drawing.physical
    stats=physical(model)[-1]
    az=np.arange(0,90,5);el=np.array([-60,0,60])
    d,e=whole.looks(az,el)
    k=2*np.pi*MHz/299.792458
    loc,nfit=locations(name)
    nbody=3*len(loc)
    points=midpoints(model)
    loc=np.vstack([loc,points])
    nprobe=3*len(loc)
    ids=np.unique(abs(ie[-meta['root_edges']//4:]))[1:]-1
    assert len(ids)==meta['root_edges']//4
    M,L=p.shape[:2];h=2*L-1
    K=int(abs(ie).max());q=len(touched);n=K+q
    nc=len(e);nr=nprobe+len(ids);allcols=nc+nr
    steps=[]
    def log(s):
        steps.append(elapsed(cpu,w))
        print(s,np.round(steps[-1],2),flush=True)
    # Integral and dyadic checks on the independently numbered physical mesh.
    if not compact:
        P,I=physical(model)[:2]
        testpts=loc[[0,7,13,23,30,49,78]]
        x1=kernel(out,P,I,k,testpts)
        x2=kernel(out,P,I,k,testpts,7,True)
        integ=whole.relative(x1,x2)
        del P,I,x1,x2
        assert integ<1.e-6,integ
    else:integ=np.nan
    log('geometry')
    b=waves(out,p,i,k,loc,d,e,len(ids))
    D=scale(p,i)[:h]
    Da=scale(arm,ie)
    assert len(Da)==K and min(Da)>0 and min(D)>0
    g,R=orbit(loc,d,e,k)
    g=np.pad(g,((0,0),(0,len(ids)),(0,0)))
    log('drive')
    raw=np.empty((4,K,K),complex)
    a=np.zeros((4,n,allcols),complex)
    # Append unit loads at the junction. Their observations give each
    # root flux including the effect of the interior constraints.
    a[0,ids,nc+nprobe+np.arange(len(ids))]=1.
    fin_error=0.
    for j in range(4):
        z=mesh.rotate(arm,j)
        raw[j]=whole.matrix(arm,ie,z,ie,k,rule)
        a[j,:K,:nc]=whole.drive(z,ie,d,e,k,4)
        a[j,:K,nc:nc+nprobe]=kernel(out,z,ie,k,loc).T
        if j==0 and len(points):
            A=kernel(out,z,ie,k,points,16)
            fin_error=whole.relative(A,kernel(out,z,ie,k,points,22,True))
            assert fin_error<1.e-8
            a[j,:K,nc+nbody:nc+nprobe]=A.T
    a=fft(a,axis=0,overwrite_x=True)
    S=np.zeros((4,n,n),complex)
    tmp=ifft(raw,axis=0,overwrite_x=True)
    for j in range(4):S[j,:K,:K]=tmp[j]*4
    del tmp,raw
    log('arm')
    v=a.copy()
    # A filled wall cell on the original body must have zero current
    # in every column, including the interior adjoint solves.
    diag=[];sym=[];ranks=[];cache={}
    rng=np.random.default_rng(1201)
    bare_modes=np.zeros((M,nc),complex)
    def loadmat(file,m):return stream.slab(file,(K,h),'r+',m%M)
    def link(cross,m):
        C=loadmat(cross,m).T
        Y,B,err=stream.reduce_cross(C,rng,compact)
        r=B.shape[0]
        F=np.zeros((h,r+q),complex);F[:,:r]=Y
        F[touched%h,r+np.arange(q)]=np.exp(-2j*np.pi*m*(touched//h)/M)/k
        U=np.zeros((r+q,n),complex);U[:r,:K]=B;U[r:,K:]=np.eye(q)
        ranks.append([m%M,r,err])
        return F,U
    def stash(cross,m,x,y,U):
        # Once the two reciprocal products have been formed, the original
        # cross block is dead. Recycle its disk space for back substitution.
        if compact:
            cache[m%M]=(x,y,U)
        else:
            buf=loadmat(cross,m).reshape(-1)
            pos=0
            for z in [x,y,U]:
                assert pos+z.size<=len(buf)
                buf[pos:pos+z.size].reshape(z.shape)[:]=z
                pos+=z.size
            cache[m%M]=y.shape[1]
    def take(cross,m):
        if compact:return cache[m]
        r=cache[m]
        buf=loadmat(cross,m).reshape(-1)
        return (buf[:h*allcols].reshape(h,allcols),buf[h*allcols:h*(allcols+r)].reshape(h,r),
                buf[h*(allcols+r):h*(allcols+r)+r*n].reshape(r,n))
    def project(block,F,U,G,V,m,transpose,lu,cnd):
        rhs=np.column_stack((b[m],F))
        sol=lu_solve(lu,rhs,trans=int(transpose),check_finite=False)
        er=whole.relative((block.T if transpose else block)@sol,rhs)
        diag.append([cnd,er])
        x=sol[:,:allcols];y=sol[:,allcols:]
        bare_modes[m]=-np.sum(b[-m,:,:nc]*x[:,:nc],0)/(M*4*np.pi)
        v[m%4]-=(4/M)*(V.T@(G.T@x))
        block_delta=(4/M)*((V.T@(G.T@y))@U)
        S[m%4]-=block_delta
        return x,y
    # Both signs use a single LU. The opposite signed mode has the transposed matrix.
    with (out/'wall').open('rb') as wall,(out/'cross').open('r+b') as cross:
        for m in range(49):
            block=stream.slab(wall,(h,h),'r',m)
            lu=lu_factor(np.asfortranarray(block),overwrite_a=True,check_finite=False)
            rc,info=zgecon(lu[0],np.linalg.norm(block,1));assert not info and rc>0
            F,U=link(cross,m)
            paired=m not in (0,48)
            G,V=link(cross,-m) if paired else (F,U)
            x,y=project(block,F,U,G,V,m,False,lu,1/rc)
            if paired:
                x2,y2=project(block,G,V,F,U,-m,True,lu,1/rc)
                stash(cross,-m,x2,y2,V)
                del x2,y2
            stash(cross,m,x,y,U)
            del x,y,block,lu,F,G,U,V
            if m%8==0:print(name,'mode',m,elapsed(cpu,w),flush=True)
        log('elim')
        arm_x=[]
        for j in range(4):
            sym.append(whole.relative(S[j],S[-j].T))
            arm_x.append(whole.solve(S[j],v[j],diag))
        del S
        log('reduced')
        # Accumulate the two response products mode by mode. Here the
        # outgoing half of a reciprocal product uses the opposite mode.
        gram=np.zeros((4,nr,nr),complex)
        transfer=np.zeros((4,nc,nr),complex)
        field=np.zeros((4,nr,nc),complex)
        base=np.zeros(nc,complex)
        current=np.zeros(nc);trace=np.zeros((4,q,allcols),complex)
        def products(m,x,op,length,denom):
            u=x[:,:nc];j=m%4
            field[j]+=op[:,nc:].T@u/denom
            base[:]-=np.sum(op[:,:nc]*u,axis=0)/(denom*4*np.pi)
            current[:]+=(abs(u)**2).sum(0)/denom
            X=x*length[:,None]
            weight=X[:,nc:].conj()/denom
            gram[-j]+=X[:,nc:].T@weight
            transfer[-j]+=X[:,:nc].T@weight
        for j,y in enumerate(arm_x):
            products(j,y[:K],a[-j,:K],Da,4)
        for m in range(M):
            x,y,U=take(cross,m)
            wflux=x-y@(U@arm_x[m%4])
            products(m,wflux,b[-m],D,M)
            trace[m%4]+=np.exp(2j*np.pi*m*(touched//h)/M)[:,None]*wflux[touched%h]*(4/M)
            del x,y,U,wflux
    log('return')
    base2=bare_modes.sum(0)-sum(np.sum(v[-j,:,:nc]*arm_x[j][:,:nc],0) for j in range(4))/(16*np.pi)
    replay=max(abs(base-base2))
    assert replay<2.e-10 and max(sym)<1.e-7 and np.max(diag,0)[1]<1.e-7
    herm=max(whole.relative(r,r.conj().T) for r in gram)
    assert herm<2.e-10
    leak=np.max(abs(trace))
    print('closure',replay,herm,leak,flush=True)
    assert leak<1.e-6
    diag0=np.array(diag)
    gap=fft(g,axis=0)/4-field
    amp,energy,left,fitdiag=constrain(gram,transfer,gap,base,nfit,name)
    expected=np.array([y[ids,:nc] for y in arm_x])
    errroot=whole.relative(fft(-left[0,:,nprobe:],axis=0),expected)
    assert errroot<1.e-8
    log('interior')
    rms=lambda X:np.sqrt(np.mean(abs(X)**2,axis=(1,2)))
    def shape(x):return x.reshape(-1,18,3,2)
    data=dict(name=name,case=case,MHz=MHz,rule=rule,loc=loc,nfit=nfit,variants=VARIANTS,
        amp=np.tile(shape(amp),(1,4,1,1)),bare=bare_modes.sum(0).reshape(18,3,2),
        current=np.sqrt(current).reshape(18,3,2),surface=shape(np.sqrt(np.maximum(0.,energy)/meta['unknowns'])),
        inner=shape(rms(left[:,:,:3*nfit])),held=shape(rms(left[:,:,3*nfit:nbody])),fin_dyadic=fin_error,
        fin=shape(rms(left[:,:,nbody:nprobe])) if not compact else np.empty(0),
        root_ids=ids,root_replay=errroot,roots=-left[:,:,nprobe:],
        range_eig=np.linalg.eigvalsh(gram[:,:3*nfit,:3*nfit])[:,[0,-1]],trace=leak,
        build=built['cost'],wall_build=built['wall'],disk=built['disk'],diag=diag0,fitdiag=fitdiag,
        herm=herm,reciprocal=replay,dyadic=integ,asym=max(sym),ranks=ranks,steps=steps,
        az=np.arange(0,360,5),el=el,**{k:meta[k] for k in ['panels','unknowns','root_edges','span_cells']})
    if compact:
        audit=dense(out,model,k,rule,loc,nfit,d,e,VARIANTS)
        print('dense',whole.relative(amp,audit['direct']),whole.relative(left,audit['dense_interior']),
              whole.relative(energy,audit['dense_energy']))
        for sol,ref in [(amp,'direct'),(left,'dense_interior'),(energy,'dense_energy')]:
            assert whole.relative(sol,audit[ref])<2.e-7
        data.update(audit)
    if name in ('standard','swept','fine','fineB'):
        data.update(extra_samples(gram,transfer,gap,base,nfit,nbody,nprobe,meta['unknowns']))
        data.update(near=shape(rms(left[:,:,nbody:nbody+9])),far=shape(rms(left[:,:,nbody+9:nprobe])))
        log('fin tests')
        data['steps']=steps
    dest=HERE if name in ('center','offset','compact') else HERE.parent/'R5'
    np.savez_compressed(dest/(name+'.npz'),**data)
    print('complete',name,elapsed(cpu,w),flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),sys.argv[2])
