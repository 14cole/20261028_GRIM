"""Material Mix candidate tests. Pure slab + interface expressions. Reference environment."""
from pathlib import Path
import json
import numpy as np
from scipy.optimize import minimize_scalar
from t2 import certify
# A is the first component. x is the occupied volume fraction of A.
# The three proposals are the current recipe (0.5) and two allowed endpoints.
def responses(f,theta,pol,d,e,m,scale):
    sf=np.sin(np.deg2rad(theta))
    co=np.cos(np.deg2rad(theta))
    q=np.sqrt(e*m-sf**2)
    z=m*co/q if pol=='te' else q/(e*co)
    p=q*(2*np.pi*f*1e9/299792458*d*.0254)*scale
    g=(z-1)/(z+1)
    a=np.exp(-1j*p)
    rm=(g-a*a)/(1-g*a*a)
    ra=g*(1-a*a)/(1-g*g*a*a)
    t=(1-g*g)*a/(1-g*g*a*a)
    # Alternate solution by field transfer.
    u=1j*z*np.tan(p)
    assert np.max(np.abs(rm-(u-1)/(u+1)))<1e-12
    tt=2/(2*np.cos(p)+1j*np.sin(p)*(z+1/z))
    assert np.max(np.abs(t-tt))<1e-12
    rr=1j*np.sin(p)*(z-1/z)*tt/2
    assert np.max(np.abs(ra-rr))<1e-12
    return {k:10*np.log10(x) for k,x in dict(metal_loss_db=abs(rm)**2,air_loss_db=abs(ra)**2,insertion_loss_db=abs(t)**2,air_absorption_db=1-abs(ra)**2-abs(t)**2,metal_absorption_db=1-abs(rm)**2).items()}
def robust(a,b,d,l,tol):
    fs=[8.7]
    x=[.5,0,1]
    qs=[]
    for w in x:
        E,M=np.array(a)*w+np.array(b)*(1-w)
        def metric(s):
            return responses(fs[0],0,'te',d,E*(1-1j*l),M*(1-1j*l),s)['metal_loss_db']
        scales=np.linspace(1-tol,1+tol,4097)
        vals=metric(scales)
        i=np.argmax(vals)
        best=minimize_scalar(lambda s:-metric(s),bounds=(scales[max(0,i-1)],scales[min(i+1,4096)]),method='bounded',options=dict(xatol=1e-12)).x
        # Keep witness strictly inside the represented interval, including at endpoints.
        lo,hi=np.nextafter(1-tol,1),np.nextafter(1+tol,1)
        best=max((best,lo,hi),key=metric)
        c=dict(layers=[[d,E,M,l]],R=None,tol=[tol,0,0],GHz=fs)
        proof=certify(c,[best,1.,1.,fs[0]])
        qs.append(dict(x=w,peak=metric(best),point=best,coarse=max(vals[::512]),**proof))
    return dict(a=a,b=b,d=d,l=l,tol=tol,f=fs,results=qs)
def nominal():
    a,b=[16.,2.5],[2.4,1.2]
    fs=[7.63,9.11,11.49]
    angles=[0,23,63]
    d=.103
    l=.157
    qs=[]
    for pol in ['te','tm']:
        for w in [.5,.18,.84]:
            E,M=np.array(a)*w+np.array(b)*(1-w)
            r=responses(np.array(fs)[:,None],np.array(angles)[None,:],pol,d,E*(1-1j*l),M*(1-1j*l),1.)
            qs.append(dict(pol=pol,x=w,worst={k:float(np.min(v) if 'absorption' in k else np.max(v)) for k,v in r.items()}))
    return dict(a=a,b=b,d=d,l=l,f=fs,angles=angles,results=qs,property_target=.5,
                bounds=[[.18,.84],[.16,.82]],expect='Rank ascending by max value minus target or descending by min absorption. Exact property target equals the middle recipe. Same pool and scores for Keep 1, 2 and 3 without refinement. Every returned fraction remains in the box and sums to one.')
if __name__=='__main__':
    a=[
        ([13.45,12.57],[33.71,1.95],.959,.0115,.35),
        ([7.25,1.26],[17.49,12.32],.857,.0281,.35),
        ([1.33,3.56],[9.55,15.04],.759,.0739,.5),
        ([1.89,9.15],[11.18,9.09],.949,.0348,.35),
        ([10.51,4.69],[6.34,12.16],1.127,.0196,.35)]
    data=dict(nominal=nominal(),robust=[robust(*line) for line in a],
              expect='Keep 1 should recover the best known robust objective of the same three proposals. For each Case test worst tolerance against a requirement between the best and second best certified values. Accuracy 0.1 dB.')
    Path('cases/optmix.json').write_text(json.dumps(data,indent=1))
    for i,j in enumerate(data['robust']):
        print(i,[(a['x'],round(a['coarse'],4),round(a['peak'],4),a['boxes']) for a in j['results']])
