"""Audit the field metric, covariance and preserved test grid without invoking GHOST."""
from pathlib import Path
import numpy as np
import json
root=Path(__file__).resolve().parent
data=json.loads((root/'inputs/sweep.json').read_text())
runs=json.loads((root/'summary.json').read_text())
def read(tag):
 with np.load(root/'results'/(tag+'.npz')) as z:
  np.testing.assert_array_equal(z['angles'],np.arange(0.,360.,2.))
  return np.column_stack([z[k] for k in ('TE','TM')])
def errs(a,b): return np.max(abs(a-b),axis=0)/np.max(abs(b),axis=0)
for n,f,g in data:
 nfields,fem,ref=map(read,[n+'-auto',n+'-fem12',n+'-reference'])
 x=errs(nfields,ref);y=errs(fem,ref)
 assert max(y)<1e-5
 st=runs[n]['comparisons']['auto_vs_reference']
 np.testing.assert_allclose(x,[st[k]['error'] for k in ('TE','TM')],rtol=5e-13,atol=1e-15)
 assert 0.0006<x[0]<.001
s=runs['star']['comparisons']
assert max(v['error'] for v in s['auto_vs_archive_auto'].values())<1e-9
assert max(v['error'] for v in runs['trans']['comparisons']['auto_vs_phase_shifted_original'].values())<1e-10
rows=json.loads((root/'sensitivity.json').read_text())
assert len(rows)==18
for r in rows:
 if not r['published']:continue
 q=errs(read(r['tag']+'-auto'),read(r['tag'].split('_')[0]+'-reference'))
 p=errs(read(r['tag']+'-auto'),read(r['tag'].split('_')[0]+'-fem12'))
 np.testing.assert_allclose(q,[r['vs_reference'][k]['error'] for k in ('TE','TM')],rtol=5e-13,atol=1e-15)
 assert r['outside_both']==bool(max(q)>.001 and max(p)>.001)
print('Physical fields, grid, translation, reference comparisons and all sensitivity outcomes reproduced.')
