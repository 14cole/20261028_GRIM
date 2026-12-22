# the 12,800-unknown circle: wall, error against the series, and the recorded return to sampling
import sys,time,os,run
from ghost_backend.compressed import hmatrix as H
o=H._assemble
def a(oracle,targets,*x,**k):
    t=time.time();r=o(oracle,targets,*x,**k);print('assembly %.0f s'%(time.time()-t),[t.evidence.get('far_construction') for t in targets] if hasattr(targets[0],'evidence') else '','MiB',[t.bytes>>20 for t in targets],flush=True);return r
H._assemble=a;t0=time.time()
try:exec(open('phys.py').read())
finally:print(os.path.basename(os.environ['GHOST_ROOT']),'wall %.0f s peak %d MiB'%(time.time()-t0,__import__('resource').getrusage(0).ru_maxrss>>10))
