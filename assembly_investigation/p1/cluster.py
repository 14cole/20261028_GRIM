"""Off-axis Maxwell multiple-scattering check. Separate Python 3.12 environment:
pip install treams==0.4.7 scipy==1.15.3 numpy==2.4.6
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python cluster.py
All 15 nonempty subassemblies share the same translation blocks.
"""
from time import perf_counter
try:
    import resource  # Linux only for RSS reporting
except ImportError:
    resource = None
from itertools import combinations
import numpy as np
import treams as tr
from scipy.special import spherical_jn as j, spherical_yn as y
from scipy.linalg import lu_factor, lu_solve

CENTERS = .0254 * np.array([[0,0,0], [.5,7.5,.75], [5.35,5.05,-.5], [-5.7,-3,1.4]])
RADII = .0254 * np.array([4,2.05,2.25,1.75])
AZ = np.arange(360)
FREQ = np.array([.75,1.5,2.25])
ALL = [p for n in range(1,5) for p in combinations(range(4),n)]
D = np.stack([np.cos(np.radians(AZ)),np.sin(np.radians(AZ)), np.zeros_like(AZ)], axis=-1)
V = np.tile([0.,0.,1.], (len(D),1))
H = np.cross(V,D)
POL = np.stack([V,H],axis=1)

def tdiag(x,n,p,z):
    # time exp(-i omega t) inside treams. z normalized to free-space impedance.
    u = j(n,x)
    v = u + 1j*y(n,x)
    du = j(n,x,derivative=True) + u/x
    dv = du + 1j*(y(n,x,derivative=True)+y(n,x)/x)
    return np.where(p==0,-(u-1j*z*du)/(v-1j*z*dv),-(du+1j*z*u)/(dv+1j*z*v))

def setup(f,L):
    k = 2*np.pi*f*1e9/299792458.
    opt = dict(k0=k,poltype='parity')
    sw = tr.SphericalWaveBasis.default(L, nmax=4, positions=CENTERS)
    print('degrees',len(sw),flush=True)
    pw = tr.PlaneWaveBasisByUnitVector.default(-D)
    # Incident polarization basis of treams is (V,iH) at incidence -D.
    E = np.asarray(tr.efield([[0.,0.,0.]],basis=pw,**opt))[0].T
    inc = np.asarray(tr.expand((sw,pw),**opt))*np.sum(E.conj()*POL.reshape(-1,3),axis=1)
    # Radiation at a remote sphere about one origin, then shift to all centers.
    loc = tr.SphericalWaveBasis.default(L)
    r = 3e7/k
    W = np.asarray(tr.efield(r*D,basis=loc,modetype='singular',**opt))
    out = np.einsum('ape,ael->apl',POL,W).reshape(len(E),-1)
    out *= r*np.exp(-1j*k*r)*np.sqrt(4*np.pi)
    out = np.concatenate([out*np.repeat(np.exp(-1j*k*D@c),2)[:,None] for c in CENTERS],axis=1)
    # U maps outgoing moments at all other centers to incident regular coefficients.
    U = np.asarray(tr.expand(sw,('regular','singular'),where=sw.pidx[:,None]!=sw.pidx,**opt))
    U[sw.pidx[:,None]==sw.pidx] = 0  # treams masks self blocks, set explicitly too
    assert np.isfinite(U).all()
    return sw,inc,out,U,opt


def check_surface(args,J,z,N=35):
    sw,inc,out,U,opt=args
    k=opt['k0']
    i=np.arange(N)+.5
    x=1-2*i/N
    p=np.pi*(1+np.sqrt(5))*i
    r=np.sqrt(1-x*x)
    n=np.column_stack([x,r*np.cos(p),r*np.sin(p)])
    pos=np.concatenate([c+a*n for c,a in zip(CENTERS,RADII)])
    n=np.tile(n,(4,1))[:,None,:]
    ref=np.exp(-1j*k*pos[:,0])[:,None,None]
    E=np.asarray(tr.efield(pos,basis=sw,modetype='singular',**opt))
    E=ref*POL[0]+np.einsum('pem,ms->pse',E,J[:,:2])
    R=E-(E*n).sum(axis=-1,keepdims=True)*n
    if z:
        H=np.asarray(tr.hfield(pos,basis=sw,modetype='singular',**opt))
        H=ref*np.cross(-D[0],POL[0])+np.einsum('pem,ms->pse',H,J[:,:2])
        R-=z*np.cross(n,H)
    print('bc', z,np.linalg.norm(R,axis=-1).max(),np.sqrt(np.mean(np.sum(abs(R)**2,axis=-1))))

