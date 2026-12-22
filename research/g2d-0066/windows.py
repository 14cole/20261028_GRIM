"""Check the published Windows ledgers against one another and pinned Linux tables."""
import csv,hashlib,json,sys,math
from pathlib import Path
from collections import Counter,defaultdict
win,linux=map(Path,sys.argv[1:])
files=0
for entry in (win/'SHA256SUMS').read_text().splitlines():
    sha,name=entry.split(None,1)
    p=(win/name.lstrip('*')).resolve()
    assert p.is_relative_to(win.resolve()) and hashlib.sha256(p.read_bytes()).hexdigest()==sha
    files+=1
def table(name,folder=win/'results'):
    with (folder/(name+'.csv')).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))
def key(r):
    return (r['threads'],r['case'],r['arm'],r['pol'])
def degrees(s):
    values=set()
    for chunk in s.split():
        v=list(map(int,chunk.split('-')))
        values.update(range(v[0],v[-1]+1))
    return values
def same(x,y):
    assert math.isclose(float(x),float(y),rel_tol=1e-11,abs_tol=1e-24),(x,y)
stats=Counter(files=files)
m={}
for p in sorted((win/'results/misses').glob('*.csv')):
    for r in table(p.stem,p.parent):
        k=key(r)
        a=int(r['deg'])
        assert 0<=a<=360 and (k,a) not in m
        m[k,a]=r
        h,o,e=map(float,(r['h_eq'],r['op_eq'],r['eq']))
        assert abs(h-o)-1e-15<=e<=h+o+1e-15,(k,a,h,o,e)
        if e>1e-12:
            stats['eq']+=1
            stats['retained-over']+=int(h>1e-12)
            stats['operator-over']+=int(o>1e-12)
            if max(h,o)<=1e-12:
                assert k[1:]==('cyl384',k[2],'VV') and k[2] in ('stock','near') and a in (276,322,359)
                stats['neither']+=1
stats['miss entries']=len(m)
masks={}
limits={'physical':1e-12,'eq':1e-12,'field':1e-10}
channels=table('channels')
for r in channels:
    k=key(r)
    assert int(r['columns'])==361 and k not in masks
    sets={}
    for metric,limit in limits.items():
        hits={a for a in range(361) if (k,a) in m and float(m[k,a][metric])>limit}
        assert hits==degrees(r[metric+'_angles']) and len(hits)==int(r[metric+'_miss']), (k,metric)
        if hits:
            same(max(float(m[k,a][metric]) for a in hits),r[metric+'_max'])
        else:assert float(r[metric+'_max'])<=limit
        sets[metric]=hits
    masks[k]=sets
assert len(masks)==112 and sum(len(set.union(*s.values())) for s in masks.values())==len(m)
for (t,c,a,p),s in masks.items():
    for col,hit in s.items():
        assert hit<=masks[t,c,'stock',p][col]
        assert hit==masks['1',c,a,p][col]
def counts(t,a):
    subset=[s for k,s in masks.items() if (k[0],k[2])==(t,a)]
    return [sum(len(s[metric]) for s in subset) for metric in limits]+[sum(len(set.union(*s.values())) for s in subset)]
batches=table('batch-audit')
assert len(batches)==224
for r in batches:
    d=int(r['start_deg'])
    cols=set(range(d,d+int(r['columns'])))
    for metric in limits:
        assert len(masks[key(r)][metric]&cols)==int(r[metric+'_miss'])
actions=table('action')
assert len(actions)==112
for r in actions:
    assert len(masks[key(r)]['eq'])==int(r['eq_miss'])
    for term in ('far','near','direct'):
        stats[term+'-over']=stats[term+'-over']+int(r[term+'_over_on_misses'])
lt={(r['case'],r['arm']):r for r in table('audits',linux) if r['run']=='raw'}
for r in table('comparison'):
    t,c,a=r['threads'],r['case'],r['arm']
    u=lt[c,a]
    for col in limits:
        assert int(r[col+'_miss_win'])==sum(len(masks[t,c,a,pol][col]) for pol in ('VV','HH'))
        assert int(r[col+'_miss_linux'])==int(u[col+'_misses'])
        same(r[col+'_linux'],max(float(u['vv']),float(u['hh'])) if col=='field' else u[col])
        same(r[col+'_win'],max(float(v[col+'_max']) for v in channels if key(v)[:3]==(t,c,a)))
    stats['pass counts different']+=int(any(r[col+'_miss_win']!=r[col+'_miss_linux'] for col in limits))
for r in table('meshes'):
    assert r['linux_mesh_sha256']==lt[r['case'],'both']['mesh_sha256']
    stats['mesh mismatch']+=int(r['windows_mesh_sha256']!=r['linux_mesh_sha256'])
lb={(r['case'],r['arm'],int(r['batch'])):r for r in table('batch-checks',linux) if r['run']=='raw'}
seen={}
for r in table('batches'):
    t,c,a,p=key(r)
    i=2*(p=='HH')+(int(r['start_deg'])==256)
    b=lb[c,a if a!='dense' else 'stock',i]
    assert b['columns']==r['count']
    assert seen.setdefault((t,c,i),r['rhs_sha256'])==r['rhs_sha256']
    stats['RHS same across OS']+=int(b['rhs_sha256']==r['rhs_sha256'])
    stats['RHS batches']+=1
runs=table('runs')
assert len(runs)==70 and all(r['quality']=='True' and int(r['warnings'])==0 for r in runs)
assert all(r['backend']==('cpu' if r['arm']=='dense' else 'cpu_hmatrix') for r in runs)
assert Counter(r['observer'] for r in table('timeline'))=={'1':11,'2':20,'3':39}
for r in table('sweep'):
    if int(r['fallback_batches']):
        assert r['case'] in ('ecc','cyl384') and r['pol']=='VV' and int(r['fallback_columns'])==0
        stats['empty fallback batches']+=1
for r in table('factors'):
    if r['upgrade']=='True':
        assert r['case']=='extreme' and r['pol']=='VV' and r['phase']=='condition_probe'
        stats['condition upgrades']+=1
s=table('series')
err={(r['case'],r['pol']):float(r['max_relative']) for r in s if r['arm']=='dense' and r['threads']=='1'}
print(json.dumps(dict(counts={t+'-'+a:counts(t,a) for t in ('1','4') for a in ('stock','near','far','both')},
      summary=stats,ratio={p:err['cyl384',p]/err['cyl768',p] for p in ('VV','HH')}),indent=2))
