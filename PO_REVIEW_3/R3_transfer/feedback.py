"""Plane-wave scattering from a PEC sphere and a single polarizable point."""
import os
for name in ["MKL_NUM_THREADS","OPENBLAS_NUM_THREADS","OMP_NUM_THREADS"]:
    os.environ[name]="1"
import csv
from pathlib import Path
import sys,resource
from time import perf_counter, process_time

HERE=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(HERE.parent/"R3_ghost"))
from local import (A,FREQ,K,ETA0,GAPS,MESH,CAP,sphere,load,MOMENT,np,
    special,BorPecSolver,lu_factor,lu_solve,get_lapack_funcs)

ALPHA0=2.e-6                            # m^3, fixed point polarizability
ALPHA=1/(1/ALPHA0+1j*K**3/(6*np.pi))    # outgoing radiation damping
CHI=1j*K*ALPHA/ETA0                     # current moment per local electric field
PREF=-1j*K*ETA0/(4*np.pi)
AZ=np.arange(0,360,5)
EL=np.array([0.,25.])
POL=["VV","HH"]
PHI=np.deg2rad(AZ)
THETA=90.-EL
PROJ=np.stack([np.cos(PHI[:,None])*np.sin(np.deg2rad(EL)),
               -np.sin(PHI[:,None])*np.ones(len(EL))],axis=-1)
DOT=np.cos(PHI[:,None])*np.cos(np.deg2rad(EL))

def exact(gap,order=112):
    # Independent sphere calculation with the polar axis along the radial point.
    x=K*A
    b=A+gap
    ell=np.arange(1,order+1)
    j=special.spherical_jn(ell,x)
    h=j-1j*special.spherical_yn(ell,x)
    hb=special.spherical_jn(ell,K*b)-1j*special.spherical_yn(ell,K*b)
    dj=j+x*special.spherical_jn(ell,x,True)
    dh=dj-1j*(special.spherical_yn(ell,x)+x*special.spherical_yn(ell,x,True))
    bare=1j*np.sum((-1.)**ell*(2*ell+1)*(dj/dh-j/h))/(2*K)
    # Multiply in this order to keep products representable at high degree.
    inc=-1j*K/(4*np.pi*b)*(2*ell+1)*hb
    scat=-(inc*dj)/dh
    green=ETA0/(1j*K*b)*np.sum(ell*(ell+1)*(scat*hb))
    modes=np.array([special.eval_gegenbauer(l-1,1.5,DOT) for l in ell])
    amp=np.einsum("l,lij->ij", ETA0*1j**(ell+1)/K*scat,modes)
    outgoing=PROJ*(PREF*np.exp(1j*K*b*DOT)-amp)[...,None]
    incoming=outgoing/PREF
    return bare*np.ones_like(incoming),incoming,outgoing,green

def couple(bare,incoming,outgoing,green,feedback=True):
    moment=CHI*incoming/(1-CHI*green if feedback else 1)
    return bare+outgoing*moment

def receive(s,gap,samples=512):
    # Electric field at the point from a surface current. The source dyadic
    # is symmetric, so the receiving row is a bilinear test of the electric
    # Green function at the opposite order. There is no MFIE load in this row.
    g=s.g
    phi=2*np.pi*np.arange(samples)/samples
    c,q=np.cos(phi),np.sin(phi)
    x=g.rho[:,None]*c-(A+gap)
    y=g.rho[:,None]*q
    z=g.z[:,None]
    R=np.sqrt(x*x+y*y+z*z)
    t=s.k*R
    radial=-1j*s.k*s.eta*np.exp(-1j*t)/(4*np.pi*R)
    u=radial*(1-1j/t-1/t**2)
    w=radial*(-1+3j/t+3/t**2)*x/R**2
    horizontal=c*(u+w*x)+q*w*y
    tangent=g.trho[:,None]*horizontal+g.tz[:,None]*w*z
    azimuth=-q*(u+w*x)+c*w*y
    def test(value):
        return s._test_accumulate((g.rho*g.w)[:,None]*(2*np.pi*np.fft.ifft(value,axis=1)))
    return np.vstack([test(tangent),test(azimuth)])

