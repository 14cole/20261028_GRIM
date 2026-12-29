"""Run in refenv. Estimate the effect of retaining radius and/or tangential wavenumber."""
import sys
sys.path.insert(0,'ref')
from t1 import *
def curvature(m,r,p,n):
 a,b=radial(m,r,p,0)
 return -1j*b/a if p=='H' else 1j*a/b
def symbol(m,r,p,n):
 t,e,u=m
 q=np.sqrt(e*u-(n/(2*pi*r))**2+0j)
 return 1j*np.tan(2*pi*t*q)*(q/e if p=='H' else u/q)
def both(m,r,p,n):
 return curvature(m,r,p,n)+symbol(m,r,p,n)-planar(m)
def midpoint(m,r,p,n):
 t,e,u=m
 return curvature(m,r,p,n)+symbol(m,r-t/2,p,n)-planar(m)
if __name__=='__main__':
 import csv
 errors=[]
 with open('out/p1.csv','w') as file:
  w=csv.writer(file)
  w.writerow(['case','r/wl','axis','layer','local','curvature','symbol','both','midpoint'])
  for d in json.load(open('cases/t1.json'))['cyl']:
   m=media[d['name']]
   y=[d['local']]+[width(m,d['r'],d['p'],fn) for fn in (curvature,symbol,both,midpoint)]
   w.writerow([d['name'],d['r'],d['p'],d['layer'],*y])
   errors.append(np.abs(np.array(y)-d['layer']))
 a=np.array(errors)
 for b in [a,a[:40]]:
  print('n, >3, max, p90, fixed/broken',len(b),(b>3).sum(0),b.max(0),np.percentile(b,90,axis=0),((b[:,:1]>3)&(b<=3)).sum(0),((b[:,:1]<=3)&(b>3)).sum(0))
