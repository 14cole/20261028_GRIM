"""Summarize capsule accuracy, wall times and repeated GHOST cache measurements."""
from pathlib import Path
import csv,json,numpy as np
def db(x):return 10*np.log10(4*np.pi*abs(x)**2+1e-100)
columns='case n n_gt3_po n_gt3_hybrid max_db_po max_db_hybrid max_db_ghost max_diff_hybrid_ghost wall_po wall_hybrid wall_find wall_ghost'.split()
with open('cases.csv','w') as w:
 rows=csv.writer(w)
 rows.writerow(columns)
 for name in ['short','coated','long']:
  v=np.load(name+'.npz')
  meta=json.loads(Path(name+'_time.json').read_text())
  truth=db(v['ref'])
  po,hy,gh=[db(v[k][...,:2]) for k in ['po','hybrid','ghost']]
  item=[name,truth.size,np.sum(abs(po-truth)>3),np.sum(abs(hy-truth)>3),abs(po-truth).max(),abs(hy-truth).max(),abs(gh-truth).max(),abs(hy-gh).max(),*[meta[k] for k in ['po_wall','hybrid_wall','find','ghost']]]
  print(*item)
  rows.writerow(item)
data=list(csv.DictReader(open('cache_repeat.csv')))
for field in ['wall_s','cpu_s']:
 vals=[np.array([float(r[field]) for r in data if r['case']==s]) for s in ['miss','hit']]
 print(field,'samples',*vals)
 x,y=map(np.median,vals)
 print('median',x,y,'speedup',x/y)
print('max difference (m)',max(float(r['max_difference_m']) for r in data))
