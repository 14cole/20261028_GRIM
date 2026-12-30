"""Slotted rail on a ringed axisymmetric test body. Dimensions before export in mm."""
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_5/R5'))
from slot import independent, slot, m, np, radar_frame_basis, origin, checks, db
import replay, selected

AZ=np.arange(0.,360.,5.)

def tube(n,r,flip):
    faces=[]
    a=(np.arange(n)-.5)*2*np.pi/n
    radial=np.column_stack([np.sin(a),np.zeros(n),np.cos(a)])/np.cos(np.pi/n)
    profile=[(-350,r),(-300,r),(-300,r+5),(-250,r+5),(-250,r),(160,r),(160,r+3),
             (210,r+3),(210,r),(300,r),(450,0)]
    rings=np.array([R*radial+[0,y,0] for y,R in profile])
    for k in range(n):
        col=[k,(k+1)%n]
        faces.append(np.array([[0,profile[0][0],0],*rings[0,col[::-1]]]))
        for j in range(len(profile)-1):
            q=np.vstack([rings[j,col],rings[j+1,col[::-1]]])
            if j==len(profile)-2:faces.append(q[:3])
            else:faces.extend(q[[[0,1,2],[0,2,3]]] if not flip else q[[[1,2,3],[1,3,0]]])
    return np.array(faces)

def pod(n=24,r=48,w=120,span=25,half=1,h=6,flip=False,lid=True):
    b=w/2
    assert r*np.tan(np.pi/n)>4
    rails=[([-4,-b,r],[4,b,r+10]),
      ([-6,-b,r+10],[span+2,b,r+13]),
      ([-4,-b,r+13],[4,b,r+25]),
      ([span-1,-b,r+13],[span+1,b,r+25+h-half])]
    if lid:
        rails.extend([([span-1,-b,r+25+h+half],[span+1,b,r+25+h+10]),
          ([span-1,-b,r+25+h-half],[span+1,-b+8,r+25+h+half]),
          ([span-1,b-8,r+25+h-half],[span+1,b,r+25+h+half])])
    return np.concatenate([tube(n,r,flip)]+[checks.box(a,b,flip) for a,b in rails])*.001

def bodies():
    yield 'rail',pod(),10.
    yield 'lid_off',pod(lid=False),10.
    yield 'wide',pod(n=32,r=60,w=180,span=20,h=5.5,flip=True),10.
    yield 'narrow',pod(n=20,r=40,w=106,span=27,h=7,half=1.2),10.
    yield 'D',pod(n=28,r=54,w=147,span=22,h=6.7,half=.85),11.
    yield 'E',pod(n=26,r=51,w=136,span=24,h=6,half=.75,flip=True),9.
    yield 'F',pod(n=36,r=62,w=172,span=23,h=6.3,half=1.15),8.

def jobs():
    for name,t,f,el in replay.cuts():yield 'base',name,t,el,f,[f,7.],1
    for name,t,ff in selected.cuts():yield 'selected',name,t,9.,3.387,ff,1
    for name,t,el in bodies():yield 'rails',name,t,el,3.4,[3.4,7.],1
    for name,t,el in bodies():
        if name in ('rail','D','E','F'):yield 'auto',name,t,el,3.4,[7.,3.4],None
