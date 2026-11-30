"""Independent direct boundary trace Nyström on literal chords; compare flat-panel convergence."""
import argparse,json,resource,time
import numpy as np
from scipy.linalg import lu_factor,lu_solve
from scipy.linalg.lapack import zgecon
from common import *
from quadrature import make_mesh,layers
ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('shape',choices=list(N));ap.add_argument('p',type=int);ap.add_argument('depth',type=int);ap.add_argument('q',type=int);ap.add_argument('--mult',type=int,default=1);a=ap.parse_args()
out=ROOT/'references';out.mkdir(exist_ok=True);key=f'oracle-{a.shape}-{a.p}-{a.depth}-{a.q}-m{a.mult}';t0=time.perf_counter()
vs=vertices(a.shape,a.mult); o=make_mesh(vs,a.p,a.depth); n=len(o.z); k=2*np.pi*FREQ[a.shape]*1e9/C0
S,D0=layers(o,o.z,k,a.q,o.owner,np.tile(o.t,len(o.starts)));I=np.eye(n);W=.5*I-D0;inc=np.exp(1j*k*o.z@D)
if a.shape=='circle': Sm,Dm=layers(o,o.z,k*np.sqrt(EPS*MU),a.q,o.owner,np.tile(o.t,len(o.starts)))
raw={'angles':ANG}; rec=dict(shape=a.shape,p=a.p,depth=a.depth,q=a.q,mult=a.mult,collocation_points=n,diameter_free_space_wavelengths=float(max(pdist(vs))*FREQ[a.shape]*1e9/C0))
for pol,beta in [('TE',EPS),('TM',MU)]:
    if a.shape=='circle':A=np.block([[W,k*S],[.5*I+Dm,-k*beta*Sm]]);rhs=np.vstack([inc,np.zeros_like(inc)])
    else:A=W if pol=='TE' else k*S;rhs=inc
    lu=lu_factor(A); rc,detail=zgecon(lu[0],np.linalg.norm(A,1)); sol=lu_solve(lu,rhs)
    resid=np.max(np.linalg.norm(A@sol-rhs,axis=0)/np.linalg.norm(rhs,axis=0));assert detail==0 and rc>1e-10 and resid<3e-11
    if a.shape=='circle':u=sol[:n]; dn=k*sol[n:]
    elif pol=='TE':u=sol; dn=np.zeros_like(sol)
    else:u=np.zeros_like(sol);dn=k*sol
    raw[pol]=np.sum(o.weights[:,None]*inc*(dn-1j*k*(o.normal@D)*u),axis=0)
    rec[pol]={'condition_1':1./rc,'residual':float(resid)}
    if a.shape=='circle':raw['smooth_'+pol]=exact(pol);np.testing.assert_allclose(exact(pol,34),exact(pol),atol=1e-13,rtol=1e-13);rec[pol]['faceting']=error(raw[pol],raw['smooth_'+pol])
rec.update(wall_s=time.perf_counter()-t0,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
(out/(key+'.json')).write_text(json.dumps(rec,indent=2)+'\n');np.savez_compressed(out/(key+'.npz'),**raw);(out/(key+'.geo')).write_text(geometry(a.shape,0,a.mult));print(key,round(rec['wall_s'],2),flush=True)
