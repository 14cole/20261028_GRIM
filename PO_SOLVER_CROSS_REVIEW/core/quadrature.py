from cyclic import *
import cyclic
for f,n in [(1,2),(3,3)]:
 if f==3:
  cyclic.q3,cyclic.q7=cyclic.q7,quad(4)
  # Also raise the plane-wave RHS to sixteen points in this cyclic check.
  cyclic.quad=lambda a:quad(12)
  y=cyclic.cyclic('four',n,f)
  np.save('ref_four_3_3q.npy',y)
 else:y=np.load('ref_four_1_2q.npy')
 a=np.load('ref_four_%s_%s.npy'%(f,n))
 print(f,n,'change co-pols',np.percentile(abs((level(y)-level(a))[...,:2]),[50,90,100]),'complex m',abs(y-a).max(),flush=True)
