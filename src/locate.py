"""Discover isolated bistatic zeros from a dense uniform grid. All metrics use new direct observations."""
import os,sys,json
from pathlib import Path
import numpy as np
from scipy.optimize import root
import model
from scenes import spec
def points(a):
    n=len(a)
    step=360/n
    # Integers in FFT order. Both axes are periodic.
    k=np.fft.fftfreq(n)*n*(1j*2*np.pi/360)
    c=np.fft.fft2(a)/n**2
    def value(x):
        return np.exp(x[0]*k)@c@np.exp(x[1]*k)
    def fun(x):
        v=value(x)
        return v.real,v.imag
    def derivative(x):
        u=np.exp(x[0]*k);v=np.exp(x[1]*k)
        z=np.array([(u*k)@c@v,u@c@(v*k)])
        return np.array([z.real,z.imag])
    # Winding number of the four corner field phases.
    h=np.roll(a,-1,0);v=np.roll(a,-1,1);d=np.roll(h,-1,1)
    w=sum(np.angle(y*x.conj()) for x,y in [(a,h),(h,d),(d,v),(v,a)])
    out=[]
    for i,j in zip(*np.where(abs(w)>np.pi)):
        x0=(np.array([i,j])+.5)*step
        result=root(fun,x0,jac=derivative,tol=1e-12)
        x=result.x
        if max(abs(x-x0))>step or abs(value(x))>1e-11*abs(a).max():continue
        if abs(x[0]-x[1])<12 or min(x)<4 or max(x)>356:continue
        J=derivative(x)
        peak=abs(np.exp(k*x[0])@c@np.exp(np.outer(k,np.arange(360)))).max()
        speed=np.linalg.norm(J[:,1])/peak
        out.append(dict(inc=x[0],obs=x[1],speed=speed,score=abs(np.linalg.det(J))/peak**2))
    return out

def get(name):
    if name.startswith('circle'):
        p=int(name[-1]=='H')
        return dict(roots=[dict(inc=0.,obs=[27.311329272204684,33.97359603442939][p],speed=.01,pol=p)],analytic=True)
    grid=np.arange(0.,360.,3.)
    a,report=model.run(name,'dense',grid,grid)
    assert report['gate']
    rec=abs(a-a.transpose(1,0,2)).max(axis=(0,1))/abs(a).max(axis=(0,1))
    roots=[]
    for p in range(2):
        choices=sorted(points(a[:,:,p]),key=lambda z:-z['score'])
        for z in choices:
            if all(abs(z['inc']-r['inc'])>5 for r in roots):
                roots.append(dict(z,pol=p,available=len(choices)))
                break
    return dict(roots=roots,analytic=False,reciprocity=rec.tolist(),survey=report)
if __name__=='__main__':
    name=sys.argv[1]
    record=get(name)
    print(name,record['roots'],flush=True)
    with open('raw/'+name+'-points.json','x') as f:json.dump(record,f,indent=1)
