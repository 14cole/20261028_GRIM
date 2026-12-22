# where basis time goes: per level, summed worker time, cluster count, skeleton and candidate sizes
import sys,run,time,collections
from ghost_backend.compressed import nested as N
o=N.Basis.make;T=collections.defaultdict(lambda:[0,0.,0,0,1e99,0]);t0=time.time()
def mk(self,c):
    a=time.time();r=o(self,c);b=time.time();q=T[int(self.tree.level[c])];q[0]+=1;q[1]+=b-a;q[2]=max(q[2],b-a);q[3]=max(q[3],int(self.tree.stop[c]-self.tree.start[c]));q[4]=min(q[4],a);q[5]=max(q[5],b);return r
N.Basis.make=mk
F,m,w=run.call(sys.argv[1],float(sys.argv[2]),'automatic',4,float(sys.argv[3]))
print(sys.argv[1:],'wall %.1f'%w)
for l,q in sorted(T.items()):print(' level',l,'clusters',q[0],'work %.2f s'%q[1],'longest %.2f'%q[2],'size',q[3],'elapsed %.2f'%(q[5]-q[4]))
