from score import *
def rows():
 for k,f,n in cases():
  z=ref(k,f,n);r=db(z);p=db(ref(k,f,n-1));u=abs(r-p)
  cand={'PO':po(k,f,'all'),'Hybrid':po(k,f,'hyb')}
  if f==1 and k!='plain' and Path('ref_plain_1_3.npy').exists():
   cand['replace_base']=ref('plain',1,3)+po(k,f,'all')-po('plain',1,'all')
  if n>2 and Path(f'ref_{k}_{f}_{n-2}.npy').exists():cand['coarser_EFIE']=ref(k,f,n-2)
  for level in [1,2]:
   for b in [1,2,50]:
    path=Path(f'modes_{k}_{level}_{b}.npz')
    if path.exists():cand[f'band_n{level}_b{b}']=np.load(path)['amp'][:,:,[1,3,5,10].index(f)]
  if k=='four':
   for density in [1,2]:
    for term in ['surface','surface_edge','surface_bounce','full']:
     file=Path(f'ablate_{density}_{term}.npy')
     if file.exists():cand[f'grid{density}_{term}']=np.load(file)[:,:,[1,3].index(f)]
  for label,x in cand.items():
   if x is None:continue
   delta=db(x)-r
   for i,j,h in np.ndindex(r.shape):
    t=i,j,h
    yield [k,f,n,label,A[i],E[j],['VV','HH','VH'][h],r[t],db(x[t]),delta[t],r.max()-r[t],db(x).max()-db(x[t]),u[t],int(u[t]<=.5),int(abs(delta[t])>3),abs(z[t]-x[t]),np.angle(x[t]*np.conj(z[t]),deg=True)]
def save():
 from itertools import groupby
 with open('study.csv','w') as out,open('study_summary.csv','w') as table, open('depth.csv','w') as depth:
  w=csv.writer(out);s=csv.writer(table);d=csv.writer(depth)
  w.writerow('model GHz ref_n method az el pol ref_dBsm test_dBsm error ref_depth test_depth residual stable over3 complex_error_m phase_error_deg'.split())
  s.writerow('model GHz ref_n method stable_n over3 over3_plus_change median_abs_dB p90_abs_dB max_abs_dB median_abs_phase_deg'.split())
  d.writerow('model GHz ref_n method pol depth_from depth_to stable over3 total over3_all'.split())
  for key,group in groupby(rows(),key=lambda r:tuple(r[:4])):
   v=list(group);w.writerows(v)
   stable=[r for r in v if r[13] and r[6]!='VH']
   if not stable:continue
   s.writerow([*key,len(stable),sum(r[14] for r in stable),sum(abs(r[9])>3+r[12] for r in stable),*np.percentile([abs(r[9]) for r in stable],[50,90,100]).round(3),round(np.median([abs(r[-1]) for r in stable]),3)])
   for pol in ['VV','HH','VH','copol']:
    for lo,hi in [(0,10),(10,20),(20,30),(30,50),(50,2000)]:
     bin=[r for r in v if lo<=r[10]<hi and (r[6]==pol or (pol=='copol' and r[6]!='VH'))]
     d.writerow([*key,pol,lo,hi,sum(r[13] for r in bin),sum(r[13]*r[14] for r in bin),len(bin),sum(r[14] for r in bin)])
if __name__=='__main__':save()
