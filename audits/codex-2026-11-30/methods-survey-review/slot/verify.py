"""Check the field-level comparisons and the minimal-geometric-change interventions."""
import json
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
data=here/'results'
with (here/'summary.json').open() as stream:
    scores=json.load(stream)
rows=scores['rows']
def candidate(gap,label):
    return rows[f'ny-gap{gap}-o8-d8-q32-{label}']
def same(a,b):
    return np.array_equal(np.asarray(a),np.asarray(b))
for gap in (0.3,0.06):
    names=['stock','align','aligngrade']
    records=[json.loads((data/f'ny-gap{gap}-o8-d8-q32-{x}.json').read_text()) for x in names]
    assert records[0]['n']==1360 and records[1]['n']==1376
    assert all(same(records[0]['polygon_vertices'],r['polygon_vertices']) for r in records)
    assert all(r['interior_rows']==64 for r in records)
    for name in names:
        with np.load(data/f'ny-gap{gap}-o8-d8-q32-{name}.npz') as f:
            assert same(f['angles'],np.arange(0.,360.,2.))
            assert all(f[p].shape==(180,) and np.all(np.isfinite(f[p])) for p in ('TE','TM'))
    assert candidate(gap,'stock')['err']['TE'] / candidate(gap,'align')['err']['TE']>180
    assert candidate(gap,'stock')['err']['TE'] / candidate(gap,'aligngrade')['err']['TE']>180
    assert rows[f'ny-gap{gap}-o8-d8-q64-stock']['change_from_stock']['TE'] < 3.e-8
    for label in ('stock','align'):
        with np.load(data/f'trace-gap{gap}-{label}.npz') as f:
            assert len(f['xy0'])==len(f['xy1'])==2000
            assert same(f['angles'],np.arange(0.,360.,2.))
    stock=json.loads((data/f'trace-gap{gap}-stock.json').read_text())
    align=json.loads((data/f'trace-gap{gap}-align.json').read_text())
    for face in ['0','1']:
        assert abs(stock[face]['argmax_y']-stock[face]['projected_y'])<.0011
        assert stock[face]['max']>10*align[face]['max']
assert rows['gal-gap0.06-N18-d12-P3']['err']['TE']<2e-9
assert rows['gal-gap0.06-N34-d12-P2']['err']['TE']<1.5e-7
assert any(pair['error_over_change']['TE']>1400 for pair in scores['pairs'])
assert candidate(0.3,'stock')['change_from_stock']['TE'] < 1e-12
print('Verified geometry identity, fresh replay, angular arrays, one-factor field changes, references and held-out localization on both gaps.')
