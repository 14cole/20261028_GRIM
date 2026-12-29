"""Depth and sign checks. These use previously computed fields only."""
import csv,numpy as np
from mie_ref import mie
def read(name):
 with open(name+'.csv') as f:return list(csv.DictReader(f))
def run():
 with open('mie_tail.csv','w') as h:
  w=csv.writer(h);w.writerow('GHz exact_dBsm N35_to55_m N55_to80_m N55_to80_dB'.split())
  for f in sorted(set(float(r['GHz']) for t in ['spheres','resonance'] for r in read(t))):
   a,b,c=[mie(.05,f,N=i) for i in (35,55,80)]
   w.writerow([f,10*np.log10(4*np.pi*abs(b)**2),abs(b-a),abs(c-b),20*np.log10(abs(c/b))])
 with open('by_depth.csv','w') as h:
  w=csv.writer(h);w.writerow('model GHz method depth_at_most_dB kept_co misses above below median_abs p90_abs'.split())
  for name in ['levels','waterline']:
   g=read(name)
   for model,f,method in sorted(set((r.get('model','waterline'),r['GHz'],r['method']) for r in g if r['method'] in ('PO','Hybrid','PO_quad_check','Hybrid_quad_check'))):
    z=[r for r in g if (r.get('model','waterline'),r['GHz'],r['method'])==(model,f,method) and int(r['screened']) and r['pol']!='VH']
    for d in [3,10,20,30,40,60,np.inf]:
     a=np.array([float(r['error_dB']) for r in z if float(r['ref_depth'])<=d])
     if len(a):w.writerow([model,f,method,d,len(a),(abs(a)>3).sum(),(a>3).sum(),(a< -3).sum(),*np.percentile(abs(a),[50,90])])
 with open('paired_summary.csv','w') as h:
  w=csv.writer(h);w.writerow('A B GHz mode stable N_reference_gt3 wrong_sign_when_ref_gt3 magnitude_error_gt3_when_ref_gt3 misses predicted_gt3_but_ref_lt1 max_abs_error'.split())
  g=read('agreement')
  for key in sorted(set((r['A'],r['B'],r['GHz']) for r in g)):
   z=[r for r in g if (r['A'],r['B'],r['GHz'])==key and int(r['stable']) and r['pol']!='VH']
   a=np.array([float(r['ref_change']) for r in z]);mask=abs(a)>3
   for m in ['PO','hybrid']:
    b=np.array([float(r[m+'_change']) for r in z]);err=abs(b-a)
    w.writerow([*key,m,len(z),sum(mask),sum(mask&(a*b<0)),sum(mask&(err>3)),sum(err>3),sum((abs(b)>3)&(abs(a)<1)),max(err)])
if __name__=='__main__':run()
