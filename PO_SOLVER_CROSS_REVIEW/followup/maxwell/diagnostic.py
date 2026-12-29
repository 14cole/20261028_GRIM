from metrics import *
def pairs():
 for f in [1,3]:
  old=None;tag='none'
  for n in [0,48,30,'48+35']:
   r=ref('rocket',f,n)
   if r is None:continue
   if old is not None:yield 'rocket',f,'mesh',tag,str(n),old,r
   old=r;tag=str(n)
  alt=load(f'r_{f}_0_fine.npz')
  if alt is not None:yield 'rocket',f,'quadrature','base','high',ref('rocket',f,0),alt[-1,:,:,:3]
  if f==3 and load('r_3_30_fine.npz') is not None:
   yield 'rocket',3,'quadrature','30_base','30_high',ref('rocket',f,30),load('r_3_30_fine.npz')[-1,:,:,:3]
  for n in [1,2,3]:
   x=load(f'four_{f}_{n}_both.npz')
   if x is None:continue
   yield 'four',f,'EFIE_repeat',n,n,ref('four',f,n),x[-1,:,:,:3]
   for j,lab in enumerate(['MFIE','CFIE','EFIE']):
    if n>1 and (f==1 or n==3):
     y=load(f'four_{f}_{n-1}_both.npz')
     yield 'four',f,lab,n-1,n,y[j,:,:,:3],x[j,:,:,:3]
    if j<2:yield 'four',f,lab+'_vs_EFIE',n,n,x[2,:,:,:3],x[j,:,:,:3]
 for k in ['four','cup']:
  if ref(k,5,4) is not None:yield k,5,'mesh',3,4,ref(k,5,3),ref(k,5,4)
def changes():
 with open('refinement.csv','w') as out,open('refinement_summary.csv','w') as table:
  w=csv.writer(out);s=csv.writer(table)
  w.writerow('model GHz test level_A level_B az el pol A B delta_dB depth_A depth_B complex_delta_m'.split())
  s.writerow('model GHz test level_A level_B median_abs p90_abs max_abs count_le0p5 count_gt3 largest_complex_difference_m'.split())
  for key,f,k,a,b,z,x in pairs():
   h=db(z);y=db(x);u=y-h
   v=abs(u[...,:2])
   s.writerow([key,f,k,a,b,*np.percentile(v,[50,90,100]).round(5),np.sum(v<=.5),np.sum(v>3),np.max(abs(x-z))])
   for i,j,p in np.ndindex(z.shape):
    t=i,j,p
    w.writerow([key,f,k,a,b,A[i],E[j],['VV','HH','VH'][p],h[t],y[t],u[t],h.max()-h[t],y.max()-y[t],abs(z[t]-x[t])])
def recip():
 with open('reciprocity.csv','w') as out,open('conditioning.csv','w') as table:
  w=csv.writer(out);s=csv.writer(table)
  w.writerow('case method az el VH_dBsm HV_dBsm VH_depth HV_depth HV_minus_VH_dB abs_complex_diff_m'.split())
  s.writerow('case method dof assembly_cpu cumulative_cpu worst_block_rcond current_norm max_abs_cross_diff_m'.split())
  for file in sorted(Path('.').glob('*.npz')):
   obj=np.load(file)
   if 'info' not in obj:continue
   for x,z in zip(obj['amp'],obj['info']):
    lab=['MFIE','CFIE','EFIE'][round(2*z[0])]
    s.writerow([file.stem,lab,*z[1:]])
    y=db(x)
    for i,j in np.ndindex(x.shape[:2]):
     v,h=y[i,j,2:]
     w.writerow([file.stem,lab,A[i],E[j],v,h,y.max()-v,y.max()-h,h-v,abs(x[i,j,3]-x[i,j,2])])
def controls():
 fields='kind method n levels max_abs min_abs misses max_est_cond1 worst_GHz az el pol'.split()
 with open('sphere_summary.csv','w') as file:
  w=csv.writer(file);w.writerow(fields)
  for kind in ('resonance','spheres'):
   g=list(csv.DictReader(open(kind+'.csv')))
   for m in ('MFIE','CFIE','EFIE'):
    for n in ([2] if kind=='resonance' else [1,2,3]):
     for f in (['*'] if kind=='resonance' else ['1','3','5']):
      rows=[v for v in g if v['method']==m and int(v.get('n',2))==n and (f=='*' or v['GHz']==f)]
      diff=[abs(float(v.get('delta_dB',v.get('error_dB')))) for v in rows]
      r=rows[int(np.argmax(diff))]
      w.writerow([kind,m,n,len(diff),max(diff),min(diff),np.sum(np.array(diff)>3),max(float(v.get('estimated_cond1',0)) for v in rows) or '',r['GHz'],r['az'],r['el'],r['pol']])
if __name__=='__main__':changes();recip();controls()
