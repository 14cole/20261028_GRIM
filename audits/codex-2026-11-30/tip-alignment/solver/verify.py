"""Check run integrity, literal partition equivalence, and the equal-budget contrasts."""
import hashlib,json,subprocess,sys
from pathlib import Path
import numpy as np
from generate import loops,partition
root=Path(__file__).resolve().parent
s=json.loads((root/'summary.json').read_text());fresh=json.loads(subprocess.check_output([sys.executable,str(root/'score.py')]));assert s==fresh
rows={r['job']:r for r in s['jobs']};assert len(rows)==57
source=loops((root/'inputs/plain.geo').read_text());manifest=json.loads((root/'partition.json').read_text())
for fp in (root/'inputs').glob('*.geo'):
    c=partition(source,loops(fp.read_text()));name=fp.stem
    if name in manifest:assert [len(x)-1 for x in c.values()]==manifest[name]['submitted_by_physical_edge']
for job,r in rows.items():
    f=root/'fields'/job;md=json.loads((f/'record.json').read_text());host=json.loads((f/'host.json').read_text());assert host['exitcode']==0 and not host['timeout']; sha=hashlib.sha256
    geo=f/'generated.geo' if (f/'generated.geo').is_file() else root/'inputs'/r['mesh'];assert sha(geo.read_bytes()).hexdigest()==md['sha256']
    if r['status']=='returned':
        z=np.load(f/'fields.npz');assert set(z.files)=={'angles','TE','TM'} and all(z[k].shape==(180,) and np.isfinite(z[k]).all() for k in z.files)
    else:assert r['status']=='refused' and not (f/'fields.npz').exists()
if np.any([not rows[f'detected-e2e{i}_f4.4_research_0.001']['qualified_at_field_target'] or rows[f'plain-e2e{i}_f4.4_research_0.001']['qualified_at_field_target'] for i in (1,2,3)]):raise ValueError('end-to-end result')
base=rows['matched_4.4_f4.4_P3_0.0001'];a=rows['auto_4.4_f4.4_P3_0.0001'];assert base['panels']==a['panels']==270 and all(r['qualified_at_field_target'] for r in [a,base]);assert rows['matched_4.4_f4.4_research_0.0001']['status']=='refused';assert rows['auto_4.4_f4.4_research_0.0001']['qualified_at_field_target']
for i in range(1,4):
    with np.load(root/f'fields/detected-e2e{i}_f4.4_research_0.001/fields.npz') as v,np.load(root/'fields/auto_4.4_f4.4_P3_0.0001/fields.npz') as w:
        for p in ['TE','TM']:np.testing.assert_array_equal(v[p],w[p])
    assert (root/f'fields/detected-e2e{i}_f4.4_research_0.001/generated.geo').read_bytes()==(root/'inputs/auto_4.4.geo').read_bytes()
print(len(rows),'fresh jobs,',sum(r['status']=='returned' for r in rows.values()),'returned fields, 180 angles and both channels, literal and panel-budget matches verified')
