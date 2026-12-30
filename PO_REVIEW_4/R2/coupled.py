"""External experiment. Couple a GHOST PEC cylinder to touching triangular sheets."""
from fixtures import *
sys.path[:0]=[str(ROOT/'tools/GHOST'),sys.argv[1]]
import independent as fw
from ghost_backend.bor.solver import BorPecSolver
from ghost_backend.bor.kernels import modal_kernels_near,gauss_on_generatrix

def green(r,z,rp,zp,k,cap):
    # Azimuth-integrated coefficients. Trapezoid on separated rings only.
    r,z,rp,zp=np.broadcast_arrays(r,z,rp,zp)
    a,b,c,d=[x.ravel() for x in (r,z,rp,zp)]
    G=np.empty((len(a),cap+2),complex)
    dist2=(a-c)**2+(b-d)**2
    prod=a*c
    near=dist2<.04*prod
    ns=256+2*cap
    span=2-2*np.cos(np.arange(ns)*2*np.pi/ns)
    for mask in (False,True):
        ix=np.flatnonzero(near==mask)
        for j in range(0,len(ix),2048):
            h=ix[j:j+2048]
            if mask:
                G[h]=modal_kernels_near(a[h],b[h],c[h],d[h],k,cap)
            else:
                D=np.sqrt(dist2[h,None]+prod[h,None]*span)
                G[h]=np.fft.fft(np.exp(-1j*k*D)/D,axis=1)[:,:cap+2]/(2*ns)
    return G.reshape(*r.shape,cap+2)

def avg(r,z,seg,k,cap,order):
    # Unit uniform source on an axial interval. Grade on either side of
    # the closest z, integrating the coincident-ring logarithm in z.
    q,w=np.polynomial.legendre.leggauss(order)
    u=(q+1)/2
    a=np.clip(z[:,None],seg[:-1],seg[1:])
    out=np.zeros((*a.shape,cap+2),complex)
    for end in (seg[:-1],seg[1:]):
        i,j=np.nonzero(abs(end-a)>1.e-13)
        dz=end[j]-a[i,j]
        G=green(r[i,None],z[i,None],R,a[i,j,None]+dz[:,None]*u**3,k,cap)
        out[i,j]+=np.einsum('ijk,j->ik',G,1.5*w*u**2)*(abs(dz)/np.diff(seg)[j])[:,None]
    return out

def template(t,ed,P,az,q):
    # Radial and z current integrals on one sheet, duplicated by rotation.
    N=len(t)//len(az)
    a=np.stack([np.linalg.norm(t[:N,:,:2],axis=2),t[:N,:,2]],axis=2)
    p=np.einsum('qa,tac->tqc',q[:,:3],a)
    j=(p[:,:,None]-a[:,None])*q[None,:,None,3,None]/2
    d=np.ones(j.shape[:3])*q[None,:,None,3]
    def lift(v):
        indices=np.broadcast_to(np.arange(N)[:,None,None]*3+np.arange(3),v.shape)
        return csr_matrix((v.ravel(),indices.ravel(),np.arange(0,v.size+1,3)),shape=(N*len(q),3*N))
    e=ed.ravel()
    proj=P[abs(e)-1].multiply(np.sign(e)[:,None]).tocsr()
    scatter=[proj[i*3*N:(i+1)*3*N] for i in range(len(az))]
    return p.reshape(-1,2).T, [lift(x) for x in (j[...,0],j[...,1],d)],scatter

def interp(g,N):
    rows=np.arange(len(g.w))
    def mat(a,b):
        H=np.zeros((len(rows),N))
        H[rows,g.elem]=a
        H[rows,g.elem+1]=b
        return csr_matrix(H.T*g.w)
    return mat(g.T0,g.T1),mat(g.dRT0,g.dRT1)