def isolated_check(k,z,fields):
    # Backscatter sum in place of the angular plane-wave and far-field maps.
    n = np.arange(1,41)
    err = []
    for i,rad in enumerate(RADII):
        b,a = [tdiag(k*rad,n,p,z) for p in (0,1)]
        assert np.max(np.abs(1+2*np.r_[a,b])) < 1+1e-12  # passivity
        amp = -1j*np.sqrt(np.pi)/k*np.sum((-1)**n * (2*n+1)*(b-a))
        ref = amp.conjugate()*np.exp(2j*k*D@CENTERS[i])
        err.append(np.max(abs(fields[str(i)]-ref))/abs(amp))
    print('isolated max relative complex error',max(err))

def solve(args,orders,z):
    sw,inc,out,U,opt = args
    x = opt['k0']*RADII[sw.pidx]
    diag = tdiag(x,sw.l,sw.pol,z)
    results={}
    for p in ALL:
        idx = np.where(np.isin(sw.pidx,p) & (sw.l<=np.array(orders)[sw.pidx]))[0]
        # Balance by sqrt(T) so very high orders do not dominate conditioning.
        a = np.sqrt(diag[idx])
        C = (a[:,None]*U[np.ix_(idx,idx)])*a
        b = a[:,None]*inc[idx]
        rad = out[:,idx]*a
        def receive(v):
            return np.einsum('ij,ji->i',rad,v).reshape(-1,2).T.conj()
        def couple(B):
            return lu_solve(lu_factor(np.eye(len(B))-B),b)
        t = perf_counter()
        J = couple(C)
        results[''.join(map(str,p))] = receive(J) # exp(+i omega t)
        if p==(0,1,2,3):
            print('full', orders, z, len(idx), round(perf_counter()-t,3),flush=True)
            if orders[0]==13:
                X=np.zeros((len(sw),2),complex)
                X[idx]=a[:,None]*J[:,:2]
                check_surface(args,X,z)
                isolated_check(opt['k0'],z,results)
                cross = np.einsum('ij,ji->i',rad.reshape(-1,2,len(idx))[:,::-1,:].reshape(rad.shape),J)
                print('VH-HV max m',max(abs(cross[::2]-cross[1::2])))
            # Path truncations, then exact solution with the pod-pod blocks zero.
            first = C@b
            results['two'] = receive(b+first)
            results['three'] = receive(b+first+C@first)
            body = sw.pidx[idx]==0
            results['bistar'] = receive(couple(C*(body[:,None]|body)))
    return results

if __name__=='__main__':
    t0=perf_counter()
    materials = {0:'cluster',.35:'cluster_z'}
    saved = {z:[] for z in materials}
    for f in FREQ:
        args = setup(f,13)
        print('setup',f,perf_counter()-t0,flush=True)
        for z in materials:
            hi=solve(args,[13,11,11,11],z)
            lo=solve(args,[10,8,8,8],z)
            for s in hi:
                print(s, np.max(abs(20*np.log10(abs(hi[s]/lo[s])))))
            saved[z].append({**hi,**{'lo_'+s:v for s,v in lo.items()}})
        del args
    for z,name in materials.items():
        series = saved[z]
        packed={s:np.stack([d[s] for d in series]) for s in series[0]}
        np.savez(name+'.npz',f=FREQ,az=AZ,**packed)
    print('total s',perf_counter()-t0)
    if resource:
        print('peak RSS (KiB on Linux)', resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
