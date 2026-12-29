from combined import *
from scipy.optimize import brentq
from scipy.special import spherical_jn
import trimesh
root=brentq(lambda x:spherical_jn(1,x)+x*spherical_jn(1,x,True),2,3)
print('first TM root',root)
r=.05;f0=.299792458*root/(2*np.pi*r)
t=trimesh.creation.icosphere(2,r).triangles
a=[0,23,85,137];e=[0,20,60]
with open('resonance.csv','w') as out:
 w=csv.writer(out);w.writerow('GHz factor method estimated_cond1 current_norm reciprocity_m az el pol ref_dBsm result_dBsm error_dB depth_dB complex_error_m'.split())
 for factor in [.94,.98,1.,*np.arange(1.004,1.027,.001),1.04,1.06]:
  f=f0*factor;reference=mie(r,f)
  y,q=system(t,f,az=a,el=e,cond=True)
  for l,label in enumerate(['MFIE','CFIE','EFIE']):
   for i,j,p in np.ndindex(len(a),len(e),2):
    z=y[l,i,j,p]
    w.writerow([f,factor,label,1/q[l,4],q[l,5],q[l,6],a[i],e[j],['VV','HH'][p],level(reference),level(z),level(z)-level(reference),0,abs(z-reference)])
  out.flush()
