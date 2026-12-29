from pathlib import Path
import numpy as np,csv
from fixture import A,E
def db(x):return 10*np.log10(4*np.pi*abs(x)**2+1e-100)
def comparison(out,summary,k,method,change,f,a,e,x,y,phase=1,old=None):
 X,Y=db(x),db(y)
 delta=Y-X
 err=abs(y-phase*x)
 previous=abs(X-db(old)) if old is not None else np.zeros_like(X)
 stable=previous<=.5
 for i,j,h,p in np.ndindex(X.shape):
  q=i,j,h,p
  out.writerow([k,method,change,f[h],a[i],e[j],['VV','HH','VH'][p],X[q],Y[q],delta[q],X.max()-X[q],Y.max()-Y[q],err[q],previous[q],int(stable[q]),int(abs(delta[q])>3)])
 for hz in [None]+list(f):
  mask=np.ones_like(X,dtype=bool) if hz is None else np.broadcast_to((np.asarray(f)==hz)[:,None],X.shape)
  sel=mask&stable
  over=sel&(abs(delta)>3)
  copol=over.copy();copol[...,2]=False
  cp=sel.copy();cp[...,2]=False
  if not cp.any():continue
  loc=np.unravel_index(np.argmax(np.where(cp,abs(delta),-1)),delta.shape);i,j,h,p=loc
  summary.writerow([k,method,change,'all' if hz is None else hz,sel.sum(),*over.sum(axis=(0,1,2)),cp.sum(),copol.sum(),np.max(err[mask]),np.max(abs(delta[sel])),np.percentile(abs(delta[cp]),90),f[h],a[i],e[j],['VV','HH','VH'][p],X[loc],Y[loc],delta[loc],X.max()-X[loc]])
def analyze():
 with open('looks.csv','w') as f1, open('summary.csv','w') as f2,open('timing.csv','w') as f3:
  out,s,tt=csv.writer(f1),csv.writer(f2),csv.writer(f3)
  out.writerow('model method test GHz az el pol A_dBsm B_dBsm B_minus_A_dB A_depth_dB B_depth_dB amp_error_m reference_change_dB stable over3'.split())
  s.writerow('model method test GHz n_screen VV_gt3 HH_gt3 VH_gt3 n_copol copol_gt3 max_complex_err_m max_dB p90_copol_dB worst_copol_GHz az el pol A_dBsm B_dBsm B_minus_A_dB A_depth_dB'.split())
  tt.writerow('model method test normalize_cpu_s setup_cpu_s field_cpu_s total_cpu_s high_water_MiB triangles_in triangles_used pieces traced tubes edges frame_choices'.split())
  for k in ['rocket','four']:
   if k=='rocket':
    a,e,f=np.array([0.,3,12,30,45,60,81,89,90,144,222,265,270,310]),[0,20,60],[1,5,10]
   else:a,e,f=A,E,[1,3]
   for method in ['raw','new','planar']:
    path=Path(k+'_'+method+'_original.npz')
    if not path.exists():continue
    base=np.load(path)['amp']
    if method!='raw':
     comparison(out,s,k,method,'baseline_shift',f,a,e,np.load(k+'_raw_original.npz')['amp'],base)
    if k=='four':
     fine=np.stack([np.load('ref_four_1_3.npy'),np.load('ref_four_3_4.npy')],axis=2)
     prev=np.stack([np.load('ref_four_1_2.npy'),np.load('ref_four_3_3.npy')],axis=2)
     for j in range(2):
      p=slice(j,j+1)
      comparison(out,s,k,method,'EFIE_'+str(f[j]),[f[j]],a,e,fine[:,:,p],base[:,:,p],old=prev[:,:,p])
    for mode in ['original','turned','moved','random','quarter','fan','compound','diagonal']:
     path=Path(k+'_'+method+'_'+mode+'.npz')
     if not path.exists():continue
     dat=np.load(path)
     tt.writerow([k,method,mode,*dat['timing'],float(dat['rss']),*dat['counts']])
     if mode!='original':comparison(out,s,k,method,mode,f,a,e,base,dat['amp'],phase=dat['phase'])
if __name__=='__main__':analyze()
def seams():
 with open('seam_summary.csv','w') as out:
  w=csv.writer(out)
  w.writerow('model method eps_deg n gt3 max_amp_diff_m max_abs_dB'.split())
  for fname in ['seam.csv','blend.csv']:
   with open(fname) as f:rows=list(csv.DictReader(f))
   for k in sorted(set((r['model'],r['method'],r['eps_deg']) for r in rows)):
    u=[r for r in rows if (r['model'],r['method'],r['eps_deg'])==k]
    w.writerow([*k,len(u),sum(abs(float(r['change_dB']))>3 for r in u),max(float(r['amp_diff_m']) for r in u),max(abs(float(r['change_dB'])) for r in u)])
if __name__=='__main__':seams()
