"""overflow.py SPEC: does each failing low-frequency case match overflow of the unscaled Hankel value in `translate`?"""
import sys,json
path=sys.argv[1];sys.argv=['x',path,'x'];import dissect,solve,backend,fmm,numpy as np
from scipy import special
spec=json.load(open(path));log=[];real=fmm.Spectral.translate
def watch(self,t,s):
    d=np.hypot(*(t.center-s.center));z=self.k*d if self.k.imag else self.k.real*d;v=special.hankel2(t.p+s.p,z)
    log.append((abs(z),t.p+s.p,bool(np.isfinite(v)),float(np.log10(max(t.scale.min()*s.scale.min(),1e-308)))));return real(self,t,s)
fmm.Spectral.translate=watch
def go(f):
    with np.errstate(all='ignore'):op=backend.FMMOperator(f['oracle'],f['xy'],f['radius'],dict(backend.PROFILES['compact']),[],1);y=op@np.ones((op.n,1),complex)
    bad=[q for q in log if not q[2]];z=min(q[0] for q in log);print(json.dumps(dict(name=spec['name'],translations=len(log),overflowed=len(bad),smallest_argument=z,distance_in_wavelengths=z/2/np.pi,highest_order=max(q[1] for q in log),largest_overflowed_argument=max((q[0] for q in bad),default=None),product_finite=bool(np.isfinite(y).all()))))
with solve.execution_scope(dict(solve.options('fmm',1,8.,1),rhs_compression='off'),limit_blas=True):dissect.capture(solve.build(spec),spec['ghz'],'TE',1,go)
