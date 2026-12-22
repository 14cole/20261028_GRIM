# resident memory against retained bytes at fixed points of the assembly
import sys,os,run
from ghost_backend.compressed import hmatrix as H
from ghost_backend.execution.memory import release_free_heap
rss=lambda:int(open('/proc/self/statm').read().split()[1])*4096>>20
T=[]
def at(tag,targets,trim=False):
    a=rss()
    if trim:release_free_heap()
    print(os.path.basename(os.environ['GHOST_ROOT']),tag,'rss',a,'trimmed' if trim else '',rss() if trim else '','retained',sum(t.bytes for t in targets)>>20,flush=True)
s=H._sample
def sample(o,t,c,**k):
    at('before sample %s'%k,t,True);r=s(o,t,c,**k);at('after sample %s'%k,t);return r
H._sample=sample
o=H._assemble
def assemble(oracle,targets,*a,**k):
    at('start',targets);r=o(oracle,targets,*a,**k);at('end',targets,True);return r
H._assemble=assemble
F,m,w=run.call(sys.argv[1],float(sys.argv[2]),'compressed',2,float(sys.argv[3]))
print('peak',m['runtime_profile']['sampled_peak_process_rss_bytes']>>20)
