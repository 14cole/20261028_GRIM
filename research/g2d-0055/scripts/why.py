# run phys.py and print every rejection the hierarchical path raises before the solver falls back
import sys,run,traceback
from ghost_backend.compressed import hmatrix as H
def spy(self,*a):
    Exception.__init__(self,*a);f=sys._getframe(1);print('REJECT',type(self).__name__,a,f.f_code.co_name,f.f_lineno,flush=True)
H.HMatrixRejected.__init__=spy
_v=H.HMatrixOperator._validate
def val(self):
    try:return _v(self)
    finally:print('GATE n %d row error %.2e scaled %.2e'%(self.n,self.sampled_row_error,self.scaled_sampled_row_error),flush=True)
H.HMatrixOperator._validate=val
exec(open('phys.py').read())
