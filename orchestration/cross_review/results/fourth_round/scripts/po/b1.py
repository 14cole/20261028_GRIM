from lib import *
asp=np.arange(0,31,1.); t0=time.time(); a=lambda *v:[tuple(p) for p in arc(*v)]
for h,r in ((.0625,.03),(.125,.0625)):
    nose=ogive(4,24); R2=4+h
    # forward facing step at z=-50: rim rounded, foot sharp
    base=nose+[(4,-96),(0,-96)]
    sharp=nose+[(4,-50),(R2,-50),(R2,-96),(0,-96)]
    rnd=nose+[(4,-50)]+a(R2-r,-50-r,r,90,-90,6)+[(R2,-96),(0,-96)]
    if h==.0625: comparebor('no step',base,(1.5,3,6),asp,48,((0,3),(3,10),(10,30)))
    comparebor(f'step {h} in, sharp',sharp,(1.5,3,6),asp,48,((0,3),(3,10),(10,30)))
    comparebor(f'step {h} in, rounded {r}',rnd,(1.5,3,6),asp,48,((0,3),(3,10),(10,30)))
print(f'{time.time()-t0:.0f} s')
