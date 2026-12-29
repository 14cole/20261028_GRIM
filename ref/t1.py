"""Lengths in free space wavelengths. 2D width in wavelengths. e^+jwt.
Expand axial scalar field in J + a H(2). At PEC impose value zero
(Ez), radial derivative zero (Hz). At interface match value and
radial derivative divided by mu (Ez) or epsilon (Hz).
"""
import numpy as np
import scipy.special as s
import json
pi=np.pi
f=9.37
wl=299792458/(f*1e9)
media=dict(thin=(.009,2.45-.12j,1+0j), thick=(.119,2.3-.35j,1+0j),
 high=(.048,21-2.9j,1+0j),mag=(.056,4.2-.72j,2.4-1.38j),
 matched=(.13,2-1.6j,2-1.6j), invisible=(.1,1+0j,1+0j))
def planar(m):
 t,e,u=m
 return 1j*np.sqrt(u/e)*np.tan(2*pi*t*np.sqrt(e*u))
def radial(m,r,p,n):
 t,e,u=m
 q=np.sqrt(e*u)
 a,b=2*pi*q*(r-t),2*pi*q*r
 v=p=='H'
 if abs(b.imag)>4:
  A,B=s.h2vp(n,a,v*1),s.h1vp(n,a,v*1)
  return (A*s.hankel1(n,b)-B*s.hankel2(n,b),q/(e if v else u)*(A*s.h1vp(n,b)-B*s.h2vp(n,b)))
 A,B=s.yvp(n,a,v*1),s.jvp(n,a,v*1)
 return (A*s.jv(n,b)-B*s.yv(n,b),q/(e if v else u)*(A*s.jvp(n,b)-B*s.yvp(n,b)))
def width(m,r,p,mode='layer',extra=0):
 x=r*2*pi
 n=np.arange(int(np.ceil(x+14+extra)))
 if mode=='layer': a,b=radial(m,r,p,n)
 else:
  z=planar(m) if mode=='local' else mode(m,r,p,n)
  a,b=(1,1j*z) if p=='H' else (-1j*z,1)
 c=-(b*s.jv(n,x)-a*s.jvp(n,x))/(b*s.hankel2(n,x)-a*s.h2vp(n,x))
 return 10*np.log10(2/pi*abs(np.sum(c*(-1.)**n*np.where(n,2,1)))**2)
def generate():
 rows=[]
 for name,m in media.items():
  for r in (.23,.61,1.43,3.65):
   for p in 'EH':
    d=dict(name=name,r=r,p=p)
    for mode in ('local','layer'):
     y=width(m,r,p,mode)
     assert abs(width(m,r,p,mode,6)-y)<1e-6,(name,r,p,mode,y)
     d[mode]=float(y)
    if name=='invisible':
     assert abs(width((0,1,1),r-m[0],p,'local')-d['layer'])<1e-6
    rows.append(d)
 return dict(fGHz=f,lambda_m=wl,medium={k:[t,[e.real,e.imag],[u.real,u.imag],[planar(m).real,planar(m).imag]] for k,m in media.items() for t,e,u in [m]},cyl=rows,
 shapes={'strip':'3.4 by .46 rounded rectangle','foil':'NACA 0020 chord 4.4','fins':'four rounded fins about .72 radius hub'},
 angles_deg=list(range(360)),expected='cyl entries in dB relative to one wavelength, monostatic, independent of angle. Other shapes: test 3 dB hypothesis pointwise vs explicit layer after refinement, reciprocity/mirror check for symmetric geometry. Reject inconclusive near nulls. Gamma tolerance 1e-6.')
if __name__=='__main__':
 data=generate()
 json.dump(data,open('cases/t1.json','w'),indent=1)
 print(sorted([(abs(d['local']-d['layer']),d) for d in data['cyl']],key=lambda v:v[0])[-3:])
