"""Local transmission-wedge powers at the two physical PEC junctions."""
import json
from pathlib import Path
import numpy as np
from scipy.optimize import brentq,root
from fixture import paths

def angle(x,y):
    return np.arccos(np.clip(np.dot(x,y)/(np.linalg.norm(x)*np.linalg.norm(y)),-1,1))
outer=paths('junction')
bare,cap,back=[np.asarray(seg[1]) for seg in outer]
out=[]
for name,point,b,o,c in [('top',back[0],bare[-2],cap[1],back[1]),('bottom',back[1],bare[1],cap[-2],back[0])]:
    conductor=angle(b-point,c-point); shell=angle(c-point,o-point)
    air=2*np.pi-conductor-shell
    entry=dict(name=name,air_degrees=float(np.rad2deg(air)),shell_degrees=float(np.rad2deg(shell)),conductor_degrees=float(np.rad2deg(conductor)))
    for pol,coeff in [('TE',1/(2.8-.08j)),('TM',1/(1.05-.015j))]:
        def characteristic(z,a):
            x=z*air;y=z*shell
            if pol=='TE':
                return np.sin(x)*np.cos(y)+a*np.cos(x)*np.sin(y)
            return np.cos(x)*np.sin(y)+a*np.sin(x)*np.cos(y)
        xs=np.arange(.005,3.,.005)
        i=next(i for i in range(len(xs)-1) if characteristic(xs[i],coeff.real)*characteristic(xs[i+1],coeff.real)<0)
        initial=brentq(lambda x:characteristic(x,coeff.real),xs[i],xs[i+1])
        def residual(x):
            value=characteristic(complex(*x),coeff)
            return [value.real,value.imag]
        sol=root(residual,[initial,0.])
        assert sol.success and np.linalg.norm(residual(sol.x))<1e-9
        entry[pol]=sol.x.tolist()
    out.append(entry)
print(json.dumps(out,indent=2))
