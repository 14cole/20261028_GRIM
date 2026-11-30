"""Independent direct boundary trace collocation and cylinder series on the same literal edges."""
import argparse,json,resource,time
import numpy as np
from scipy.linalg import lu_factor,lu_solve
from scipy.linalg.lapack import zgecon
from common import *
from quadrature import make_mesh,layers

args=argparse.ArgumentParser();args.add_argument('facets',type=int);args.add_argument('p',type=int);args.add_argument('depth',type=int);args.add_argument('q',type=int);args.add_argument('--out',type=Path,default=HERE/'references')
a=args.parse_args();a.out.mkdir(exist_ok=True,parents=True)
key=f'n{a.facets}_p{a.p}_d{a.depth}_q{a.q}'
t0=time.perf_counter()
o=make_mesh(vertices(a.facets),a.p,a.depth)
n=len(o.z)
S,D0=layers(o,o.z,K,a.q,o.owner,np.tile(o.t,len(o.starts)))
N1=K*np.sqrt(EPS*MU)
Sm,Dm=layers(o,o.z,N1,a.q,o.owner,np.tile(o.t,len(o.starts)))
inc=np.exp(1j*K*o.z@D)
I=np.eye(n); W=.5*I-D0
fields_out={'angles':ANG};rec={}
for shape in ('pec','dielectric'):
 for pol,beta in [('TE',EPS),('TM',MU)]:
    t=time.perf_counter()
    if shape=='pec':
        A=W if pol=='TE' else K*S
        rhs=inc
    else:
        A=np.block([[W,K*S],[.5*I+Dm,-K*beta*Sm]])
        rhs=np.vstack([inc,np.zeros_like(inc)])
    lu=lu_factor(A)
    rc,errcode=zgecon(lu[0],np.linalg.norm(A,1));assert errcode==0
    sol=lu_solve(lu,rhs)
    resid=np.linalg.norm(A@sol-rhs,axis=0)/np.linalg.norm(rhs,axis=0)
    assert resid.max()<2e-11 and rc>1e-10
    if shape=='pec':
        u=sol if pol=='TE' else np.zeros_like(sol)
        dn=np.zeros_like(sol) if pol=='TE' else K*sol
    else:u=sol[:n]; dn=K*sol[n:]
    bare=np.sum(o.weights[:,None]*inc*(dn-1j*K*(o.normal@D)*u),axis=0)
    assert np.isfinite(bare).all()
    label=f'{shape}_{pol}';smooth=exact(shape,pol)
    np.testing.assert_allclose(smooth,exact(shape,pol,terms=36),rtol=1e-13,atol=1e-13)
    fields_out[label]=bare;fields_out[label+'_circle']=smooth
    rec[label]={'n':len(A),'resid':resid.max(),'cond1':1./rc,'difference_to_smooth':error(bare,smooth),'stage_s':time.perf_counter()-t}
rec.update(facets=a.facets,order=a.p,depth=a.depth,quadrature=a.q,wall_s=time.perf_counter()-t0,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
(a.out/(key+'.json')).write_text(json.dumps(rec,indent=2)+'\n');np.savez_compressed(a.out/(key+'.npz'),**fields_out)
print(key,'%.2fs'%rec['wall_s'],[r['difference_to_smooth'] for r in rec.values() if isinstance(r,dict)],flush=True)
