"""Match full per-frequency complex fields and actual sweep resource decisions."""
import argparse
import json
from pathlib import Path
import numpy as np

p=argparse.ArgumentParser();p.add_argument('stock',type=Path);p.add_argument('candidate',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
s,c=(json.loads((root/'record.json').read_text()) for root in (a.stock,a.candidate))
assert s['frequencies_ghz']==c['frequencies_ghz'] and s['budget_gib']==c['budget_gib']
def summary(x):
    p=x['execution']
    return dict(seconds=x['seconds'], first_field=x['completed'][0]['seconds'],published_by_worker=[r['in_worker'] for r in x['completed']],
                peak_tree_rss_gib=x['peak_tree_rss_gib'], peak_tree_private_gib=x['peak_tree_private_gib'],
                operators=[r['operators'] for r in x['units']], panels=[r['panels'] for r in x['units']],
                worker_gib=[(r['worker'] or {}).get('memory_reservation_gib') for r in x['units']],
                certified=[r['certified'] for r in x['units']], pass_quality=all(r['gate'] for r in x['units']),
                width=p.get('maximum_active_workers',1), total_reserved_gib=p.get('peak_reserved_gib'),
                memory_deferrals=p.get('units_deferred_for_memory',0),scratch_deferrals=p.get('units_deferred_for_scratch',0))
result=dict(stock=summary(s), candidate=summary(c), fields={})
assert result['stock']['panels']==result['candidate']['panels']
assert result['stock']['certified']==result['candidate']['certified']
for x in (s,c):
    assert all(r['gate'] for r in x['units'])
    assert x['execution'].get('peak_reserved_gib',0)<=x['budget_gib']+1e-9
with np.load(a.stock/'fields.npz') as old, np.load(a.candidate/'fields.npz') as new:
    assert set(old.files)==set(new.files)
    for name in old.files:
        assert old[name].shape==new[name].shape==(180,)
        err=float(max(abs(old[name]-new[name]))/max(abs(old[name])))
        assert err<1e-8,(name,err)
        result['fields'][name]=dict(relative_to_peak=err,bit_identical=bool(np.array_equal(old[name],new[name])))
a.out.write_text(json.dumps(result,indent=2)+'\n')
print('PARTNER_RESULT '+json.dumps(result,sort_keys=True),flush=True)
