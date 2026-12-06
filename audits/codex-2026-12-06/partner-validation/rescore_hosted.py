"""Summarize downloaded hosted comparisons, verifying the exact subject used."""
from pathlib import Path
import json,sys
import numpy as np
subject=sys.argv[1]
root=Path(sys.argv[2])
rows=[]
for p in sorted(root.rglob('comparison.json')):
    pair=json.loads(p.read_text())
    versions=[json.loads((p.parent/k/'record.json').read_text()) for k in ('stock','candidate')]
    with np.load(p.parent/'stock/fields.npz') as af, np.load(p.parent/'candidate/fields.npz') as bf:
        assert set(af.files)==set(bf.files)==set(pair['fields'])
        for k in af.files:
            assert af[k].shape==bf[k].shape==(180,)
            score=float(np.max(np.abs(af[k]-bf[k]))/np.max(np.abs(af[k])))
            assert abs(score-pair['fields'][k]['relative_to_peak'])<1e-20
            assert np.array_equal(af[k],bf[k])==pair['fields'][k]['bit_identical']
    assert versions[1]['commit']==subject
    assert versions[0]['commit']=='b541b71c123facdc9b9462f5c527c8d6d955cf3b'
    fields=max(x['relative_to_peak'] for x in pair['fields'].values())
    def cell(r):
        return dict(wall=round(r['seconds'],2),first=round(r['first_field'],2),peak=round(r['peak_tree_rss_gib'],3),
                    width=r['width'],calls=r['operators'],grants=[round(x,3) if x is not None else None for x in r['worker_gib']],
                    deferrals=[r['memory_deferrals'],r['scratch_deferrals']],passed=r['pass_quality'],panels=r['panels'])
    rows.append(dict(name=p.parent.name,frequencies=versions[0]['frequencies_ghz'],budget=versions[1]['budget_gib'],
                     platform=versions[1]['os'],maxerr=fields,stock=cell(pair['stock']),candidate=cell(pair['candidate'])))
print(json.dumps(rows,indent=2))
(root/'all.json').write_text(json.dumps(rows,indent=2)+'\n')
