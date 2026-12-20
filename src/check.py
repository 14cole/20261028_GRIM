"""Check published arithmetic and negative controls offline. Replaying solves requires the pinned sources."""
import json,csv,statistics as st
from pathlib import Path
from collections import defaultdict
from math import isfinite
root=Path(__file__).resolve().parents[1]
def verify(group,arms,expected):
    with (root/group/'cells.csv').open() as f:rows=list(csv.DictReader(f))
    with (root/group/'summary.csv').open() as f:summary=list(csv.DictReader(f))
    assert len(rows)==expected*3*len(arms)==3*len(summary)
    bycase=defaultdict(list)
    for r in rows:
        assert r['gate']=='True' and float(r['cond'])<1e6 and float(r['peak'])>0 and float(r['seconds'])>0
        assert r['backend']==('cpu' if group=='pilot' else 'cpu_hmatrix')
        assert all(isfinite(float(r[k])) for k in ('vv','hh','phase','db','weak'))
        bycase[r['case']].append(r)
    assert len(bycase)==expected
    for case,v in bycase.items():
        assert len({(r['input_sha'],r['n'],r['ghz']) for r in v})==1
        assert {(r['arm'],r['rep']) for r in v}=={(a,n) for a in arms for n in '123'}
        if group=='pilot':
            assert len({r['field_sha'] for r in v if r['arm']!='D'})==1
        for a in arms:
            s,=[x for x in summary if x['case']==case and x['arm']==a]
            t=[r for r in v if r['arm']==a]
            assert float(s['median'])==st.median(float(r['seconds']) for r in t)
            assert float(s['peak'])==st.median(float(r['peak']) for r in t)
    for a in arms:
        v=[r for r in rows if r['arm']==a]
        times=[sum(float(r['seconds']) for r in v if r['rep']==j) for j in '123']
        print(group,a,round(st.median(times),4),'s','max field vs C',max(max(float(r[k]) for k in ('vv','hh')) for r in v))
    return bycase

pilot=verify('pilot','ABCD',9)
timed=verify('compressed','CD',3)
for arm in 'CD':
    count=bad=mismatch=0
    for name in pilot:
        r=json.loads((root/'bench'/f'{name}-{arm}.json').read_text())
        assert r['gate'] and r['dense_sha']==json.loads((root/'bench'/f'{name}-C.json').read_text())['dense_sha']
        assert sum(b['cols'] for b in r['batches'])==722
        count+=722
        miss=sum(b['failed'] for b in r['batches'])
        assert miss==(361 if name=='grain' else 0)
        assert (max(r['vv'],r['hh'])>1e-10)==(name=='grain')
        assert max(b['physical'] for b in r['batches'])<=1e-12
        bad+=miss
        for t in timed.get(name,[]):
            if t['arm']==arm and t['field_sha']!=r['field_sha']:mismatch+=1
    print(arm,count,'audited columns',bad,'equilibrated misses',mismatch,'timing vs audit digests differ')
print('Verified published arithmetic including the high-contrast exception.')