def write(path,rows):
    with (HERE/path).open("w") as f:
        w=csv.DictWriter(f,lineterminator="\n",fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

def run(n,cap=CAP):
    start=perf_counter()
    cpu=process_time()
    s=BorPecSolver(sphere(n),FREQ)
    s.enable_streaming(cap,efie=True,mfie=True,workers=1,tile_budget_gb=.05)
    s.prepare_operators(cap,efie=True,mfie=True,workers=1)
    source=np.stack([load(s,g)/MOMENT for g in GAPS],axis=-1)
    field=np.stack([receive(s,g) for g in GAPS],axis=-1)
    start_modes=perf_counter()
    signed=2*cap+1
    shape=(signed,len(EL),len(POL))
    b=np.empty(shape,complex)
    inc=np.empty(shape+(len(GAPS),),complex)
    out=np.empty_like(inc)
    green=np.empty((signed,len(GAPS)),complex)
    diagnostics=[]
    for m in sorted(range(-cap,cap+1),key=abs):
        Z=s.assemble_mode(m,cap,scale=.5)
        s.assemble_mfie_mode(m,cap,out=Z,scale=.5*s.eta,accumulate=True)
        Q=s.basis_transform(m)
        mat=Q.conj().T@Z@Q
        plane=np.stack([.5*(s.rhs_mode(m,t,p)+s.eta*s.rhs_mfie_mode(m,t,p))
                        for t in THETA for p in POL],axis=1)
        rhs=Q.conj().T@np.column_stack([source[:,m],plane])
        lu=lu_factor(mat)
        y=lu_solve(lu,rhs)
        cond,info=get_lapack_funcs('gecon',(mat,))(lu[0],np.linalg.norm(mat,1))
        assert cond>0 and info==0
        error=np.linalg.norm(mat@y-rhs,axis=0)/np.linalg.norm(rhs,axis=0)
        currents=Q@y
        dipole=currents[:,:len(GAPS)]
        plane=currents[:,len(GAPS):]
        green[m]=np.sum(field[:,m]*dipole,axis=0)
        inc[m]=(plane.T@field[:,m]).reshape(len(EL),len(POL),len(GAPS))
        for e,t in enumerate(THETA):
            for p in range(len(POL)):
                b[m,e,p]=s.farfield_mode(m,plane[:,2*e+p],t)[p]
            for j in range(len(GAPS)):
                out[m,e,:,j]=s.farfield_mode(m,dipole[:,j],t)
        diagnostics.append(dict(n=n,m=m,preparation_s=start_modes-start,wall_s=perf_counter()-start,
            cpu_s=process_time()-cpu,condition=1/cond,worst_relative_residual=max(error),
            peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
    s.close_streaming()
    assert all(np.isfinite(a).all() for a in (b,inc,out,green))
    file=f"transfer_{n}.npz" if cap==CAP else f"limited_{cap}.npz"
    np.savez(HERE/file,bare=b,incoming=inc,outgoing=out,green=green)
    return diagnostics

def collect(z,index,cap):
    # The order-dependent rotation cancels for the bare monostatic component.
    ms=np.arange(-cap,cap+1)
    phase=np.exp(1j*np.outer(PHI,ms))
    direct=PROJ*np.exp(1j*K*(A+GAPS[index])*DOT[...,None])
    bare=np.broadcast_to(np.sum(z["bare"][ms],axis=0),direct.shape)
    incoming=direct+np.einsum('am,mep->aep',phase.conj(),z["incoming"][ms,:,:,index])
    outgoing=direct*PREF+np.einsum('am,mep->aep',phase,z["outgoing"][ms,:,:,index])
    green=sum(z["green"][ms,index])
    return bare,incoming,outgoing,green

if __name__=="__main__":
    if len(sys.argv)>1:
        cap=int(sys.argv[1])
        assert cap in (7,14)
        rows=run(MESH[-1],cap)
        write(f"limited_{cap}.csv",rows)
        print(rows[-1])
        sys.exit(0)
    all_stats=[]
    for n in MESH:
        all_stats.extend(run(n))
        print(all_stats[-1],flush=True)
        write("systems.csv",all_stats)
        with np.load(HERE/f"transfer_{n}.npz") as z:
            for j,gap in enumerate(GAPS):
                result=collect(z,j,CAP)
                reference=exact(gap,136)
                print("gap",gap,"relative errors of bare, incoming, outgoing and G",
                      [np.linalg.norm(v-r)/np.linalg.norm(r) for v,r in zip(result,reference)],
                      "feedback",CHI*result[-1],CHI*reference[-1],flush=True)
