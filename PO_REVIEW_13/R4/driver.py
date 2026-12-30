"""R12 elimination with supplied surface and physical current indices."""
import stream
from stream import *
def run(path,model,root_ids):
    f=10
    exact=False
    rule=(2,4,6)
    whole.library(path)
    t,w=time.process_time(),time.perf_counter()
    steps=[]
    def log(s):
        steps.append([time.process_time()-t,time.perf_counter()-w,whole.rss()])
        print(s,np.round(steps[-1],2),flush=True)
    p,i,arm,ie,touched,meta=model
    print(meta,flush=True)
    az=np.arange(0,90,5);el=np.array([-60,0,60])
    d,e=whole.looks(az,el)
    k=2*np.pi*f/.299792458
    L=p.shape[1];h=2*L-1;K=int(abs(ie).max());q=len(touched);n=K+q;nc=len(e)
    diag=[];sym=[];ranks=[]
    rng=np.random.default_rng(1201)
    assert len(root_ids)==meta['root_edges']//4 and i.max()==M*h
    with tempfile.TemporaryFile() as wall,tempfile.TemporaryFile() as cross:
        build_wall(wall,p,i,k,h,rule)
        log('wall')
        b=fft(whole.drive(p,i,d,e,k).reshape(M,h,-1),axis=0,overwrite_x=True)
        log('drive')
        stream.build_cross(cross,arm,ie,p,i,k,h,K,rule)
        disk=wall.seek(0,2)+cross.seek(0,2)
        S=np.zeros((4,n,n),complex)
        a=np.zeros((4,n,nc),complex)
        for j in range(4):
            S[j,:K,:K]=whole.matrix(arm,ie,mesh.rotate(arm,j),ie,k,rule)
            a[j,:K]=whole.drive(mesh.rotate(arm,j),ie,d,e,k)
        a=fft(a,axis=0,overwrite_x=True)
        S=ifft(S,axis=0,overwrite_x=True)*4
        log('arms')
        def link(m):
            C=slab(cross,(K,h),'r',m%M).T
            Y,B,err=reduce_cross(C,rng,exact)
            r=B.shape[0]
            D=np.zeros((h,r+q),complex);D[:,:r]=Y
            D[touched%h,r+np.arange(q)]=np.exp(-2j*np.pi*m*(touched//h)/M)/k
            # Keep constraints on the filled footprint exact.
            E=np.zeros((r+q,n),complex);E[:r,:K]=B;E[r:,K:]=np.eye(q)
            ranks.append([m%M,r,err])
            return D,E
        bare_modes=np.zeros((49,nc),complex)
        # Store Schur drives by individual signed mode for a second
        # decomposition of the field. The final four sectors remain coupled.
        u=np.zeros((M,n,nc),complex)
        for m in range(49):
            block=slab(wall,(h,h),'r',m)
            paired=m not in (0,48)
            F,U=link(m)
            G,V=link(-m) if paired else (F,U)
            sol=whole.solve(block,np.column_stack((b[m],F)),diag)
            x=sol[:,:nc];y=sol[:,nc:]
            bare_modes[m]=-(1+paired)*np.sum(b[-m]*x,axis=0)/(M*4*np.pi)
            u[m]=(4/M)*(V.T@(G.T@x))
            small=G.T@y
            if paired:
                u[-m]=(4/M)*(U.T@(y.T@b[-m]))
            else:
                sym.append(whole.relative(small,small.T))
                small=.5*(small+small.T)
            delta=(4/M)*((V.T@small)@U)
            S[m%4]-=delta
            if paired:S[(-m)%4]-=delta.T
            if m%8==0:print('mode',m,ranks[-1],'CPU',round(time.process_time()-t,1),flush=True)
            del block,F,G,U,V,sol,x,y,small,delta
    log('eliminated')
    v=a-u.reshape(M//4,4,n,nc).sum(0)
    sector=[];roots=[];direct=[]
    scatter=np.zeros((M,nc),complex)
    for j in range(4):
        sym.append(whole.relative(S[j],S[-j].T))
        y=whole.solve(S[j],v[j],diag)
        roots.append(y[root_ids])
        sector.append(-np.sum(v[-j]*y,axis=0)/(16*np.pi))
        direct.append(-np.sum(a[-j]*y,axis=0)/(16*np.pi))
        for m in range((-j)%4,M,4):
            scatter[m]=np.sum(u[m]*y,axis=0)/(16*np.pi)
    log('complete')
    bare=bare_modes.sum(0)
    amp=bare+np.sum(sector,axis=0)
    np.testing.assert_allclose(amp,bare+np.sum(direct,axis=0)+scatter.sum(0),atol=1.e-11,rtol=1.e-11)
    assert np.isfinite(amp).all() and np.max(diag,axis=0)[1]<1.e-7 and max(sym)<1.e-7
    tiled=lambda x:np.tile(x.reshape(18,3,2),(4,1,1))
    return dict(**meta,amp=tiled(amp),bare=tiled(bare),roots=np.array(roots),root_ids=root_ids,sector=np.array(sector),
        bare_modes=bare_modes.reshape(49,18,3,2),arm_terms=np.array(direct).reshape(4,18,3,2),
        wall_terms=scatter.reshape(M,18,3,2),diag=np.array(diag),symmetry=np.array(sym),stages=np.array(steps),
        ranks=np.array(ranks),disk_bytes=disk,exact=exact,rule=rule,drive_order=4,GHz=f,case='full',
        az=np.arange(0,360,5),el=el,cpu_s=steps[-1][0],wall_s=steps[-1][1],peak_MiB=whole.rss())
