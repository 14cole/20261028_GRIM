# every rejection, gate value and operator build for one case under Automatic
import sys,run,time
from ghost_backend.compressed import hmatrix as H
t0=time.time()
def spy(self,*a):
    Exception.__init__(self,*a);f=sys._getframe(1);print('%.0fs REJECT'%(time.time()-t0),a,f.f_code.co_name,flush=True)
H.HMatrixRejected.__init__=spy
_v=H.HMatrixOperator._validate
def val(self):
    try:return _v(self)
    finally:print('%.0fs GATE row %.2e scaled %.2e bytes %d'%(time.time()-t0,self.sampled_row_error,self.scaled_sampled_row_error,self.bytes>>20),flush=True)
H.HMatrixOperator._validate=val
F,m,w=run.call(sys.argv[1],float(sys.argv[2]),sys.argv[4] if len(sys.argv)>4 else 'automatic',2,float(sys.argv[3]))
print('wall %.0f'%w,m['linear_backend'],m['runtime_profile']['stage_seconds'],{k:v for k,v in m.items() if any(s in k for s in('fallback','retry','reject','attempt'))})
