"""Round 4 input builders, copied verbatim to avoid loading the old patch code."""
from testbed import *

# PO_REVIEW_4/R1/fields.py
def boxes(x,y,w,h,delta,lip,tilt,flip=True):
    left=checks.box([-x,0,h-lip],[0,w,h])
    right=checks.box([0,0,0],[y,w,h+delta],flip)
    t=np.concatenate([left,right])
    t[...,0]*=1+tilt*t[...,1]/w
    return t/1000.
LIPS={
 'pilot':(200,170,110,60,1.,0.,3.4,40.,-.003834764831839),
 'D':(172,145,123,51,.68,.12,6.7,31.,-.001),
 'E':(261,227,183,49,.43,-.25,2.3,43.,-.002),
 'F':(174,119,102,73,.37,-.2,9.3,21.,0.),
 'G':(137,98,102,54,.45,.1,4.2,50.,.002),
 'between':(200,170,110,60,.6,0.,3.4,40.,7.5-8.838834764831839),
}
def cases():
    for family in BLIND:
        for offset in OFFSETS:
            t,f,el,r,h=geometry(family,offset)
            yield family+f'{offset:+}',t,f,el,AZ,[1.11,f],1,r,h
    for bounce in (1,None):
        yield 'R8_'+str(bounce or 'auto'),checks.boxes(.008835),3.4,40.,np.arange(0.,360.,2.),[1.,3.4],bounce,8.838834764831839,8.835
    for label,(x,y,w,h,lip,tilt,f,el,offset) in LIPS.items():
        r=100*checks.m.rungs_of([checks.m.C0/(f*1e9)])[0].max()
        step=8.835 if label=='pilot' else r+offset
        t=boxes(x,y,w,h,step,lip,tilt,label not in ('pilot','between'))
        az=np.arange(0.,360.,2.) if label=='pilot' else np.arange(0.,360.,5.)
        yield label,t,f,el,az,[1.,f],1,r,step
        if label=='D':
            yield 'D_more',t,f,el,az,[1.,1.8,3.,5.5,f],1,r,step

# PO_REVIEW_4/R1/shadow.py
def wall(blocked):
    t = boxes(200,170,110,60,13.,60.,0.,False)
    if blocked:
        t = np.concatenate((t,checks.box([-.065,.01,.089],[-.04,.066,.132])))
    return t

# PO_REVIEW_4/R5/replay.py
def grids():
    for blocked in (False,True):
        for el in [28.,50.,8.]:
            yield 'blocked' if blocked else 'clear',wall(blocked),el
    for i,(low,high) in enumerate([
        ([-.092,-.008,.08],[-.061,.037,.142]),
        ([-.036,.045,.087],[-.014,.106,.107]),
        ([.033,.026,.09],[.075,.069,.13])]):
        t = np.concatenate((wall(False),checks.box(low,high,True)))
        for el in (16.,37.,61.):
            yield 'hold'+str(i),t,el
