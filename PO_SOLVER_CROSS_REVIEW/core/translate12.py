from start import *
def calc(t,a,e,f,z=None,b=None,skin=None):
 L,B=radar_frame_basis(a,e,90)
 s=m.MeshShape(m.to_axis_frame(t),skin=skin)
 u=m.MeshBody(s,bounces=b)
 x=u.fields(L,f,impedance=z,workers=1)
 J=x[:,:,[0,2,2,1]].reshape(len(L),len(f),2,2)
 return np.einsum("nai,nfab,nbj->nfij",B,J,B).reshape(len(a),len(e),len(f),4)[...,[0,3,1]]
import csv
# A numerical covariance experiment, no use of a reference field from another geometry.
a=np.array([0.,3,12,30,45,60,81,89,90,144,222,265,270,310])
e=[0,20,60];f=[1,5,10]
t=read_surface_blocks(str(rocket))[0]*.0254
d=np.array([1.,2.,3.])
def centered(t):
 c=.5*(t.max(axis=(0,1))+t.min(axis=(0,1)))
 return np.round(t-c,12),c
def phase(c):
 x,y=np.meshgrid(np.radians(a),np.radians(e),indexing='ij')
 path=np.cos(y)*(c[0]*np.cos(x)+c[1]*np.sin(x))+c[2]*np.sin(y)
 return np.exp(4j*np.pi*path[:,:,None,None]*np.array(f)[:,None]/.299792458)
def test(t):
 q,c=centered(t)
 print('max perturbation',abs(t-c-q).max(),flush=True)
 return calc(q,a,e,f)*phase(c)
print('equal coordinates',np.array_equal(centered(t)[0],centered(t+d)[0]),flush=True)
x,y=calc(t,a,e,f),calc(t+d,a,e,f)
u,v=test(t),test(t+d)
with open('translate12.csv','w') as out:
 w=csv.writer(out);w.writerow('az el GHz pol orig moved orig_delta local moved_local local_delta change_from_orig orig_peak_depth local_peak_depth orig_complex_error local_complex_error'.split())
 for i,j,k,l in np.ndindex(x.shape):
  at=i,j,k,l
  p,q,r,s=[db(z[at]) for z in (x,y,u,v)]
  w.writerow([a[i],e[j],f[k],['VV','HH','VH'][l],p,q,q-p,r,s,s-r,r-p,db(x).max()-p,db(u).max()-r,abs((y-x*phase(d))[at]),abs((v-u*phase(d))[at])])
for p,q,rot in [(x,y,d),(u,v,d),(x,u,d*0)]:
 print('max err',abs(q-p*phase(rot)).max(),'over3',np.sum(abs(db(p)-db(q))>3,axis=(0,1,2)),'max dB',abs(db(p)-db(q)).max())
