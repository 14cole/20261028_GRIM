from lib import *
import pickle
asp=np.arange(0,31,1.); t0=time.time(); a=lambda *v:[tuple(p) for p in arc(*v)]; G=((0,3),(3,10),(10,30)); keep={}
nose=ogive(4,20,40)
def run(name,line,ghzs=(1.5,3)):
    keep[name]=comparebor(name,line,ghzs,asp,48,G); pickle.dump(keep,open('b2.pkl','wb')); print(f'   {time.time()-t0:.0f} s',flush=True)
base=nose+[(4,-48),(0,-48)]
run('no step',base)
for h,r in ((.0625,.03),(.125,.0625)):
    R2=4+h
    run(f'step up {h} in, sharp',nose+[(4,-30),(R2,-30),(R2,-48),(0,-48)])
    run(f'step up {h} in, rounded {r}',nose+[(4,-30)]+a(R2-r,-30-r,r,90,-90,6)+[(R2,-48),(0,-48)])
h,r=.08,.04
run('band .5x.08 rounded',nose+[(4,-30)]+a(4+h-r,-30-r,r,90,-90,6)+a(4+h-r,-30.5+r,r,0,-90,6)+[(4,-30.5),(4,-48),(0,-48)])
