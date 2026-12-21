"""Offline counts, paired medians and consistency checks. No benchmark launch."""
import collections, hashlib, json, math, statistics, sys
from pathlib import Path
from statistics import median
root=Path(__file__).resolve().parent
def rows(p):
    return [json.loads(line) for line in p.read_text().splitlines()]
def pct(xs):return round(100*(median(xs)-1),3)
def pair_results(p):
    entries=rows(p)
    groups=collections.defaultdict(dict)
    for r in entries:
        assert r['version'] in (0,1) and r['version'] not in groups[r['pair']]
        groups[r['pair']][r['version']]=r
    hit=[]; refused=[]
    fields=0
    for i,arms in groups.items():
        a,b=arms[0],arms[1]
        assert a['job']==b['job'] and a['exit']==b['exit'],(i,a,b)
        if a['exit']:
            assert p.name.startswith('pool-') and a['job'].split()[0] in ('shield','notch','gap')
            refused.append(a['job']);continue
        assert (a['digest']==b['digest'] and a['n']==b['n'] and a['active']==b['active'] and
                a.get('deferred')==b.get('deferred') and a['active']>=2)
        assert all(all(x.get('quality',[True])) for x in (a,b))
        fields+=a['n']
        hit.append((a,b))
    def ratios(k):return [b[k]/a[k] for a,b in hit]
    def centers(k):return [round(median(z[i][k] for z in hit),5) for i in [0,1]]
    return dict(total_pairs=len(groups),identical=len(hit),fields_compared=fields,
                deferred_in_pool=dict(collections.Counter(refused)),
                parent_retries=sum(a.get('deferred',0) for a,b in hit),
                close_s=centers('close'),wall_s=centers('wall'),solve_s=centers('seconds'),
                parent_kib=centers('rss'),max_child_kib=centers('child_rss'),
                wall_delta_pct=pct(ratios('wall')),solve_delta_pct=pct(ratios('seconds')),
                wall_min_max_pct=[round(100*(f(ratios('wall'))-1),3) for f in [min,max]],
                wins=sum(v<1 for v in ratios('wall')),
                parent_delta_pct=pct(ratios('rss')),max_child_delta_pct=pct(ratios('child_rss')))
def stress(p):
    z=rows(p)
    assert len(z)==37 and all(r['exit']==0 for r in z)
    assert len({(r['tree'],r['mode'],r['callback']) for r in z})==len(z)
    fixed={'fix','both'}
    cases=[r for r in z if r['mode'] in ('lag','burst')]
    old=[r for r in cases if r['tree'] not in fixed]
    new=[r for r in cases if r['tree'] in fixed]
    assert len(old)==len(new)==8
    assert all(r['queued']==r['rescued']==256 and not r['visible'] and r['close_s']>=1 for r in old)
    assert all(r['rescued']==0 and r['transport']==('none' if r['callback']=='off' else 'counters') for r in new)
    expected={'badprogress':'RuntimeError','badfinish':'RuntimeError','interrupt':'KeyboardInterrupt',
              'throw':'ValueError','cancel':'InterruptedError'}
    for r in z:
        if r['mode'] in expected:
            assert r['failed'] and r['exception']==expected[r['mode']]
        else:
            assert not r['failed'] and r['error']<=1e-10
        if r['mode']=='cancel':assert r['state']=='interrupted' and r['saved']==[.35]
    for k in ('memory','die'):
        assert len({r['digest'] for r in z if r['mode']==k})==1
    return dict(total=len(z),forced_pairs=len(old),rescues_old=sum(r['rescued']>0 for r in old),
        rescues_new=sum(r['rescued']>0 for r in new),median_close_s=[median(r['close_s'] for r in a) for a in (old,new)],
        max_fixed_close_s=max(r['close_s'] for r in new),exceptions=sum(r['failed'] for r in z),
        max_error=max(r.get('error',0) for r in z))
if __name__=='__main__':
    base=root/'results'
    summary={p.stem:pair_results(p) for p in sorted(base.glob('*-*.jsonl'))}
    if '--partial' not in sys.argv:
        assert len(summary)==4 and sum(s['total_pairs'] for s in summary.values())==73
        summary['stress']=stress(base/'stress.jsonl')
        problems=json.loads((base/'deferrals.json').read_text())
        marks={(e['tree'],e['pair'],e['version'],e['job']) for e in problems}
        assert len(marks)==len(problems)==16
        assert marks=={(e['tree'],e['pair'],e['version'],e['job'])
                       for file in base.glob("pool-*.jsonl") for e in rows(file) if e['exit']}
        assert all(e['memory_deferrals'] and all(v['error']=='MemoryError' for v in e['memory_deferrals']) for e in problems)
        seq=rows(base/'sequence.jsonl')
        assert len(seq)==16 and len({r['digest'] for r in seq})==1
        summary['sequence']={}
        for label in ('base','tools/GHOST'):
            entries=[r for r in seq if r['label']==label]
            assert [r['run'] for r in entries]==list(range(1,9))
            assert all(bool(r['events'])==bool(r['run']%2) for r in entries)
            fd=[r['descriptors'] for r in entries]
            assert fd[-1]<=max(fd[:3])
            summary['sequence'][label]=fd
    print(json.dumps(summary,indent=2))
