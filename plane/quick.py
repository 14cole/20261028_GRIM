"""Replay the saved controls in seconds. Add --live to recalculate the two 0.5 mm panel fields."""
from pathlib import Path
import json,sys
base=Path(__file__).parent
def read(stem):
    return [json.loads(row) for row in (base/(stem+'.log')).read_text().splitlines() if row.startswith('{')]
for stem in ['seam','narrow']:
    a=read(stem+'_auto')
    assert all(abs(r['ref2'])<.1 for r in a)
    assert all(abs(x['dB']-y['dB'])<.001 for x,y in zip(a,read(stem+'_inch')))
    for method in ['auto','matched','full']+(['dense'] if stem=='seam' else []):
        cut=read(stem+'_'+method)
        print(stem,method,'worst dB, whole cut and top 30')
        for depth in [100,30]:
            v=max((r for r in cut if r['level']>=-depth),key=lambda r:abs(r['dB']))
            print(v['deg'],v['dB'],v['level'],v['pct'])
    for deg in [0,15,20,40,90]:print(a[deg//5])
assert json.loads((base/'fault.jsonl').read_text())['max_pct']>.5
if '--live' in sys.argv:
    from seam import report
    report(.0005,'auto')
