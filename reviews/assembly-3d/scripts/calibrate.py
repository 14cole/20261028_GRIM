from mom import *
from sphere import backscatter
from solid import subdivide
from scipy.spatial import ConvexHull
def ball(n):
 g=(1+np.sqrt(5))/2
 V=np.array([np.roll([0.,a,b*g],i) for a in [-1,1] for b in [-1,1] for i in range(3)])
 V/=np.linalg.norm(V,axis=1)[:,None]
 F=ConvexHull(V).simplices.copy();a,b,c=V[F].transpose(1,0,2)
 flip=(np.cross(b-a,c-a)*a).sum(1)<0;F[flip]=F[flip,::-1]
 for _ in range(n):
  V,F=subdivide(V,F);V/=np.linalg.norm(V,axis=1)[:,None]
 return V,F
if __name__=='__main__':
 for k in [1.,.4,1.3]:
  for n in [1,2,3]:
   V,F=ball(n)
   s=solve([(V,F)],k,[0,17,63],[0,10,23],qual=1)[0]
   ref=backscatter(k,1.)
   print('ka',k,'faces',len(F),'firstVV',s[0,0,0],'mie',ref,'max rel',abs(s[:,:,:2]/ref-1).max(),'dB',abs(20*np.log10(abs(s[:,:,:2]/ref))).max(),'cross max',abs(s[:,:,2]).max(),flush=True)
