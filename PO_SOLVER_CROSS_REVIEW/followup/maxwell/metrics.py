import numpy as np,csv
from pathlib import Path
from models import A,E
from itertools import groupby
P=np.load('prior.npz')
saved=np.load('saved.npz') if Path('saved.npz').exists() else {}
def load(name):
 if Path(name).exists():
  if name.endswith('.npz'):return np.load(name)['amp']
  return np.load(name)
def po(name,f,kind):
 key=f'rocket_{f}_{kind}' if name=='rocket' else f'po_{name}_{f}_1_{kind}'
 if key in P:return P[key]
 if key in saved:return saved[key]
 if Path(key+'.grim').exists():return np.load(key+'.grim')['rcs_complex'][:,:,0]
def ref(model,f,n):
 z=f'ref_{model}_{f}_{n}'
 if z in P:return P[z]
 if model=='rocket':
  g=load(f'r_{f}_{n}_'+('both' if f==1 and n==0 else 'e')+'.npz')
  if g is not None:return g[-1,:,:,:3]
 return load(z+'.npy')
def db(x):return 10*np.log10(4*np.pi*np.abs(x)**2+1.e-100)
def cases():
 for key,f,n,k in [('four',5,4,3),('cup',5,4,3),('rocket',1,30,48),('rocket',3,30,48)]:
  if key=='rocket' and f==3 and ref(key,f,'48+35') is not None:n,k='48+35',30
  z=ref(key,f,n);prev=ref(key,f,k)
  if z is None or prev is None:continue
  r=abs(db(prev)-db(z))
  for mode in ['all','hyb']:
   x=po(key,f,mode)
   if x is not None:yield (key,f,'PO' if mode=='all' else 'Hybrid',z,x,r)
  if key=='rocket':
   q=ref(key,f,0)
   if q is not None:yield (key,f,'Original_EFIE',z,q,r)
   if f==3 and n=='48+35':
    high=load('r_3_30_fine.npz')
    if high is not None:
     alt=high[-1,:,:,:3]
     mask=np.maximum.reduce([r,abs(db(alt)-db(z)),abs(db(alt)-db(prev))])
     for mode in ['all','hyb']:
      yield key,f,('PO' if mode=='all' else 'Hybrid')+'_quad_check',z,po(key,f,mode),mask
    both=np.maximum(r,abs(db(prev)-db(ref(key,f,48))))
    for mode in ['all','hyb']:
     x=po(key,f,mode)
     if x is not None:yield (key,f,('PO' if mode=='all' else 'Hybrid')+'_two_changes',z,x,both)
   if f==1:
    both=np.maximum(r,abs(db(prev)-db(q)))
    for mode in ['all','hyb']:
     x=po(key,f,mode)
     if x is not None:yield (key,f,('PO' if mode=='all' else 'Hybrid')+'_two_changes',z,x,both)
   if f==1 and q is not None:
    for j,m in [(0,'MFIE'),(1,'CFIE')]:
     yield key,f,m+'_original',z,load('r_1_0_both.npz')[j,:,:,:3],r
     extra=load('r_1_48_both.npz')
     if extra is not None:
      alt=extra[j,:,:,:3]
      yield key,f,m+'_48',z,alt,r
      both=np.maximum.reduce([r,abs(db(alt)-db(z)),abs(db(alt)-db(load('r_1_0_both.npz')[j,:,:,:3]))])
      for mode in ['all','hyb']:
       yield key,f,('PO' if mode=='all' else 'Hybrid')+'_'+m+'_check',alt,po(key,f,mode),both
      fine=load('r_1_30_both.npz')
      if fine is not None:
       q2=fine[j,:,:,:3]
       both=np.maximum.reduce([r,abs(db(q2)-db(z)),abs(db(q2)-db(alt))])
       yield key,f,m+'_30',z,q2,r
       for mode in ['all','hyb']:
        yield key,f,('PO' if mode=='all' else 'Hybrid')+'_'+m+'_fine_check',q2,po(key,f,mode),both
 for f,n in [(1,3),(3,4)]:
  r=ref('four',f,n)
  u=abs(db(r)-db(ref('four',f,n-1)))
  for i in (1,2,3):
   y=load(f'four_{f}_{i}_both.npz')
   if y is None:continue
   for j,m in enumerate(['MFIE','CFIE','EFIE']):
    yield 'four',f,m+'_n'+str(i),r,y[j,:,:,:3],u
   if i==3:
    prev=load(f'four_{f}_2_both.npz')
    for method in ('all','hyb'):
     x=po('four',f,method)
     label='PO' if method=='all' else 'Hybrid'
     for j,m in [(0,'MFIE'),(1,'CFIE')]:
      q=y[j,:,:,:3]
      check=np.maximum.reduce([abs(db(q)-db(r)),abs(db(q)-db(prev[j,:,:,:3])),u])
      yield 'four',f,label+'_'+m+'_check',q,x,check
