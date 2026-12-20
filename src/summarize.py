"""Reduce telemetry. Do not publish solutions, PIDs, process paths or binary traces."""
import csv, json, hashlib
from pathlib import Path
import numpy as np

def write(name,rows):
    with open('tables/'+name+'.csv','w',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
summary=[]
jobs=[]
for p in sorted(Path('raw').glob('*.json')):
    r=json.loads(p.read_text())
    if 'exec' not in r: continue
    case,arm=p.stem.split('-')
    e=r['exec']
    width=e.get('workers',1)
    active=e.get('maximum_active_workers',1)
    total=e.get('peak_reserved_gib')
    f=r['f']
    assert r['gates'] and e['computed_frequencies']==len(f)
    assert sorted(a['f'] for a in r['finished'])==sorted(f)
    assert total is None or total<=r['budget']+1e-9
    v=np.load(p.with_suffix('.npy'))
    assert v.shape==(len(f),361,2) and hashlib.sha256(v.tobytes()).hexdigest()==r['digest']
    events=r['jobs']
    if events:
        deferred={v['frequency_ghz'] for v in e['memory_deferrals']}
        assert len(events)==len(f) and {j['f'] for j in events if not j.get('ok')}==deferred
        assert len(deferred)==e['units_deferred_for_memory']
        for ev in events:
            running=[j for j in events if j['start']<=ev['start']<j['end']]
            assert sum(j['cpus'] for j in running)<=4 and len(running)<=width
            assert sum(j['grant'] for j in running)+e['interpreter_reservation_gib']<=r['budget']+1.e-9
    memory=np.load(str(p.with_suffix(''))+'-samples.npz')['ts']
    assert np.array_equal(memory[:,1:].max(axis=0),r['peak_mib'])
    assert r['peak_mib'][0]<=1024*r['budget']
    summary.append(dict(case=case,arm=arm,nf=len(f),wall_s=r['wall'],pool=width,max_active=active,
                    rss_mib=r['peak_mib'][0],pss_mib=r['peak_mib'][1],private_mib=r['peak_mib'][2],
                    cap_gib=r['budget'],reserved_gib=total,non_dense=sum(j['backend']!='cpu' for j in r['finished']),
                    failures=sum(len(j['attempts']) for j in r['finished']) if 'attempts' in r['finished'][0] else None,
                    memory_deferrals=e.get('units_deferred_for_memory',0),samples=r['samples'],gates=r['gates'],geometry_sha=p.with_suffix('.sha').read_text(),field_sha=r['digest']))
    for freq in f:
        record=next(a for a in r['finished'] if a['f']==freq)
        event=next((a for a in events if a['f']==freq),{})
        stages=record['stages'] or {}
        jobs.append(dict(case=case,arm=arm,ghz=freq,n=record['n'],cpu=event.get('cpus',4),
                         grant_gib=event.get('grant'),parent_replay=bool(event and not event.get('ok')),start=event.get('start'),end=event.get('end'),
                         callback_s=record['t'],backend=record['backend'],condition=record['cond'],
                         successful_stages_s=record['wall'],operators_s=stages.get('operators'),
                         hierarchical_s=stages.get('hmatrix_assembly'),factor_s=stages.get('factorization'),
                         retries=','.join(j['error'] for j in record['attempts']) if 'attempts' in record else 'unknown'))
write('sweeps',summary)
write('frequencies',jobs)
print(len(summary),'sweeps',len(jobs),'frequencies')
