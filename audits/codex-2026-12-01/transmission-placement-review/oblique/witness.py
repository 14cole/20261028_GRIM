"""Replay the first out-of-target oblique acceptance against independent archived fields."""
from pathlib import Path
import json,numpy as np
root=Path(__file__).resolve().parent
def load(path):
 with np.load(path) as a:
  np.testing.assert_array_equal(a['angles'],np.arange(0.,360.,2.))
  return np.vstack([a[p] for p in ('TE','TM')])
def metric(a,b):return np.max(abs(a-b),axis=1)/np.max(abs(b),axis=1)
case='star_ppw19';fields=load(root/'results'/f'{case}-auto.npz')
native=load(root/'results/star-reference.npz');volume=load(root/'results/star-fem12.npz')
jn=json.loads((root/'results'/f'{case}-auto.json').read_text())
gate=jn['mesh_convergence'];pair={k:v['complex_max_normalized'] for k,v in gate['channels'].items()}
n=metric(fields,native);v=metric(fields,volume)
# This script reproduces the historical data. A repaired controller may refuse or meet the target on a new run.
assert jn['mesh_convergence_certified'] and jn['quality_gate']['passed']
assert all(x<.001 for x in pair.values())
assert min(n[0],v[0])>.00105 and max(n[1],v[1])<.0007
assert max(metric(native,volume))<2e-6
print(json.dumps(dict(pair=pair,native=n.tolist(),volume=v.tolist(),reference_spread=metric(volume,native).tolist(),emitted_estimate=gate['estimated_published_complex_max_normalized']),indent=2))
