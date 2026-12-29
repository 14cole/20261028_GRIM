"""Optional cross-check against the previous pinned investigation's recorded fields.
Run from this folder, passing the earlier investigation's core directory. The
output here can be used on its own. This does not run the mask prototype.
"""
from pathlib import Path
import csv,sys
src=Path(sys.argv[1])
def read(name):
 with open(src/(name+'.csv')) as f:return list(csv.DictReader(f))
def key(r):return tuple(r[t] for t in ['model','GHz','az','el','pol'])
ref={key(r):r for r in read('absolute') if r['mode']=='all'}
modes=read('modes')
with open('prior.csv','w') as out:
 w=csv.writer(out)
 w.writerow('case GHz az el pol ref_dBsm ref_depth_dB single_dBsm grouped_dBsm single_minus_ref_dB grouped_minus_ref_dB grouped_minus_single_dB change_dB stable single_over3 grouped_over3'.split())
 for name in ['four','wing','cup']:
  for f in ['1','3']:
   count=0;one=two=0;peak=0.
   for r in modes:
    if r['model']!=name or r['GHz']!=f:continue
    info=ref[key(r)];p=float(info['ref_dBsm'])
    s,t=float(r['single_frequency']),float(r['all'])
    assert abs(s-float(info['test_dBsm']))<1e-8
    w.writerow([*key(r),p,info['below_ref_peak'],s,t,s-p,t-p,t-s,info['refinement_change'],info['stable'],int(abs(s-p)>3),int(abs(t-p)>3)])
    if int(info['stable']) and r['pol']!='VH':
     count+=1;one+=int(abs(s-p)>3);two+=int(abs(t-p)>3);peak=max(peak,abs(s-t))
   print(name,f,count,one,two,peak)