def run(key,n,f,nb,cap,quality,lift,pulse,scale):
    start=time.perf_counter()
    cpu=time.process_time()
    def stamp(*args):
        print(round(time.perf_counter()-start,2),*args,flush=True)
    az,_,seg,_=geom(key,n)
    t,ed,P,nr=matrices(key,n,False)
    S,W=system(fw,t,ed,P,f,quality)
    (rp,zp),(jr,jz,div),sc=template(t,ed,P,az,fw.quad(4) if quality else fw.q7)
    radial=np.linspace(0,R,2*nb+1)
    axial=np.linspace(.03,-.03,6*nb+1)
    pts=[(x,.03) for x in radial]+[(R,y) for y in axial[1:]]+[(x,-.03) for x in radial[-2::-1]]
    s=BorPecSolver(pts,f*1.e9)
    k=s.k
    s.enable_streaming(cap,efie=True,mfie=False,workers=1,tile_budget_gb=.05)
    s.prepare_operators(cap,efie=True,mfie=False,workers=1)
    stamp('prepared shell',s.Nn)
    g=gauss_on_generatrix(s.gen,order=8 if quality else 5)
    T,D=interp(g,s.Nn)
    G=green(g.rho[:,None],g.z[:,None],rp,zp,k,cap)
    stamp('mixed kernel',G.shape)
    order=13 if quality else 9
    U=avg(g.rho,g.z,seg,k,cap,order)
    F=avg(rp,zp,seg,k,cap,order)
    q,w=np.polynomial.legendre.leggauss(2*order)
    p=(seg[:-1,None]+seg[1:,None])/2+np.diff(seg)[:,None]*q/2
    V=avg(p.ravel()*0+R,p.ravel(),seg,k,cap,order)
    V=np.einsum('iqjk,q->ijk',V.reshape(len(seg)-1,len(q),len(seg)-1,-1),w/2)
    V=(V+V.swapaxes(0,1))/2
    stamp('root kernel',S.shape)
    if lift or pulse:
        assert nb%n==0
        # Integral of the impressed phi component on each root segment.
        avg_g=((s.g.z[:,None]>seg[:-1])&(s.g.z[:,None]<seg[1:])&
               (np.abs(s.g.rho[:,None]-R)<1.e-10))*s.g.w[:,None]/np.diff(seg)
        np.testing.assert_allclose(avg_g.sum(0),1.)
    def pulse_rhs(m):
        drive=[]
        for e in EL:
            _,ct,phase_z,Ic,Is,_=s._angular_data(m,90-e)
            drive.extend([avg_g.T@(-ct*Is*phase_z),avg_g.T@(Ic*phase_z)])
        return (np.array(drive).T[:,None,:]*np.exp(-1j*m*np.radians(AZ))[None,:,None]).reshape(len(seg)-1,-1)/(2*np.pi)
    def block(m):
        Q=s.basis_transform(m)
        A=Q.conj().T@(s.assemble_mode(m,cap)/(1j*k*s.eta)@Q)
        E=Q.conj().T@np.stack([s.rhs_mode(m,90-e,pol) for e in EL for pol in ['VV','HH']],axis=1)
        B=(E[:,None,:]*np.exp(-1j*m*np.radians(AZ))[None,:,None]).reshape(len(E),-1)
        Z=G[...,abs(m)]
        gc=(G[...,abs(m-1)]+G[...,abs(m+1)])/2
        gs=(G[...,abs(m-1)]-G[...,abs(m+1)])/(2j)
        a=T@((g.rho*g.trho)[:,None]*gc)@jr + T@((g.rho*g.tz)[:,None]*Z)@jz - (D@Z@div)/k**2
        b=T@(-g.rho[:,None]*gs)@jr + (1j*m/k**2)*(T@Z@div)
        phase=np.exp(-1j*m*az)
        H=sum(x*y for x,y in zip(sc,phase))
        C=np.vstack([a,b])@H
        orient=np.repeat(phase,len(seg)-1)
        def copies(M,kind='g'):
            if kind=='g':
                v=M[:,:,abs(m)]
            elif kind=='c':
                v=(M[:,:,abs(m-1)]+M[:,:,abs(m+1)])/2
            else:
                v=(M[:,:,abs(m-1)]-M[:,:,abs(m+1)])/(2j)
            return np.tile(v,(1,len(az)))*orient[None,:]
        if lift and m:
            # Carry the sawtooth explicitly. For m != 0 its regular divergence
            # vanishes. Its azimuthal current is discontinuous in z at both
            # ends of the segment, which the continuous GHOST hats cannot span.
            fac=R/(1j*m)
            C[:s.Nn,-nr:]+=fac*(T@((g.rho*g.trho)[:,None]*copies(U,'s')))
            C[s.Nn:,-nr:]+=fac*(T@(g.rho[:,None]*copies(U,'c')))
            X=(H.conj().T@(jr.T@copies(F,'s')))*fac/(2*np.pi)
            Hss=-np.tile(copies(V,'c'),(len(az),1))*fac**2
            W[-nr:]-=fac*orient.conj()[:,None]*np.tile(pulse_rhs(m),(len(az),1))
        else:
            # For m=0 always use the negative regular shell divergence.
            # In the simplified trial at m!=0, absorb the jump into the
            # total modal vector unknown, with a correction to divergence.
            u=copies(U)
            C[:s.Nn,-nr:]+=(D@u)/k**2
            C[s.Nn:,-nr:]-=(1j*m/k**2)*(T@u)
            X=(H.conj().T@(div.T@copies(F)))/(2*np.pi*k**2)
            Hss=-np.tile(copies(V),(len(az),1))/k**2
        S[:,-nr:]+=X
        S[-nr:,:]+=X.T
        S[-nr:,-nr:]+=Hss*orient.conj()[:,None]/(2*np.pi)
        C=Q.conj().T@C
        if pulse:
            # Add one azimuthal constant per z interval within the junction
            # (outside the GHOST operator). Its direction is tangent to the
            # interval boundary, so the extra jump there creates no charge.
            def parts(M):
                return (M[...,abs(m)],(M[...,abs(m-1)]+M[...,abs(m+1)])/2,
                        (M[...,abs(m-1)]-M[...,abs(m+1)])/(2j))
            ug,uc,us=parts(U)
            vg,vc,_=parts(V)
            fg,_,fs=parts(F)
            def col(sgn):
                t=R*(T@((g.rho*g.trho)[:,None]*us))*sgn-1j*m*sgn/k**2*(D@ug)
                b=R*(T@(g.rho[:,None]*uc))-(m/k)**2*(T@ug)
                return s.basis_transform(sgn*m).conj().T@np.vstack([t,b])
            A=np.block([[A,col(1)],[col(-1).T,(R**2*vc-(m/k)**2*vg)/(2*np.pi)]])
            B=np.vstack([B,R*pulse_rhs(m)])
            row=((-R*(fs.T@jr)+1j*m/k**2*(fg.T@div))@H)/(2*np.pi)
            if lift and m:
                row[:,-nr:]+=(R**2/(2*np.pi*1j*m))*copies(V,'c')
            else:
                row[:,-nr:]-=1j*m/(2*np.pi*k**2)*copies(V)
            C=np.vstack([C,row])
            if scale:
                # Unit-amplitude pulses in place of 1/(2 pi dz) pulses.
                dx=2*np.pi*np.diff(seg)
                A[-len(dx):]*=dx[:,None]
                A[:,-len(dx):]*=dx[None,:]
                B[-len(dx):]*=dx[:,None]
                C[-len(dx):]*=dx[:,None]
        return A,B,C
    bare=np.zeros((len(AZ),len(EL),2),complex)
    cond=0
    records=[]
    for h in range(cap+1):
        blocks={m:block(m) for m in ([0] if h==0 else [h,-h])}
        for m,(A,B,C) in blocks.items():
            _,Bt,Ct=blocks[-m]
            lu,ck=factor(A)
            cond=max(cond,ck)
            Y=lu_solve(lu,B)
            S-=Ct.T@lu_solve(lu,C)
            W-=Ct.T@Y
            bare+=field(Bt,Y)
        if h in {4,8,12,16,24,32,48,64,96,cap}:
            lu,cs=factor(S)
            I=lu_solve(lu,W)
            err=np.linalg.norm(S@I-W)/np.linalg.norm(W)
            assert np.isfinite(I).all() and err<1.e-8
            amp=bare+field(W,I)
            free=bare+field(W[:-nr],lu_solve(factor(S[:-nr,:-nr])[0],W[:-nr]))
            coeff=I[-nr:].reshape(nr,len(AZ),len(EL),2)
            sym=np.linalg.norm(S-S.T)/np.linalg.norm(S)
            stamp('mode',h,'sym',sym,'schur cond',cs)
            records.append(dict(mode=h,amp=amp,free=free,root=coeff,bare=bare.copy(),sym=sym,
                                schur_cond=cs,body_cond=cond,residual=err,wall_s=time.perf_counter()-start,
                                peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
    s.close_streaming()
    cost={'cpu_s':time.process_time()-cpu} if scale else {}
    return dict(**{k:np.stack([row[k] for row in records]) for k in records[0]},**cost,triangles=len(t),
                count=len(S),roots=nr,body_elements=s.Nn-1,quality=quality)

if __name__=='__main__':
    for job in sys.argv[2:]:
        key,n,f,nb,cap,*extra=job.split('/')
        res=run(key,int(n),int(f),int(nb),int(cap),int('fine' in extra),'lift' in extra,'pulse' in extra,'scale' in extra)
        np.savez_compressed(HERE/('coupled_'+job.replace('/','_')+'.npz'),**res)
