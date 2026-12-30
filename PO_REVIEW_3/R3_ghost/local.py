"""Signed GHOST modal response of a PEC sphere to an off-axis Hertzian dipole."""
import os
for key in ("OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","OMP_NUM_THREADS"):
    os.environ[key]="1"
from pathlib import Path
import csv
import resource
import sys
from time import perf_counter
import numpy as np
from scipy import special
from scipy.linalg import lu_factor,lu_solve,get_lapack_funcs
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"tools/GHOST"))
from ghost_backend.bor.solver import BorPecSolver,solve_bor,C0,ETA0

A=0.020
FREQ=3.e9
K=2*np.pi*FREQ/C0
GAPS=(.004,.010)
AZ=np.arange(.5,360,1.)
PHI=np.deg2rad(AZ)
MOMENT=1.e-3  # A m

def sphere(n):
    t=np.linspace(0,np.pi,n+1)
    pts=A*np.stack([np.sin(t),np.cos(t)],1)
    pts[[0,-1],0]=0.
    return pts

def exact(gap,order=112,phi=PHI):
    # Axis along the radial dipole. With exp(+iwt), outgoing waves use h_l^(2).
    b=A+gap
    ell=np.arange(1,order+1)
    x=K*A
    j=special.spherical_jn(ell,x)
    h=j-1j*special.spherical_yn(ell,x)
    hb=special.spherical_jn(ell,K*b)-1j*special.spherical_yn(ell,K*b)
    dj=j+x*special.spherical_jn(ell,x,True)
    dh=dj-1j*(special.spherical_yn(ell,x)+x*special.spherical_yn(ell,x,True))
    inc=-1j*K*MOMENT/(4*np.pi*b)*(2*ell+1)*hb
    leg=np.array([special.eval_gegenbauer(l-1,1.5,np.cos(phi)) for l in ell])*np.sin(phi)
    scat=-inc*dj/dh
    current=-(inc*j+scat*h)@leg
    far=(ETA0*(1j)**(ell+1)/K*scat)@leg
    return np.stack([current,far])

def load(s,gap,nsample=512):
    # Compute the tested fields of a radial current element at +x.
    # E = -i eta k (I + grad grad / k^2) G . u, H = grad G cross u.
    g=s.g
    phi=np.arange(nsample)*(2*np.pi/nsample)
    c=np.cos(phi)
    q=np.sin(phi)
    x=g.rho[:,None]*c-(A+gap)
    y=g.rho[:,None]*q
    z=g.z[:,None]
    r=np.sqrt(x*x+y*y+z*z)
    t=s.k*r
    base=MOMENT*np.exp(-1j*t)/(4*np.pi*r)
    ex=-1j*s.eta*s.k*base*(1-1j/t-1/t**2)
    er=-1j*s.eta*s.k*base*(-1+3j/t+3/t**2)*x/r**2
    ex+=er*x
    ey,ez=er*y,er*z
    grad=-(1+1j*t)*base/r**2
    hy,hz=grad*z,-grad*y
    et=g.trho[:,None]*(ex*c+ey*q)+g.tz[:,None]*ez
    ep=ey*c-ex*q
    ht=g.trho[:,None]*(hy*q)+g.tz[:,None]*hz
    hp=hy*c
    def project(a):
        b=np.fft.fft(a,axis=1)*(2*np.pi/nsample)
        return s._test_accumulate((g.rho*g.w)[:,None]*b)
    return np.vstack([project(.5*(et-s.eta*hp)),project(.5*(ep+s.eta*ht))])

def trial(n,cap):
    assert n%2==0
    points=sphere(n)
    start=perf_counter()
    plain=solve_bor(points,FREQ,np.arange(0,181,5.),formulation="cfie",workers=1)
    assert plain["mode_converged"] and not plain["warnings"]
    standard=int(plain["modes_used"])
    normal_time=perf_counter()-start
    begin=perf_counter()
    s=BorPecSolver(points,FREQ)
    s.enable_streaming(cap,efie=True,mfie=True,workers=1,tile_budget_gb=.05)
    s.prepare_operators(cap,efie=True,mfie=True,workers=1)
    rhs=np.stack([load(s,gap) for gap in GAPS],axis=-1)
    check=np.stack([load(s,gap,256) for gap in GAPS],axis=-1)
    modes=np.r_[0:cap+1,-cap:0]
    rhs_difference=np.linalg.norm((rhs[:,modes]-check[:,modes]).ravel())/np.linalg.norm(rhs[:,modes].ravel())
    prepared=perf_counter()
    data=np.empty((2*cap+1,len(GAPS),2),complex)
    stats=[]
    for m in sorted(modes,key=abs):
        m=int(m)
        mat=s.assemble_mode(m,cap,scale=.5)
        s.assemble_mfie_mode(m,cap,out=mat,scale=.5*s.eta,accumulate=True)
        Q=s.basis_transform(m)
        Z=Q.conj().T@mat@Q
        B=Q.conj().T@rhs[:,m]
        lu=lu_factor(Z)
        Y=lu_solve(lu,B)
        rcond,code=get_lapack_funcs("gecon",(Z,))(lu[0],np.linalg.norm(Z,1))
        assert code==0 and rcond>0
        residual=np.linalg.norm(Z@Y-B)/np.linalg.norm(B)
        X=Q@Y
        for i in range(len(GAPS)):
            data[m,i,0]=X[s.Nn+n//2,i]
            data[m,i,1]=s.farfield_mode(m,X[:,i],90.)[1]
        stats.append(dict(n=n,m=m,max_order=cap,plain_stop=standard,plain_cap=plain['mode_cap'],
                          plain_s=normal_time,prepare_s=prepared-begin,condition=1/rcond,
                          rhs_change=rhs_difference,residual=residual,
                          running_s=perf_counter()-begin,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024))
    s.close_streaming()
    return data,stats

def synth(data,m):
    orders=np.arange(-m,m+1)
    return np.einsum("mp,mij->ijp",np.exp(1j*np.outer(orders,PHI)),data[orders])

MESH=(48,96)
CAP=40

def write(path,rows):
    with (HERE/path).open("w") as out:
        w=csv.DictWriter(out,lineterminator="\n",fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)

def run():
    all_stats=[]
    for n in MESH:
        z,stats=trial(n,CAP)
        assert np.isfinite(z).all()
        all_stats.extend(stats)
        write("systems.csv",all_stats)
        np.save(HERE/f"signed_{n}.npy",z)
        print(stats[-1],flush=True)
        for j,gap in enumerate(GAPS):
            ref=exact(gap,136)
            for m in [stats[0]["plain_stop"],stats[0]["plain_cap"],20,30,CAP]:
                y=synth(z,m)[j]
                print('gap',gap,m,'relative RMS errors',np.linalg.norm(y-ref,axis=-1)/np.linalg.norm(ref,axis=-1),flush=True)

if __name__=="__main__":
    run()
