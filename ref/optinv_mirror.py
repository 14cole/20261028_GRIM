"""A 5% alternative to the wide-tolerance cap witness. No metals inside.
Interval proof of a pole in one family, absence of poles in the other.
"""
from optinv import *
from mpmath import iv
iv.dps=36
I=iv.mpf
f=32.87
s=.96875
E=[(1.2*i)**2 for i in [1.,3.5]*3]
ds=[C/(4*f*1e9*.0254*s*np.sqrt(e)) for e in E]
d=ds[-1]
grid=[[360.,380.,.1]]+[[l,l,1] for l in ds[:-1]]+[[.75*d,d+1.e-12,.25*d]]
j=dict(name='mirror',f=[f],angles=[0.],pol='te',layers=[None]+[[e,0.,1.,0.] for e in E],tol=[.05,0.,0.],target=-15.,grid=grid,records=[])
def im_voltage(x,t):
 u,v=I(0),I(1)
 for depth,e in reversed(list(zip(x[1:],E))):
  q=iv.sqrt(e)
  a=2*iv.pi*I(f)*10**9*I('.0254')*I(depth)*q*t/C
  u,v=u*iv.cos(a)+v*iv.sin(a)/q,v*iv.cos(a)-u*iv.sin(a)*q
 return u
def no_short(x):
 todo=[(I('.9499999999').a,I('1.0500000001').b)]
 n=0
 while todo:
  l,h=todo.pop()
  n+=1
  p=im_voltage(x,I([l,h]))
  if p.a<=0<=p.b:
   assert n<5000
   m=((l+h)/2).a
   todo.extend([(l,m),(m,h)])
 return n
for idx,x in enumerate(product(*map(values,grid))):
 r=both(x,j,scales(j['tol'])).ravel()
 peak=0. if idx%2 else float(r.max())
 if idx==0:
  j['pole_free_parts']=no_short(x)
  # A common scaling of lossless nondispersive layer lengths is a frequency
  # scaling. Foster monotonicity of susceptance makes endpoints sufficient
  # on the proved pole-free interval. A sheet adds constant conductance.
  u=np.linspace(.95,1.05,30001)
  vals=both(x,j,np.stack([u,u**0,u**0],-1))
  assert abs(float(vals.max())-peak)<1.e-9
 if idx==1:
  assert im_voltage(x,I(s-1.e-9))*im_voltage(x,I(s+1.e-9))<0
 j['records'].append(dict(x=x,peak_fixed=r.max()-j['target'],peak=peak-j['target']))
a,b=j['records'][::2],j['records'][1::2]
print('total thickness',sum(ds),'pole-free boxes',j['pole_free_parts'],'thick seed spread',min(r['peak_fixed'] for r in b),max(r['peak_fixed'] for r in b),'best thin',min(a,key=lambda r:r['peak']))
assert max(r['peak_fixed'] for r in b)<min(r['peak_fixed'] for r in a)
Path('cases/optinv_mirror.json').write_text(json.dumps(j,indent=1))
