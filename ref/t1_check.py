"""Independent radial IVP, no special functions inside material. Derivatives w.r.t. k0*r."""
import numpy as np
from scipy.integrate import solve_ivp
import t1 as a
def via_ode(m,r,p,n):
 t,e,u=m
 h=len(n)
 def d(x,y):
  v,w=y[:h],y[h:]
  return np.r_[w,-w/x-(e*u-(n/x)**2)*v]
 start=np.repeat(np.array([0j,1j] if p=='E' else [1j,0j]),h)
 sol=solve_ivp(d,(2*np.pi*(r-t),2*np.pi*r),start,method='DOP853',rtol=1.e-11,atol=1.e-13)
 assert sol.success
 return sol.y[:h,-1],sol.y[h:,-1]/(e if p=='H' else u)
a.radial=via_ode
print('max dB change, IVP',max(abs(row['layer']-a.width(a.media[row['name']],row['r'],row['p'])) for row in a.json.load(open('cases/t1.json'))['cyl']))
