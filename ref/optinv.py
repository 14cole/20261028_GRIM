"""Independent inverse design ranks on SI, PEC-backed isotropic grids.
TE and TM use tangential E, propagation exp(-j k z). Angles in degrees.
Mode scores in dB. The grid steps are exact decimal values in inches or ohm/sq.
"""
from decimal import Decimal as D
from itertools import product
from pathlib import Path
import numpy as np,json
from scipy.optimize import minimize_scalar
C=299792458.
Z=376.730313412

def values(r):
 l,h,s=map(lambda v:D(str(v)),r)
 return [float(l+i*s) for i in range(int((h-l)//s)+1)]
def scales(tol):
 v=set(product(*[(-x,x) for x in tol]))
 for k,T in enumerate(tol):
  for t in range(-4,5):
   v.add(tuple(t*T/4 if i==k else 0. for i in range(3)))
 return np.array(sorted(v))+1
def response(x,j,p):
 # Fields propagated through layer with transfer matrix and, independently,
 # looking from each new medium into admittance after tangent transformation.
 t,a,b=np.asarray(p,dtype=float).reshape(-1,3).T[:,:,None,None]
 f=np.array(j['f'])[None,:,None]
 s=np.sin(np.deg2rad(j['angles'])); c=np.sqrt(1-s*s)
 air=1/c if j['pol']=='te' else c
 E,H=0.,1.
 v=0.
 for d,layer in reversed(list(zip(x,j['layers']))):
  if layer is None:
   H=H+Z/d*E;v=v/(1+v*Z/d)
  else:
   e=complex(*layer[:2])*a;m=complex(*layer[2:])*b
   q=np.sqrt(e*m-s*s)
   z=m/q if j['pol']=='te' else q/e
   phi=2*np.pi*f*1e9*.0254*d*t*q/C
   cs,sn=np.cos(phi),1j*np.sin(phi)
   E,H=E*cs+H*z*sn,H*cs+E*sn/z
   u=1j*np.tan(phi)
   v=z*(v+z*u)/(z+v*u)
 g=(E-air*H)/(E+air*H)
 assert np.max(abs(g-(v-air)/(v+air)))<2e-12
 return 20*np.log10(abs(g))
def both(x,j,p):
 return np.array([response(x,{**j,'pol':pol},p) for pol in (['te','tm'] if j['pol']=='both' else [j['pol']])])
def max1d(x,j):
 # Predict broad peaks, starting at all local maxima of densely sampled
 # worst performance over measured frequencies, angles and polarizations.
 tol=j['tol'][0]
 if not tol:return both(x,j,[[1,1,1]]).max()
 u=np.linspace(1-tol,1+tol,769)
 r=both(x,j,np.stack([u,u**0,u**0],-1)).max(axis=(0,2,3))
 best=r.max()
 for i in np.flatnonzero((r[1:-1]>=r[:-2])&(r[1:-1]>r[2:]))+1:
  val=minimize_scalar(lambda y:-both(x,j,[[y,1.,1.]]).max(),bounds=(u[i-1],u[i+1]),method='bounded',options={'xatol':1e-13})
  best=max(best,-val.fun)
 return best
def regular():
 base=dict(f=[4.71,8.016,10.256,17.905],angles=[0.,16.,37.,59.],target=-5.35,
           layers=[[2.9,-.14,1.05,-.06],None,[11.46,-1.88,1.72,-.234],None,[3.91,-.67,1.,0.]],
           grid=[[.031,.119,.04],[112,568,220],[.071,.123,.052],[823,823,1],[.134,.134,1]])
 out=[]
 for label,tol in [('off',[0.,0.,0.]),('t',[.147,0.,0.]),('joint',[.071,.094,.05])]:
  for pol in ('te','tm','both'):
   j=dict(base,name=label+'-'+pol,pol=pol,tol=tol)
   j['records']=[]
   sc=scales(tol)
   for x in product(*map(values,j['grid'])):
    y=both(x,j,sc)
    mean=y.mean(axis=(0,2,3))
    row=dict(x=x,worst=mean.max(),average=mean.mean(),nom=both(x,j,[[1,1,1]]).mean(),peak_fixed=y.max()-base['target'])
    if label!='joint':row['peak']=max1d(x,j)-j['target']
    j['records'].append(row)
   j['nsc']=len(sc)
   out.append(j)
 return out
def pole_grid():
 # Single air-to-dielectric PEC line with ideal front sheet, TE/TM at normal.
 # Thickness steps from 1/4 to 17/4 wavelengths in the layer. At the upper
 # thickness all 9 seed phases coincide modulo pi, but many shorts are inside.
 f=9.683
 n=1.6
 d=C/(f*1e9*.0254*4*n)
 j=dict(name='cap',f=[f],angles=[0.],pol='te',layers=[None,[n*n,0.,1.,0.]],tol=[8/17,0.,0.],target=-4.5,
        grid=[[210,410,1],[d,17*d+1e-11,16*d]],records=[])
 for x in product(*map(values,j['grid'])):
  R,d1=x
  G=Z/R
  P=np.pi/2*d1/d
  X=n/np.tan(P*scales(j['tol'])[:,0])
  r=10*np.log10(((1-G)**2+X**2)/((1+G)**2+X**2))
  y=both(x,j,scales(j['tol'])).ravel()
  assert np.max(abs(y-r))<1.e-8
  hi=(0. if d1>2*d else r.max())-j['target']
  j['records'].append(dict(x=x,peak_fixed=r.max()-j['target'],peak=hi))
 assert max(r['peak_fixed'] for r in j['records'] if r['x'][1]>2*d)<min(r['peak_fixed'] for r in j['records'] if r['x'][1]<2*d)
 return j
if __name__=='__main__':
 cases=regular()+[pole_grid()]
 for j in cases:
  for z in ('worst','average','peak_fixed','peak'):
   if z in j['records'][0]:
    r=min(j['records'],key=lambda r:r[z])
    print(j['name'],z,r['x'],r[z])
 Path('cases/optinv.json').write_text(json.dumps(cases,indent=1))
