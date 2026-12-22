# diagnosis only: the frozen revision with the basis and coupling stages (or every nested stage) under one BLAS thread
import sys,run
from ghost_backend.execution.thread_control import threadpool_limits
import importlib;N=importlib.import_module('ghost_backend.execution.metrics')
mode=sys.argv[4];o=N.timed_stage
def ts(name):
    d=o(name)
    def deco(fn):
        g=d(fn)
        def h(*a,**k):
            if mode=='one' and name=='nested_bases':
                with threadpool_limits(1,user_api='blas'):return g(*a,**k)
            return g(*a,**k)
        return h
    return deco
N.timed_stage=ts
F,m,w=run.call(sys.argv[1],float(sys.argv[2]),'automatic',4,float(sys.argv[3]));s=m['runtime_profile']['stage_seconds'];print(mode,sys.argv[1],'wall %.1f'%w,{k:round(v,1) for k,v in s.items() if 'nested' in k or k=='hmatrix_assembly'},flush=True)
