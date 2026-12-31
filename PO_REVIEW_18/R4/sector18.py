"""Physical location checks and contributions to the weight-one response."""
import numpy as np
import pandas as pd
from settings import GHZ, SPACES, TESTS, ZONES

def inside(z):
    # The first 79 sites are inside the unperforated core cylinder or taper
    # or ogive. Check radial margins to the ideal meridian analytically.
    x,y,h=z['loc'][:79].T
    r=.1016
    rho=(r*r+.6096**2)/(2*r)
    nose=np.maximum(h-1.8288,0)
    radius=np.minimum(r*(2+h/.254)/3,r-nose**2/(rho+np.sqrt(rho**2-nose**2)))
    margin=radius-np.hypot(x,y)
    assert h.min()>0 and h.max()<2.4384 and margin.min()>.005
    # Fin sites are outside the hull radius. Cast two generic rays going
    # strictly outward in radius. Only actual band triangles can be hit.
    t=z['t']
    a=t[:,0]
    e=t[:,1]-a
    f=t[:,2]-a
    n=np.cross(e,f)
    area2=np.sum(n*n,axis=1)
    assert (area2>0).all()
    dot=lambda w,q:np.sum(w*q,axis=1)
    out=[]
    for j,p in enumerate(z['loc'][79:]):
        assert np.linalg.norm(p[:2])>r
        v=p-a
        for d in ([.22,.859,.1281],[.67,-.933,.0382]):
            assert np.dot(p[:2],d[:2])>0
            speed=n@d
            s=np.divide(-dot(n,v),speed,out=np.zeros_like(speed),where=abs(speed)>1.e-18)
            h=v+s[:,None]*d
            u=dot(n,np.cross(h,f))/area2
            w=dot(n,np.cross(e,h))/area2
            hit=(s>0)&(u>=0)&(w>=0)&(u+w<=1)
            assert hit.sum()%2==1 and np.min(np.minimum.reduce([u,w,1-u-w])[hit])>1.e-9
        # Nearest distance by projection on the face or any of its edges.
        u=dot(n,np.cross(v,f))/area2
        w=dot(n,np.cross(e,v))/area2
        dist2=np.where((u>=0)&(w>=0)&(u+w<=1),dot(v,n)**2/area2,np.inf)
        for i in range(3):
            edge=t[:,(i+1)%3]-t[:,i]
            b=p-t[:,i]
            b-=np.clip(dot(b,edge)/dot(edge,edge),0,1)[:,None]*edge
            dist2=np.minimum(dist2,dot(b,b))
        out.append(np.sqrt(dist2.min()))
    assert min(out)>.002
    return 1000*margin.min(),1000*min(out[:3]),1000*min(out[3:])

def audit(z,case,tag):
    rows=[]
    core,inboard,tip=inside(z)
    for k in SPACES:
        diff=z[k+'_fields'][1]-z[k+'_fields'][0]
        total=z[k+'_amp'][1]-z[k+'_amp'][0]
        assert list(TESTS)[:2]==['plain','W1']
        np.testing.assert_allclose(total,diff.sum(0),atol=1.e-12,rtol=1.e-10)
        size=np.linalg.norm(total)
        assert size>0
        weights=np.real(diff@total.conj())/size**2
        np.testing.assert_allclose(weights.sum(),1.,atol=1.e-10,rtol=0)
        for j in range(4):
            r=dict(case=case,tag=tag,GHz=GHZ[tag],method=k,sector=j,core_radial_mm=core,
                   inboard_gap_mm=inboard,tipward_gap_mm=tip,
                   component_norm=np.linalg.norm(diff[j])/size,
                   aligned=weights[j],other_norm=np.linalg.norm(total-diff[j])/size,
                   total_rms_m=size/np.sqrt(108))
            for zone,(p,q) in dict(ZONES,fin=(79,85)).items():
                energy=z[k+'_energy'][:2,:,p:q].mean((2,3))
                for i,label in enumerate(['plain','W1']):
                    r[label+'_'+zone]=np.sqrt(energy[i,j])
                    r[label+'_'+zone+'_share']=energy[i,j]/energy[i].sum()
            rows.append(r)
    return pd.DataFrame(rows)
