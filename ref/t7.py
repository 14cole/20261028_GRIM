"""Synthetic TEM checks. NIST TN 1355-R pp.15-19 and 50-51.
Tilt and higher-mode dip are surrogates. No claim to measured error rates.
"""
from pathlib import Path
import numpy as np,skrf as rf,json
p=Path('cases/t7');p.mkdir(exist_ok=True)
f=np.linspace(8,12,101)
k=2*np.pi*f/.299792458
e,u=4.35-.16j,1.16-.038j
n=np.sqrt(e*u)
z=np.sqrt(u/e)
a=(z-1)/(z+1)
d=.0031
def tr(d):
 h=np.exp(-1j*k*n*d)
 return a*(1-h*h)/(1-a*a*h*h),h*(1-a*a)/(1-a*a*h*h)
r,t=tr(d)
# scikit-rf conversion vs interface sum
C,S=np.cos(k*n*d),1j*np.sin(k*n*d)
mat=np.array([[C,50*z*S],[S/(50*z),C]]).transpose(2,0,1)
nt=rf.Network(frequency=rf.Frequency.from_f(f,unit='GHz'),a=mat,z0=50)
assert np.max(abs(nt.s[:,0,0]-r))<1.e-12 and np.max(abs(nt.s[:,1,0]-t))<1.e-12
def nw(tag,x,y,v=None):
 a=nt.copy()
 a.s=np.array([[x,y],[y,x if v is None else v]]).transpose(2,0,1)
 a.write_touchstone(str(p/tag),form='ri')
 name=p/(tag+'.s2p')
 name.write_text('\n'.join(l for l in name.read_text().splitlines() if not l.startswith('!'))+'\n')
nw('control',r,t)
nw('gap',r*np.exp(-2j*k*.0004),t*np.exp(-1j*k*.0004),r)
nw('calibration',r+.007,t*.99*np.exp(-.025j))
nw('dip',r*(1-.6/(1+1j*(f-10.12)/.08)),t)
nw('wedge',*np.mean([tr(d+j) for j in np.linspace(-.0004,.0004,101)],axis=0))
json.dump(dict(target=[e.real,e.imag,u.real,u.imag],d=d,gap=.0004,checks='control and deembedded gap within 1e-6. Report worst component error on the other cases. Check for warning above 10% complex relative error.'),open('cases/t7.json','w'))
