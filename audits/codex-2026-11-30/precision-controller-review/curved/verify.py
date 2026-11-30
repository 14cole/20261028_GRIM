"""Check all full jobs, references, paired guard invariance and the geometry level controls."""
from pathlib import Path
import json,numpy as np
from score import *
rows=json.loads((ROOT/'summary.json').read_text()); assert len(rows)==66
for shape in N:
    ref,unc,vals=references(shape);assert max(unc.values())<2e-5
for row in rows:
    prefix=f"{row['route']}-{row['shape']}-n{row['n']}-t{row['target']:g}-g{row['guard']:g}-m1"; fp=ROOT/'results'/f'{prefix}.json'; regen=classify(json.loads(fp.read_text())); assert regen==row
    assert row['status'] in ('inside','refused'); assert row['reference_qualified'];assert row['complete_wall_s']>0
    if row['route']=='research' and row['returned']:
        assert row['degree']==3 and row['adaptive']['strategy']=='submitted_p2_p3'; assert len(row['adaptive']['steps'])==2
        pair=fp.name.replace('-g0.8-','-g1-');
        with np.load(fp.with_suffix('.npz')) as a,np.load(fp.with_name(pair).with_suffix('.npz')) as b:
            assert np.array_equal(a['TE'],b['TE']) and np.array_equal(a['TM'],b['TM'])
for mode,g,expected in [('research',1,20),('research',.8,20),('stock',1,14)]:
    curr=[r for r in rows if r['route']==mode and r['guard']==g];assert len(curr)==22;assert sum(r['returned'] for r in curr)==expected
s=json.loads((ROOT/'smooth-summary.json').read_text()); maxerr=max(max(row['error_to_exact_smooth'].values()) for row in s['rows']); assert maxerr < 5e-7
print('66 fresh public jobs; all matched-angle arrays, decisions and reference classifications verified. Maximum smooth analytic error',maxerr)
