from pathlib import Path
import csv,numpy as np
from models import *
def db(x):return 10*np.log10(4*np.pi*np.abs(x)**2+1e-100)
def ref(kind,f,n):return np.load('ref_%s_%s_%s.npy'%(kind,f,n))
def po(kind,f,mode,n=1):
 file=Path('po_%s_%s_%s_%s.grim'%(kind,f,n,mode))
 if not file.exists():return
 with np.load(file) as g:
  return g['rcs_complex'][:,:,0]
def cases():
 for f in [1,3]:
  for k in variants:
   if not Path(f'ref_{k}_{f}_2.npy').exists():continue
   n=max(j for j in [2,3,4,5] if Path(f"ref_{k}_{f}_{j}.npy").exists())
   if Path(f'ref_{k}_{f}_{n-1}.npy').exists():yield k,f,n
def each():
 for k,f,n in cases():
  refdata=ref(k,f,n);r=db(refdata);p=db(ref(k,f,n-1))
  for m in [1,2,3]:
   for mode in ['all','hyb','1','2']:
    x=po(k,f,mode,m)
    if x is None:continue
    t=db(x);peak=np.max(r);peakpo=np.max(t)
    for i,j,h in np.ndindex(r.shape):
     sel=i,j,h
     delta=t[sel]-r[sel];unc=abs(r[sel]-p[sel])
     yield [k,f,n,m,mode,A[i],E[j],['VV','HH','VH'][h],p[sel],r[sel],t[sel],delta,peak-r[sel],peakpo-t[sel],unc,int(abs(delta)>3),int(unc<=.5),abs(x[sel]-refdata[sel]),np.angle(x[sel]*np.conj(refdata[sel]),deg=True)]
def summary():
 for k,f,n in cases():
  r=db(ref(k,f,n))[...,:2];p=db(ref(k,f,n-1))[...,:2]
  u=abs(r-p)
  for m in [1,2,3]:
   for mode in ['all','hyb','1','2']:
    z=po(k,f,mode,m)
    if z is None:continue
    x=db(z)[...,:2]
    d=x-r;sel=abs(d)>3
    s=u<=.5
    robust=sel & (abs(d)>3+u) & s
    i,j,h=np.unravel_index(np.argmax(np.where(s,abs(d),0)),d.shape)
    yield [k,f,n,m,mode,round(np.median(u),3),round(np.percentile(u,90),3),s.sum(),np.sum(sel),np.sum(sel&s),robust.sum(),round(np.median(abs(d[s])),2),round(np.percentile(abs(d[s]),90),2),A[i],E[j],['VV','HH'][h],round(r[i,j,h],2),round(x[i,j,h],2),round(d[i,j,h],2)]
def difference():
 res={(k,f):n for k,f,n in cases()}
 for f in (1,3):
  for a,b in [('plain','four'),('plain','wing'),('four','wing'),('four','straight'),('four','fore'),('fore','aft'),('four','cup'),('fore','combined')]:
   n=min(res.get((k,f),0) for k in [a,b])
   if not n:continue
   for mode in ['all','hyb']:
    y=po(a,f,mode);z=po(b,f,mode)
    if y is None or z is None:continue
    C,D=[db(ref(k,f,n-1)) for k in [a,b]]
    H,J=[db(ref(k,f,n)) for k in [a,b]]
    c=D-C;r=J-H;x=db(z)-db(y)
    s=(abs(c-r)<=.5)&(abs(H-C)<=.5)&(abs(J-D)<=.5)
    for i,j,h in np.ndindex(r.shape):
     at=i,j,h
     yield [a,b,f,n,mode,A[i],E[j],['VV','HH','VH'][h],c[at],r[at],x[at],x[at]-r[at],int(s[at]),int(abs(x[at]-r[at])>3),int(x[at]*r[at]<0),H[at],J[at],db(y)[at],db(z)[at],H.max()-H[at],J.max()-J[at],abs((c-r)[at]),abs((H-C)[at]),abs((J-D)[at])]
def make():
 for file,head,fn in [('absolute','model GHz ref_n PO_n mode az el pol previous_ref_dBsm ref_dBsm test_dBsm delta_dB below_ref_peak below_test_peak refinement_change over3 stable complex_error_m phase_error_deg',each),('summary','model GHz ref_n PO_n mode ref_med_abs ref_p90_abs stable_n over3_all over3_stable over3_plus_change_stable median_stable p90_stable worst_az worst_el worst_pol ref_dBsm test_dBsm delta_dB',summary),('contrasts','A B GHz ref_n mode az el pol ref_coarse_B_minus_A ref_B_minus_A test_B_minus_A test_error stable over3 sign_mismatch ref_A ref_B test_A test_B ref_A_depth ref_B_depth change_residual A_residual B_residual',difference)]:
  with open(file+'.csv','w') as g:
   w=csv.writer(g);w.writerow(head.split());w.writerows(fn())
if __name__=='__main__':make()
