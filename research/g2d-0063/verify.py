"""Offline scorecard and manifest verification. No repository or solver access."""
import csv,hashlib,json,math
from pathlib import Path
from statistics import median
root=Path(__file__).resolve().parent
def table(name):
    with (root/'results'/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))
def require(ok):
    if not ok:raise ValueError('evidence consistency failure')
def scores(rows):
    out=[]
    for k in ('physical','eq','field'):
        v=[float(r[k]) if k!='field' else max(float(r['vv']),float(r['hh']))for r in rows]
        m=[int(r[k+'_misses'])for r in rows]
        require(all(math.isfinite(x) and x>=0 for x in v))
        require(all((x>(1.e-10 if k=='field' else 1.e-12))==(y>0) and 0<=y<=722 for x,y in zip(v,m)))
        out.append((sum(m),max(v)))
    return out
manifest=root/'EVIDENCE.sha256'
if manifest.exists():
    for line in manifest.read_text().splitlines():
        digest,name=line.split('  ',1)
        require((root/name).resolve().is_relative_to(root))
        require(hashlib.sha256((root/name).read_bytes()).hexdigest()==digest)
a=table('accuracy')
for arm in ('stock','old','new'):
    t=[r for r in a if r['arm']==arm]
    require(len(set(r['case']for r in t))==len(t)==34)
    print(arm,scores(t))
for case in set(r['case']for r in a):
    require(len(set(r['mesh_sha256'] for r in a if r['case']==case))==1)
timed=table('time')
require(len(timed)==168)
for r in timed:
    match=next(x for x in a if x['case']==r['case'] and x['arm']==r['arm'])
    require(r['field_sha256']==match['field_sha256'] and int(r['exact_hash'])==1)
for arm in ('old','stock'):
    cases=sorted(set(r['case']for r in timed if r['family']!='stress'))
    require(len(cases)==16)
    for metric in ('wall','assembly','rss'):
        ratios=[]
        for key in cases:
            def val(tag,i):
                return float(next(z[metric]for z in timed if z['case']==key and z['arm']==tag and int(z['rep'])==i))
            ratios.append(median(100*(val('new',i)/val(arm,i)-1)for i in range(3)))
        print(arm,metric,round(median(ratios),3))
controls=table('controls')
require(len(controls)==27)
for k in ['insert','stack','extreme','shield']:
    v={r['arm']:r['field_sha256']for r in controls if r['trial']=='split' and r['case']==k}
    require(v['old']==v['ram'] and v['acc']==v['new'])
for name in ('seed','multithread'):
    print(name,scores([r for r in controls if r['trial'].startswith(name)]))
for group in ['fallback','recovery_check','large']:
    v=[r for r in table('extra-audits') if r['group']==group]
    for a in sorted(set(r['arm']for r in v)):
        print(group,a,scores([r for r in v if r['arm']==a]))
faults=table('recovery')
require(len(faults)==14 and all(r['pass']=='True' for r in faults))
require(len(table('physics'))==8 and len(table('nulls'))==4)
for f in ('series','contrast400'):
    v=([max(float(r['vv']),float(r['hh'])) for r in table('series') if r['arm']=='new'] if f=='series'
        else [max(r['candidate_vs_series']) for r in json.loads((root/'results/contrast400.json').read_bytes())])
    require(all(a>b for a,b in zip(v,v[1:])))
tile=table('recovery-tile-check')
require(len(tile)==14 and all(z['pass']=='True' for z in tile))
require(len(table('extra-audits'))==11)
print('OK')
