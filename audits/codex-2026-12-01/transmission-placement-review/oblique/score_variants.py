"""Score supplementary unpublished or emitted fields against the two distinct reference methods."""
from pathlib import Path
import json,numpy as np
root=Path(__file__).resolve().parent
def load(tag):
 with np.load(root/'results'/f'{tag}.npz') as f:
  np.testing.assert_array_equal(f['angles'],np.arange(0.,360.,2.))
  return {p:f[p] for p in ('TE','TM')}
def compare(a,b):
 q={}
 for p in a:
  arr=abs(a[p]-b[p]);ix=np.argmax(arr);q[p]={'error':float(arr[ix]/np.max(abs(b[p]))),'angle':float(ix*2)}
 return q
data=[]
for n,f,g in json.loads((root/'inputs/variants.json').read_text()):
 obj=root/'results'/f'{n}-auto.json'
 if not obj.exists():continue
 m=json.loads(obj.read_text())
 row=dict(tag=n,frequency_GHz=f,published=m['published'])
 if m['published']:
  primary=n.split('_')[0]
  source=load(n+'-auto')
  row.update(panels=m['panel_count'],degree=m['polynomial_degree'],change=m['mesh_convergence']['complex_max_normalized'],
    reported_estimate=m['mesh_convergence']['estimated_published_complex_max_normalized'],residual=m['residual_norm_max'],
    vs_reference=compare(source,load(primary+'-reference')),vs_fem12=compare(source,load(primary+'-fem12')))
  row['outside_both']=max(q['error'] for q in row['vs_reference'].values())>1e-3 and max(q['error'] for q in row['vs_fem12'].values())>1e-3
 else:row['reason']=m['error']
 row['wall_s']=m['wall_s'];row['peak_MiB']=m['peak_MiB']
 data.append(row)
(root/'sensitivity.json').write_text(json.dumps(data,indent=2)+'\n')
for d in data:
 print(d['tag'],d['published'], None if not d['published'] else [round(1000*v['error'],5) for v in d['vs_reference'].values()])
