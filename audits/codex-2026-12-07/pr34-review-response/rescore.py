"""Reproduce all 14 main-vs-PR pairs from the field arrays, sampled RSS and event stream."""
from pathlib import Path
import csv, gzip, json
from collections import Counter
import numpy as np

GIB = 1024 ** 3
ROOT = Path(__file__).resolve().parent
def load(path):
    record = json.loads((path/'run.json').read_text())
    launch = json.loads((path/'run.launch.json').read_text())
    with gzip.open(path/'run.rss.csv.gz','rt') as samples:
        peak_gib = max(int(row['tree']) for row in csv.DictReader(samples)) / GIB
    assert launch['peak_tree_bytes'] == peak_gib * GIB
    assert record['outcome']=='published' and launch['returncode']==0
    done, booked, order, active_counts = {}, {}, [], []
    active=set()
    for line in (path/'run.events.jsonl').read_text().splitlines():
        event=json.loads(line); kind=event['event']; f=event.get('frequency')
        if kind=='submit':
            assert f not in active
            booked[f]=event['memory_gib']; order.append(f); active_counts.append(len(active)); active.add(f)
        if kind=='frequency_done':
            active.remove(f); done[f]=event
            assert event['mesh_convergence_certified'] == record['certified'] and event['quality_gate_passed']
    assert not active and set(record['frequencies'])==set(done)==set(booked)
    exe=record['frequency_execution']
    for key in ('units_deferred_for_memory','units_deferred_for_scratch','units_lost_to_worker_failure'):
        assert exe[key]==0
    assert max(active_counts)+1==exe['maximum_active_workers'] <=exe['workers']
    assert exe['peak_reserved_gib']<=record['budget'] and peak_gib<=record['budget']
    with np.load(path/'run.npz',allow_pickle=False) as z:
        fields={k:z[k] for k in sorted(z)}
    assert set(fields)=={f'{p}_{f:g}' for p in ('TE','TM') for f in done}
    assert all(np.iscomplexobj(x) and x.shape==(180,) and np.isfinite(x).all() for x in fields.values())
    stats = dict(first_field_s=min(e['t'] for e in done.values()),last_field_s=max(e['t'] for e in done.values()),
                 wall_s=record['wall_seconds'],launch_s=launch['seconds'],peak_reserved_gib=exe['peak_reserved_gib'],
                 actual_peak_gib=peak_gib,workers=exe['workers'],max_active=exe['maximum_active_workers'])
    return fields, booked, done, order, active_counts,stats
def pair(base,pr):
    a,ba,da,oa,ca,sa=load(base)
    b,bb,db,ob,cb,sb=load(pr)
    assert oa==ob and ca==cb and sa['max_active']==sb['max_active'] and sa['workers']==sb['workers']
    assert set(a)==set(b)
    errors={k:float(max(abs(a[k]-b[k]))/max(abs(a[k]))) for k in a}
    ident=all(np.array_equal(a[k].view(np.uint8),b[k].view(np.uint8)) for k in a)
    mesh=lambda x:[(st['panels'],st['backend']) for st in x.get('adaptive_steps',[])]
    assert all(da[f]['panel_count']==db[f]['panel_count'] and da[f]['polynomial_degree']==db[f]['polynomial_degree'] for f in da)
    changes={}
    for f in sorted(da):
        m,n=mesh(da[f]),mesh(db[f])
        assert [x[0] for x in m]==[x[0] for x in n]
        if m!=n or da[f]['linear_backend']!=db[f]['linear_backend']:
            changes[f]={'baseline_steps':m,'pr_steps':n,'degree':db[f]['polynomial_degree'],
                        'baseline_cond':da[f]['condition_est_max'],'pr_cond':db[f]['condition_est_max'],
                        'baseline_residual':da[f]['residual_norm_max'],'pr_residual':db[f]['residual_norm_max'],
                        'baseline_grant':ba[f],'pr_grant':bb[f]}
    return dict(base=sa,pr=sb,byte_identical=ident,relative_max=max(errors.values()),relative_by_field=errors,
                refined_path_changes=changes,last_field_saving=1-sb['last_field_s']/sa['last_field_s'],
                rss_factor=sb['actual_peak_gib']/sa['actual_peak_gib'],
                increased_grants=[f for f in oa if bb[f]>ba[f]],fields=len(a),angles_per_field=180)
if __name__=='__main__':
    pairs={}
    for base in sorted((ROOT/'runs').glob('mainb5.*')):
        tag=base.name.partition('.')[2]
        pairs[tag]=pair(base,base.with_name('pr34.'+tag))
    assert len(pairs)==14
    (ROOT/'raw_scores.json').write_text(json.dumps(pairs,indent=2,allow_nan=False)+'\n')
    for k,x in pairs.items():
        print(k, list(x['refined_path_changes']), f"fields={x['relative_max']:.4g}", f"RSS={x['rss_factor']:.4g}", f"last={x['last_field_saving']:.2%}", 'optional',x['increased_grants'])
