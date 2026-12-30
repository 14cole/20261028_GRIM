"""Reciprocal sector storage in complex64 with moment accumulation, Fourier sums and solve in complex128."""
from pathlib import Path
import ctypes as ct
import os,resource,sys,time,tempfile
import numpy as np
from scipy.linalg import lu_factor, lu_solve
from scipy.linalg.lapack import zgecon
from vehicle import build
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
def solve(t,f,g,az,el,workers,libdir,cf=False):
    import cyclic as cy
    nt=len(t)
    t,edges,total=cy.mesh(t)
    perm,ids,sign=cy.order(t,g)
    n=total//g
    assert g in [2,4] and len(ids[0])==n
    # Contiguous axial strips reduce the number of panels touching a tile.
    y=np.zeros(total)
    np.add.at(y,abs(edges.ravel())-1,np.repeat(t[:,:,1].mean(1),3))
    order=np.argsort(y[ids[0]],kind='stable')
    ids=ids[:,order]; sign=sign[:,order]
    perm[ids]=sign*np.arange(1,total+1).reshape(ids.shape)
    lib=ct.CDLL(str(libdir/('both.so' if cf else 'pack.so')))
    if cf:
        lib.pack,lib.unpack=lib.cfpack,lib.cfunpack
    P,I=ct.c_void_p,ct.c_int
    lib.pack.argtypes=[P,I,I,P,P,I,P,I,P,I,ct.c_double,P,P,I,I]
    lib.pack.restype=None
    lib.unpack.argtypes=[P,P,I,I,I,I];lib.unpack.restype=None
    k=2*np.pi*f/.299792458
    q,r,s=cy.q3,cy.q7,cy.quad(8)
    shape=(n*n if cf else n*(n+1)//2,g)
    filebacked=os.environ.get("PACK_ON_DISK","0")=="1"
    if filebacked:
        # Allow a simultaneous second process to reclaim these pages during LU.
        scratch=tempfile.TemporaryFile()
        z=np.memmap(scratch,dtype=np.complex64,mode='w+',shape=shape)
    else:z=np.empty(shape,dtype=np.complex64)
    start=time.perf_counter()
    lib.pack(t.ctypes.data,nt,n,edges.ctypes.data,q.ctypes.data,len(q),r.ctypes.data,len(r),
             s.ctypes.data,len(s),k,z.ctypes.data,perm.ctypes.data,g,workers)
    if filebacked:z.flush()
    form=time.perf_counter()-start
    print('form',nt,n,form,z.nbytes,flush=True)
    d,v,h=cy.grid(az,el)
    b=np.zeros((total,2,len(d)),complex)
    if cf:
        H=np.zeros_like(b)
        norms=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        norms/=np.linalg.norm(norms,axis=1)[:,None]
        nd=norms@d.T
        npol=[norms@pol.T for pol in (v,h)]
    for a,l,c,w in cy.q7:
        p=t[:,0]*a+t[:,1]*l+t[:,2]*c
        phase=np.exp(1j*k*(p@d.T))*(w*.5)
        for j in range(3):
            e=edges[:,j]
            for i,pol in enumerate([v,h]):
                ae=(p-t[:,j])@pol.T
                weight=phase*np.sign(e[:,None])
                np.add.at(b[:,i],abs(e)-1,ae*weight)
                if cf:
                    np.add.at(H[:,i],abs(e)-1,(ae*nd-((p-t[:,j])@d.T)*npol[i])*weight)
    B=b[ids]*sign[:,:,None,None]
    del b,phase
    if cf:
        del nd,npol
        H=H[ids]*sign[:,:,None,None]
        rhs=np.fft.fft(.5*(B+H),axis=0).reshape(g,n,-1)
        del H
    else:
        rhs=np.fft.fft(B,axis=0).reshape(g,n,-1)
    x=np.empty_like(rhs)
    rcond=[]
    for j in range(g if cf else g//2+1):
        u=np.empty((n,n),order='F',dtype=complex)
        lib.unpack(z.ctypes.data,u.ctypes.data,n,g,j,workers)
        norm=max(np.sum(abs(u[:,i:i+128]),axis=0).max() for i in range(0,n,128))
        lu=lu_factor(u,overwrite_a=True,check_finite=False)
        assert np.shares_memory(lu[0],u)
        x[j]=lu_solve(lu,rhs[j],check_finite=False)
        if not cf and 0<j<g//2:x[-j]=lu_solve(lu,rhs[-j],trans=1,check_finite=False)
        rcond.append(zgecon(lu[0],norm)[0])
        print('solved',j,time.perf_counter()-start,rcond[-1],flush=True)
        del lu,u
    current=np.fft.ifft(x,axis=0).reshape(B.shape)
    field=-np.einsum('kiam,kibm->mab',B,current)/(4*np.pi)
    if cf:field*=1j*k
    amp=field.reshape(len(az),len(el),4)[...,[0,3,1,2]]
    assert np.isfinite(amp).all()
    return dict(amp=amp,az=az,el=el,f=f,rcond=rcond,triangles=nt,unknowns=total,sectors=g,
                disk_backed=filebacked,packed_bytes=z.nbytes,formation_s=form,solve_s=time.perf_counter()-start,
                peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,workers=workers)

if __name__=='__main__':
    libdir=Path(sys.argv[1]).resolve()
    sys.path[:0]=[str(libdir),str(ROOT),str(ROOT/'tools/GHOST')]
    import cyclic as cy
    workers=int(os.environ.get('OPENBLAS_NUM_THREADS','1'))
    target,f=sys.argv[2:4]
    start=time.perf_counter()
    if target in ['four','wing']:
        t=cy.model(target,3);g=4 if target=='four' else 2
        az,el=np.arange(0,360,12),[0.,15.]
    else:
        if target=='old':
            from rocket import shape
            t=shape('48+35')*np.array([8/6,96/60,8/6])
        else:t=build(float(target))
        g=4;az=np.arange(0,360,5);el=[0.,15.]
    print(target,len(t),f,workers,flush=True)
    cf='cf' in sys.argv[4:]
    stats=solve(t,float(f),g,az,el,workers,libdir,cf)
    if cf:target='cf_'+target
    stats['elapsed_s']=time.perf_counter()-start
    stats['edge_mm']=1000*np.percentile(np.linalg.norm(t-np.roll(t,1,1),axis=-1),[50,90,100])
    np.savez(HERE/f'{target}_{f}.npz',**stats)
    print('elapsed',stats['elapsed_s'],stats['peak_MiB'],flush=True)