def save():
 with open('levels.csv','w') as out,open('summary.csv','w') as table,open('channel.csv','w') as channels:
  w=csv.writer(out);s=csv.writer(table);c=csv.writer(channels)
  w.writerow('model GHz method az el pol reference_dBsm result_dBsm error_dB ref_depth result_depth residual_dB screened over3 complex_error_m phase_error_deg'.split())
  s.writerow('model GHz method stable_co misses_co misses_plus_residual over3_all median_abs p90_abs worst az el pol ref_dBsm result_dBsm delta_dB depth residual stable_VH misses_VH med_ref_change p90_ref_change max_ref_change'.split())
  c.writerow('model GHz method pol stable misses low high all_misses median_abs'.split())
  for name,f,mode,z,x,u in cases():
   r=db(z);y=db(x);d=y-r
   assert x.shape==z.shape==(18,4,3) and np.isfinite(d).all()
   for i,j,p in np.ndindex(d.shape):
    t=i,j,p
    w.writerow([name,f,mode,A[i],E[j],['VV','HH','VH'][p],r[t],y[t],d[t],r.max()-r[t],y.max()-y[t],u[t],int(u[t]<=.5),int(abs(d[t])>3),abs(z[t]-x[t]),np.angle(x[t]*np.conj(z[t]),deg=True)])
   v=u<=.5
   for p,h in enumerate(['VV','HH','VH']):
    D=d[:,:,p];S=v[:,:,p]
    c.writerow([name,f,mode,h,S.sum(),np.sum(abs(D[S])>3),np.sum(D[S]<-3),np.sum(D[S]>3),np.sum(abs(D)>3),np.median(abs(D[S])) if S.any() else ''])
   t=v[:,:,2].sum();tv=np.sum((abs(d[:,:,2])>3)&v[:,:,2]);v[:,:,2]=False
   if not v.any():continue
   i,j,p=at=np.unravel_index(np.argmax(np.where(v,abs(d),-1)),d.shape)
   s.writerow([name,f,mode,v.sum(),np.sum(abs(d[v])>3),np.sum(abs(d[v])>3+u[v]),np.sum(abs(d[:,:,:2])>3),*np.percentile(abs(d[v]),[50,90,100]).round(4),A[i],E[j],['VV','HH'][p],*[round(value,4) for value in (r[at],y[at],d[at],r.max()-r[at],u[at])],t,tv,*np.percentile(u[:,:,:2],[50,90,100]).round(4)])
def contrast():
 with open('cavity.csv','w') as out,open('cavity_summary.csv','w') as table:
  w=csv.writer(out);s=csv.writer(table)
  w.writerow('GHz mode az el pol A_ref B_ref A_test B_test A_depth B_depth ref_change test_change error residual_max stable over3 reverse_when_ref_gt3'.split())
  s.writerow('GHz mode stable misses above3 wrong_sign ref_lt1_test_gt3 max_abs_delta'.split())
  for f,n in [(1,3),(3,4),(5,4)]:
   if ref('cup',f,n) is None:continue
   a,b=[db(ref(k,f,n)) for k in ('four','cup')]
   a1,b1=[db(ref(k,f,n-1)) for k in ('four','cup')]
   r=b-a;u=np.maximum.reduce([abs(a-a1),abs(b-b1),abs(r-(b1-a1))]);keep=u<=.5
   for mode in ('all','hyb'):
    x,y=[db(po(k,f,mode)) for k in ('four','cup')]
    d=y-x;err=d-r
    rev=(r*d<0)&(abs(r)>3)
    for i,j,p in np.ndindex(r.shape):
     t=i,j,p
     w.writerow([f,mode,A[i],E[j],['VV','HH','VH'][p],a[t],b[t],x[t],y[t],a.max()-a[t],b.max()-b[t],r[t],d[t],err[t],u[t],int(keep[t]),int(abs(err[t])>3),int(rev[t])])
    h=keep.copy();h[:,:,2]=False
    s.writerow([f,mode,h.sum(),np.sum(abs(err[h])>3),np.sum(abs(r[h])>3),rev[h].sum(),np.sum(h&(abs(r)<1)&(abs(d)>3)),np.max(abs(err[h]))])
def families():
 with open('family_levels.csv','w') as out:
  w=csv.writer(out);w.writerow('GHz n trial kind az el pol independent_dBsm reuse_dBsm delta_dB depth complex_delta_m'.split())
  for n in [1,2]:
   for trial in [1,2]:
    x=load(f'family{n}_{trial}.npy');y=load(f'family{n}_0.npy')
    if x is None or y is None:continue
    for k,i,j,p in np.ndindex(x.shape):
     t=k,i,j,p
     w.writerow([1 if n==1 else 3,n,trial,['four','fore','aft','cup','combined'][k],A[i],E[j],['VV','HH','VH'][p],db(y[t]),db(x[t]),db(x[t])-db(y[t]),db(y[k]).max()-db(y[t]),abs(x[t]-y[t])])
if __name__=='__main__':save();contrast();families()
