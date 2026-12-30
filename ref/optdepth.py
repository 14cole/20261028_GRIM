"""Reference for simultaneous, pointwise and individual PEC thickness optima."""
from pathlib import Path
import json,itertools
from decimal import Decimal
import numpy as np
def vals(x):
    a,b,h=map(lambda v:Decimal(str(v)),x)
    return [float(a+i*h) for i in range(1+int((b-a)//h))]
def score(job,d):
    f=np.array(job['GHz'])[None,None,:]
    theta=np.deg2rad(job['angle_deg'])[None,:,None]
    pol=np.array(job['pol'])[:,None,None]=='te'
    s2=np.sin(theta)**2
    za=np.where(pol,1/np.cos(theta),np.cos(theta))
    r,z=-1,0
    E,H=0,1
    k=len(d)
    # Cross-check a multiple reflection sum against field propagation.
    for layer in reversed(job['layers']):
        if 'sheet' in layer:
            G=376.730313412/layer['sheet']
            H=H+G*E
            r=(2*r-G*z*(1+r))/(2+G*z*(1+r))
            continue
        e,m=complex(*layer['eps']),complex(*layer['mu'])
        q=np.sqrt(e*m-s2)
        char=np.where(pol,m/q,q/e)
        k-=1
        x=2*np.pi*f*1e9*d[k]*.0254*q/299792458
        a=(z-char)/(z+char)
        r=(a+r)/(1+a*r)*np.exp(-2j*x)
        z=char
        u,v=np.cos(x),1j*np.sin(x)
        E,H=u*E+v*char*H,u*H+v/char*E
    a=(z-za)/(z+za)
    r=(a+r)/(1+a*r)
    assert np.max(np.abs((E-za*H)/(E+za*H)-r))<1.e-11
    return 20*np.log10(np.abs(r))
def study(job):
    nominal=job['nominal']
    axes=list(map(vals,job['ranges']))
    panels=[]
    for i in range(len(nominal)+1):
        x=axes if i==len(nominal) else [v if k==i else [nominal[k]] for k,v in enumerate(axes)]
        points=list(itertools.product(*x))
        data=np.array([score(job,d) for d in points])
        y=np.max(data,axis=(1,2,3))
        panels.append(dict(minimum=points[int(y.argmin())],maximum=points[int(y.argmax())],
           best=float(min(y)),worst=float(max(y)),passes=int((y<=job['target_dB']+1e-10).sum()),
           pointwise_best=float(np.max(data.min(axis=0))),all=[dict(d=d,peak=float(w)) for d,w in zip(points,y)],
           low=data.min(axis=0).tolist(),high=data.max(axis=0).tolist()))
    return dict(**job,panels=panels)
if __name__=='__main__':
    material=lambda e,l,m=1,h=0:dict(eps=[e,-l],mu=[m,-h])
    layers=[material(2.9,.19),dict(sheet=466),material(8.7,1.4,1.65,.35),material(1.6,.016)]
    plans=[
     dict(name='both',layers=layers,nominal=[.14,.105,.014],ranges=[[.022,.119,.019],[.026,.132,.023],[.04,.184,.044]],GHz=[7.1,8.4,9.7,11,12.3,13.6],angle_deg=[0,21,42,63],pol=['te','tm'],target_dB=-5),
     dict(name='single',layers=layers,nominal=[.14,.105,.014],ranges=[[.022,.119,.019],[.026,.132,.023],[.04,.184,.044]],GHz=[8.4,9.7,11],angle_deg=[21,42],pol=['tm'],target_dB=-10),
     dict(name='pole',layers=[material(4.8,.57,1.8,.83),material(2.33,.012)],nominal=[.024,.139],ranges=[[.028,.154,.013],[.034,.196,.023]],GHz=[8,9,10,11,12],angle_deg=[0,24,48],pol=['te','tm'],target_dB=-7),
    ]
    cases=list(map(study,plans))
    for c in cases:
        r=c['panels'][-1]
        print(c['name'],len(r['all']),r['minimum'],r['best'],r['maximum'],r['worst'],r['passes'],r['pointwise_best'])
    Path('cases/optdepth.json').write_text(json.dumps(cases,indent=1)+'\n')
