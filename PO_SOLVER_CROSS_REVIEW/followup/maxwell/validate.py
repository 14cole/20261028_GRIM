from metrics import *
import hashlib
def read(p):
 with open(p+'.csv') as f:return list(csv.DictReader(f))
def check():
 for nm in ['r_1_48_both.npz','r_1_30_e.npz','r_3_30_fine.npz','r_3_48+35_e.npz']:
  data=np.load(nm)
  assert np.isfinite(data['amp']).all()
 d=np.load('four_1_1_dense.npz')['amp'];z=np.load('four_1_1_both.npz')['amp']
 print('Dense vs cyclic',np.max(abs(d-z),axis=(1,2,3)))
 assert abs(d-z).max()<1e-10
 assert abs(load('r_1_48_both.npz')[-1]-load('r_1_48_e.npz')[-1]).max()<1e-10
 assert abs(load('r_1_30_both.npz')[-1]-load('r_1_30_e.npz')[-1]).max()<1e-10
 for m,w in [('all','PO'),('hyb','hybrid')]:
  x=np.load('water_'+w+'.grim')['rcs_complex'][A,0,0]
  assert abs(po('rocket',1,m)[:,0]-x).max()<1e-10
 for n in [1,2]:
  x=load(f'family{n}_0.npy')
  for j in [1,2] if n==1 else [1]:
   assert np.max(abs(x-load(f'family{n}_{j}.npy')))<1e-10
  for j,k in enumerate(['four','fore','aft','cup','combined']):
   y=ref(k,1 if n==1 else 3,n)
   if y is not None:assert np.max(abs(x[j]-y))<1e-10
 for file in ['levels','waterline']:
  t=read(file)
  for r in t:
   assert abs(float(r['result_dBsm'])-float(r['reference_dBsm'])-float(r['error_dB']))<1e-8
   assert (abs(float(r['error_dB']))>3)==bool(int(r['over3']))
   assert (float(r['residual_dB'])<=.5)==bool(int(r['screened']))
  with open(file+'_over3.csv','w') as f:
   w=csv.DictWriter(f,fieldnames=t[0].keys());w.writeheader();w.writerows(r for r in t if int(r['over3']))
  print(file,len(t))
  if file=='levels':
   for s in read('summary'):
    subset=[r for r in t if r['model']==s['model'] and r['method']==s['method'] and r['GHz']==s['GHz'] and r['pol']!='VH' and int(r['screened'])]
    assert len(subset)==int(s['stable_co'])
    assert sum(int(r['over3']) for r in subset)==int(s['misses_co'])
  else:
   assert len(t)==2160
   for s in read('waterline_summary'):
    subset=[r for r in t if r['method']==s['method'] and (r['pol']==s['pol'] or (s['pol']=='copol' and r['pol']!='VH')) and int(r['screened'])]
    assert len(subset)==int(s['stable']) and sum(int(r['over3']) for r in subset)==int(s['misses'])
 for s in read('cavity_summary'):
  rows=[r for r in read('cavity') if r['mode']==s['mode'] and r['GHz']==s['GHz'] and r['pol']!='VH' and int(r['stable'])]
  assert len(rows)==int(s['stable'])
  assert sum(int(r['over3']) for r in rows)==int(s['misses'])
  assert sum(int(r['reverse_when_ref_gt3']) for r in rows)==int(s['wrong_sign'])
 assert len(read('cavity'))==1296 and len(read('agreement'))==1512
 assert len(read('spheres'))==972 and len(read('resonance'))==2016
 assert len(read('family_levels'))==3240
 for name in ['five_alt','five_alt_coarse']:
  for z in read(name+'_summary'):
   q=[r for r in read(name) if int(r['stable']) and r['target']==z['target'] and r['pol']!='VH']
   assert len(q)==int(z['kept_co'])
   assert sum(abs(float(r[z['mode']+'_error']))>3 for r in q)==int(z['misses'])
 for sheet,cols in [('agreement',['PO_error','hybrid_error']),('family_levels',['delta_dB']),('cavity',['error']),('five_alt',['PO_error','hybrid_error']),('spheres',['delta_dB']),('resonance',['error_dB'])]:
  t=read(sheet)
  with open(sheet+'_over3.csv','w') as f:
   w=csv.DictWriter(f,fieldnames=t[0].keys());w.writeheader();w.writerows(r for r in t if any(abs(float(r[key]))>3 for key in cols))
 for r in read('agreement'):
  for m in ('PO','hybrid'):
   assert abs(float(r[m+'_B'])-float(r[m+'_A'])-float(r[m+'_change']))<1e-8
   assert abs(float(r[m+'_change'])-float(r['ref_change'])-float(r[m+'_error']))<1e-8
 print('Verified grids, per-look arithmetic, sample counts, thresholds and field controls.')
if __name__=='__main__':check()
