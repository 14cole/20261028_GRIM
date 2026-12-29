"""Independent checks on counts, the angular grid, field reconstruction and units."""
from score import *
from collections import Counter
def read(p):
 with open(p+'.csv') as f:return list(csv.DictReader(f))
a=read('absolute');c=read('contrasts')
assert len(a)==6048 and len(c)==5616
for g in [a,c]:
 assert all(n==216 for n in Counter((r.get('model',r.get('A')),r.get('B'),r['GHz'],r['mode']) for r in g).values())
for r in a:
 assert abs(float(r['test_dBsm'])-float(r['ref_dBsm'])-float(r['delta_dB']))<1e-8
 assert int(r['stable'])==int(float(r['refinement_change'])<=.5)
 assert int(r['over3'])==int(abs(float(r['delta_dB']))>3)
for r in c:
 assert abs((float(r['test_B'])-float(r['test_A']))-(float(r['ref_B'])-float(r['ref_A']))-float(r['test_error']))<1e-8
 assert int(r['stable'])==int(max(float(r[t]) for t in ['change_residual','A_residual','B_residual'])<=.5)
m=read('summary')
for r in m:
 subset=[t for t in a if all(t[key]==r[key] for key in ['model','GHz','mode']) and t['pol']!='VH' and int(t['stable'])]
 assert sum(int(t['over3']) for t in subset)==int(r['over3_stable'])
 assert len(subset)==int(r['stable_n'])
for r in read('contrast_summary'):
 subset=[t for t in c if all(t[key]==r[key] for key in ['A','B','GHz','mode']) and t['pol']!='VH' and int(t['stable'])]
 assert len(subset)==int(r['stable_count'])
 assert sum(int(t['over3']) for t in subset)==int(r['error_gt3'])
 assert sum(abs(float(t['ref_B_minus_A']))>3 and int(t['sign_mismatch']) for t in subset)==int(r['reverse_gt3'])
print('Absolute and paired tables checked',len(a),len(c))
for hz in ['1','3']:
 for mode in ['all','hyb']:
  q=[t for t in a if t['GHz']==hz and t['mode']==mode and t['pol']!='VH' and int(t['stable'])]
  print('co-pol pooled',hz,mode,len(q),sum(int(t['over3']) for t in q))
for r in a:
 if r['model']=='four' and r['pol']=='HH' and r['az']=='90' and r['el']=='15' and r['GHz']=='3':print('example',r['mode'],r['delta_dB'])
for tag in ['absolute','contrasts','study']:
 rows=read(tag)
 with open(tag+'_over3.csv','w') as output:
  w=csv.DictWriter(output,fieldnames=rows[0].keys());w.writeheader();w.writerows(r for r in rows if int(r['over3']))
for i in (1,2):
 s,e,b,f=[np.load('ablate_%d_%s.npy'%(i,k)) for k in ['surface','surface_edge','surface_bounce','full']]
 print('component closure complex m',i,abs(e+b-s-f).max())
 if i==1:print('agreement with mode harness',np.max(abs(f-np.load('modes_four_1_50.npz')['amp'])))
