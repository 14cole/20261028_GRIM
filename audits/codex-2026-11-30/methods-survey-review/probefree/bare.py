"""Apply the previously published Maue/combined-layer operator to a single exterior PEC."""
import argparse, json, resource, time
from pathlib import Path
import numpy as np
from scipy import linalg,special
import kress
p=argparse.ArgumentParser();p.add_argument('shape',choices=['u','square','circle']);p.add_argument('n',type=int);p.add_argument('--offset',type=float,default=0.);p.add_argument('--grade',type=int,default=2);p.add_argument('--out',type=Path,default=Path('results'));p.add_argument('--ref-root',type=Path,default=Path('../modes/results'));a=p.parse_args()
a.out.mkdir(exist_ok=True,parents=True);t=time.perf_counter()
C=299792458.;d=np.arange(0.,360.,2.)
if a.shape=='square':
    vertices=.6*np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]])
    k=np.sqrt(2)*40*np.pi/.6*(1+a.offset)
    cv=kress.polygon(vertices,a.n,a.grade)
elif a.shape=='u':
    vertices=.01*np.array([[0.,0.],[10.,0.],[10.,8.],[8.,8.],[8.,2.],[2.,2.],[2.,8.],[0.,8.]])
    k=2*np.pi/C*4.85e9*(1+a.offset)
    cv=kress.polygon(vertices,a.n,a.grade)
else:
    # Bessel J_0 first root provides an exact interior Dirichlet mode on the circle.
    r=.043;center=np.array([.0134,-.0091]);k=special.jn_zeros(0,1)[0]/r*(1+a.offset)
    cv=kress.circle(a.n,r,center)
dirs=np.vstack([np.cos(np.deg2rad(d)),np.sin(np.deg2rad(d))])
phase=np.exp(1j*k*(cv.xy@dirs)); nd=cv.normal@dirs
V,N=kress.potential(cv,cv,k,1,1,1,laplace=True)
far=(-1j*k)*(nd+1)*phase*(2*np.pi*cv.speed[:,None]/a.n)
fields={};metrics={};refs=[]
if a.shape=='circle':
    order=np.arange(50);arg=k*r;multi=np.ones(50);multi[1:]=2*(-1.)**order[1:]
    reference={pol:-4j*np.sum(multi*(-J(order,arg)/H(order,arg)))*np.exp(2j*k*(center@dirs)) for pol,J,H in [('TE',special.jvp,special.h2vp),('TM',special.jv,special.hankel2)]};refs=['analytic circle harmonic series']
else:
    patterns={'u':'u-ref-q3-d12-none-p0.5-ppw10.0-k0.0.npz','square':'square-ref-q3-d9-none-p0.5-ppw7.0-k0.0.npz'}
    pat='square-ref-q3-d8-none-p0.5-ppw5.0-k1e-05.npz' if a.offset else patterns[a.shape]
    z=np.load(a.ref_root/pat);reference={pol:z[pol] for pol in ['TE','TM']};refs=[pat]
for pol,M,rhs in [('TE',N/k,-1j*nd*phase),('TM',V,-phase)]:
    fac=linalg.lu_factor(M,check_finite=False);coef=linalg.lu_solve(fac,rhs,check_finite=False);fields[pol]=np.sum(far*coef,axis=0)
    norm=np.linalg.norm(M,1);rcond,code=linalg.lapack.zgecon(fac[0],norm)
    if code:raise ValueError(code)
    metrics[pol]={'peak_relative_error':float(np.max(abs(fields[pol]-reference[pol]))/np.max(abs(reference[pol]))),'condition_one':float(1/rcond),'largest_column_residual':float(np.max(np.linalg.norm(M@coef-rhs,axis=0)/np.linalg.norm(rhs,axis=0)))}
stem=a.out/f'{a.shape}-n{a.n}-g{a.grade}-k{a.offset}'
np.savez_compressed(str(stem)+'.npz',angles=d,geometry=cv.xy,normal=cv.normal,TE_ref=reference['TE'],TM_ref=reference['TM'],**fields)
row=dict(n=a.n,k=k,shape=a.shape,ref=refs,metrics=metrics,wall_s=time.perf_counter()-t,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
Path(str(stem)+'.json').write_text(json.dumps(row,indent=2)+'\n');print(json.dumps(row),flush=True)
