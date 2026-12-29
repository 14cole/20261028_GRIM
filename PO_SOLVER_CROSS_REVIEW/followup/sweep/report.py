"""Compare variants to one fresh field computation per frequency."""
import csv,numpy as np
from pathlib import Path
def db(x):return 10*np.log10(4*np.pi*abs(x)**2+1e-100)
def data(case,mode):
 with np.load(f'{case}_{mode}.npz') as f:return dict(f)
def rows():
 with open('timing.csv') as p:
  allrows=list(csv.DictReader(p))
 with open('looks.csv','w') as f,open('summary.csv','w') as g:
  w=csv.writer(f);z=csv.writer(g)
  w.writerow('case method az el GHz pol single_dBsm test_dBsm delta_dB single_depth_dB test_depth_dB abs_diff_m over3 single_most test_most single_left test_left'.split())
  z.writerow('case method samples over3VV over3HH over3VH max_abs_db max_abs_m identical most_diff max_abs_left_diff cpu_s wall_s speed_vs_single_cpu speed_vs_batch_cpu peak_mib mixed_paths'.split())
  for case in dict.fromkeys(r['case'] for r in allrows):
   ts={r['mode']:r for r in allrows if r['case']==case}
   if 'single' not in ts:continue
   single=data(case,'single')
   a=db(single['x'])
   for method,t in ts.items():
    q=data(case,method);b=db(q['x']);D=b-a
    for arr in ['az','el','f']:assert np.array_equal(single[arr],q[arr])
    err=abs(q['x']-single['x'])
    hits=np.sum(abs(D)>3,axis=(0,1))
    cpu=float(t['cpu_s'])
    row=[case,method,D.size,*map(int,hits),abs(D).max(),err.max(),(err==0).sum(),
         abs(q['count']-single['count']).max(),abs(q['share']-single['share']).max(),
         cpu,t['wall_s'],float(ts['single']['cpu_s'])/cpu,float(ts['batch']['cpu_s'])/cpu,t['peak_mib'],t['mixed_paths']]
    z.writerow(row)
    if method=='single':continue
    for i,j,h in np.ndindex(D.shape):
     idx=i,j,h
     az,el=divmod(i,len(q['el']))
     w.writerow([case,method,q['az'][az],q['el'][el],q['f'][j],['VV','HH','VH'][h],
        a[idx],b[idx],D[idx],a.max()-a[idx],b.max()-b[idx],err[idx],int(abs(D[idx])>3),
        single['count'][i,j],q['count'][i,j],single['share'][i,j],q['share'][i,j]])
if __name__=='__main__':rows()
