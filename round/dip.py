"""Independent meridian geometry controls for the frozen cancellation."""
from cases import SPHERES,mfs,mie,A
from check import db,packet
import numpy as np
import json

x,e,m=SPHERES['dip'][:3]
def show(name,v,**kwargs):
    print(json.dumps(packet(name,v,dBsm=db(v*A*np.sqrt(4*np.pi)),**kwargs)),flush=True)

def volume_ratio(n):
    angle=np.pi*np.arange(n+1)/n
    a=np.sin(angle[:-1])
    b=np.sin(angle[1:])
    return np.sum((a*a+a*b+b*b)*(-np.diff(np.cos(angle))))/4

if __name__=='__main__':
    ref=mie(x,e,m)
    assert abs(mie(x,e,m,order=16)/ref-1)<1e-8
    show('dip',ref)
    for n in (12,24,48,96,192):
        s=volume_ratio(n)**(1/3)
        show('equal-volume',s*mie(s*x,e,m),chords=n,radius_ratio=s)
    for shape,ns in [('sphere',[12,24,36]),(12,[48,72,96,144])]:
        prev=None
        for n in ns:
            q=48+n//2
            v,res=mfs(shape,x,e,m,n=n,quad=q,offset=2.2)
            show('MFS',v,shape=shape,n=n,q=q,resid=res,step_dB=None if prev is None else db(v/prev))
            prev=v
