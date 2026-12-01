import numpy as np
from pathlib import Path
import os,sys
ROOT=Path(__file__).resolve().parent
SURVEY=Path(os.environ.get('SURVEY',ROOT.parent/'claude/audits/claude-2026-11-30/survey-rebuttal')).resolve()
sys.path.insert(0,str(SURVEY))
import multi

def loop(vertices):
    a=np.array(vertices,dtype=float)*.001
    return np.vstack([a,a[0]])

def geometry(name, split=1):
    if name=='step':
        ch=[(loop([(-39,-18),(12,-21),(33,-7),(31,18),(6,22),(2,7),(-16,7),(-23,18),(-37,12)]),1,0)]
        media={1:(3.15-.16j,1.18-.055j)};freq=5.4
    elif name=='slot':
        ch=[(loop([(-29,-13),(17,-14),(18,0),(-26,0)]),-1,0),
            (loop([(-12,.55),(14,1.03),(25,12),(2,17),(-19,11)]),-1,0)]
        media={};freq=4.8
    else:raise ValueError(name)
    draws=[]
    for poly,l,r in ch:
        points=[a+(b-a)*(i/split) for a,b in zip(poly[:-1],poly[1:]) for i in range(split)]
        draws.append((np.array([*points,poly[-1]]),l,r))
    return draws,media,freq

def canonical(chain):
    out=[]
    for poly,l,r in chain:
        p=np.asarray(poly[:-1]);left=p-np.roll(p,1,axis=0);right=np.roll(p,-1,axis=0)-p
        turn=abs(left[:,0]*right[:,1]-left[:,1]*right[:,0]);dot=np.sum(left*right,axis=1)
        keep=(dot<=0)|(turn>2e-13*np.linalg.norm(left,axis=1)*np.linalg.norm(right,axis=1))
        q=p[keep];out.append((np.r_[q,q[:1]],l,r))
    return out

def uniform(ch,media,ghz,ppw):
    out=[];lam=299792458/(ghz*1e9)
    for poly,l,r in ch:
        index=max([1.0]+[abs(np.sqrt(media[v][0]*media[v][1])) for v in (l,r) if v>0])
        h=lam/(ppw*index)
        pts=[]
        for a,b in zip(poly[:-1],poly[1:]):
            n=int(np.ceil(np.linalg.norm(b-a)/h))
            pts.extend(a+(b-a)*(i/n) for i in range(n))
        out.append((np.array([*pts,poly[-1]]),l,r))
    return multi.geo(out,media,density=-1)
