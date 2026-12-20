"""Check published cross-links and arithmetic in the standard library, without launching GHOST."""
from pathlib import Path
from collections import Counter, defaultdict
from statistics import median
import json, csv, math

base=Path(__file__).resolve().parents[1]
def load(path):
    return json.loads((base/path).read_text())
def table(path):
    with open(base/'tables'/(path+'.csv')) as f:return list(csv.DictReader(f))
def near(a,b):
    assert math.isclose(float(a),float(b),rel_tol=1.e-14,abs_tol=1.e-14),(a,b)
def finite(v):
    assert math.isfinite(v) and v>=0,v
def maxerr(entries):
    for e in entries:
        for v in e['field']+[e['phase'],e['db'],e['low_error']]:finite(v)
    return (max(max(e['field']) for e in entries),sum(e['over'] for e in entries),
            max(e['phase'] for e in entries),max(e['db'] for e in entries),
            sum(e['low'] for e in entries),max(e['low_error'] for e in entries))
assert __debug__
sweeps=table('sweeps')
jobs=table('frequencies')
cases=sorted(set(s['case'] for s in sweeps))
assert {'trap','tail','blob','foil','even'}<=set(cases)
bycase=defaultdict(list)
allfields=[];capfields=[];cb=[];db=[]
comparisons=0
for s in sweeps:
    bycase[(s['case'],s['arm'].rstrip('12'))].append(s)
    assert s['gates']=='True' and int(s['max_active'])<=int(s['pool'])<=4
    assert float(s['rss_mib'])<=1024*float(s['cap_gib'])
    if s['reserved_gib']:assert float(s['reserved_gib'])<=float(s['cap_gib'])+1.e-9
    sub=[j for j in jobs if j['case']==s['case'] and j['arm']==s['arm']]
    assert len(sub)==len({j['ghz'] for j in sub})==int(s['nf'])
    for j in sub:
        if not j['start']:continue
        live=[v for v in sub if float(v['start'])<=float(j['start'])<float(v['end'])]
        assert sum(int(v['cpu']) for v in live)<=4
        assert sum(float(v['grant_gib']) for v in live)+.5*float(s['pool'])<=float(s['cap_gib'])+1.e-9
assert len(jobs)==sum(int(s['nf']) for s in sweeps)
for row in table('schedule'):
    name,arm=row['case'],row['arm']
    group=bycase[name,arm]
    assert len(group)==int(row['runs'])
    for k in ('wall_s','rss_mib','pss_mib'):
        m=median(float(s[k]) for s in group)
        near(m,row[k])
        if k!='pss_mib':
            previous=median(float(s[k]) for s in bycase[name,'main'])
            near((m/previous-1.)*100,row[k.split('_')[0]+'_change_pct'])
for case in cases:
    short=[s for s in sweeps if s['case']==case]
    assert len({s['geometry_sha'] for s in short})==1
    audits=load('tables/'+case+'-accuracy.json')
    assert len(audits)==len({a['f'] for a in audits})==int(short[0]['nf'])
    for a in audits:
        assert a['case']==case and sum(c['columns'] for c in a['checks'])==722
        assert {int(j['n']) for j in jobs if j['case']==case and float(j['ghz'])==a['f']}=={a['n']}
        for c in a['checks']:
            cb.append(c['candidate']);db.append(c['reference'])
            for x in (c['candidate'],c['reference']):
                for value in x:finite(value)
        assert set(a['fields'])=={s['arm'] for s in short}|{'captured'}
        for s in short:allfields.append(a['fields'][s['arm']])
        capfields.append(a['fields']['captured'])
        comparisons+=722
    print('replay',case,len(audits),'frequencies, bit-identical to',
          dict(Counter(v for a in audits for v in a['equal_capture'] if v!='captured')))
for kind,values in (('candidate',cb),('reference',db)):
    print(kind,'residual peaks, exceedances',max(x[0] for x in values),max(x[1] for x in values),
          sum(x[2] for x in values),sum(x[3] for x in values))
assert all(x[0]<=1e-12 and x[1]<=1e-12 and x[2]==x[3]==0 for x in cb+db)
assert len(sweeps)==42 and len(jobs)==285 and comparisons==34656
assert maxerr(allfields)[0]<=1e-10 and maxerr(allfields)[1]==0 and maxerr(capfields)[1]==0
print('Field peak, misses, degrees, dB, below -80 dB, weak peak')
print('all timed',maxerr(allfields))
print('full captures',maxerr(capfields))
print('funded',maxerr([a['fields'][k] for c in cases for a in load('tables/'+c+'-accuracy.json') for k in a['fields'] if k.startswith('fund')]))
print('timed',len(sweeps),'sweeps',len(jobs),'freqs',722*len(jobs),'fields','replay',comparisons)
held=load('tables/coat-final-accuracy.json')
assert len(held)==7
assert all(set(('final1','final2')).issubset(a['equal_capture']) for a in held)
assert all(not int(s['memory_deferrals']) for s in sweeps if s['arm'].startswith('final'))
assert sum(c['columns'] for a in held for c in a['checks'])==7*722
assert all(c['candidate'][2:]==[0,0] for a in held for c in a['checks'])
print('After preserving grants',maxerr([a['fields']['captured'] for a in held]))
for trial in load('tables/refusal.json'):
    assert trial['refusals']==[trial['freq']] and trial['gates']
    assert len(trial['order'])==trial['completed'] and trial['sample_count']==722*trial['completed']
    assert max(trial['vs_fund'])<1e-10
    assert all(diff==0 for f,diff in zip(trial['order'],trial['vs_fund']) if f!=trial['freq'])
tests=load('bench/near.json')
assert tests['entries']==15552 and tests['checks']==216 and tests['nonidentical']==0
groups=defaultdict(dict)
for path in (base/'bench').glob('*-*-*-*.json'):
    run=load(path)
    assert run['gate']
    key=(path.name.split('-')[0],run['case'])
    groups[key].setdefault(run['arm'],[]).append(run)
assert set(groups)=={(size,case) for size in ('scale','time') for case in ('metal','magnet','pair')}
for (size,case),arms in sorted(groups.items()):
    assert set(arms)==({'main','native'} if size=='scale' else {'main','native','numpy'})
    ref=load(f'tables/operator-{case}-{1 if size=="time" else 2}.json')
    assert ref['gate'] and sum(v['cols'] for v in ref['checks'])==722
    assert sum(v['misses'] for v in ref['checks'])==0 and max(ref['errors']['field'])<1e-10
    main=arms['main'][0]
    for arm,cells in arms.items():
        assert len(cells)==(3 if size=='time' else 2)
        for r in cells:
            assert r['field_sha']==ref['field_sha'] and r['unknowns']==ref['n']
            assert all(r[k]==main[k] for k in ('input_sha','operators','irank','backend'))
        if size=='time':
            row=next(r for r in table('assembly') if r['case']==case and r['arm']==arm)
            for key,where in [('wall_s','seconds'),('rss_mib','peak'),('cpu_s','cpu')]:
                near(row[key],median(r[where] for r in cells))
            near(row['operators_s'],median(r['stages']['operators'] for r in cells))
            near(row['factor_s'],median(r['stages']['factorization'] for r in cells))
    print(size,case,[(arm,round(median(c['seconds'] for c in data),4),round(median(c['stages']['operators'] for c in data),4),round(median(c['peak'] for c in data),1)) for arm,data in sorted(arms.items())])
physical=load('tables/physical.json')
errors=[]
for t in physical['runs']:
    errors.append(max(max(d) for e in t['methods'] for d in e['vs_series']))
    assert max(max(d) for e in t['methods'] for d in e['vs_dense'])<1e-10
print('PEC series peaks',errors)
assert 3.8<errors[0]/errors[1]<4.3
assert (base/'tables/recovery-foil-main.json').is_file() and (base/'tables/recovery-foil-reserve.json').is_file()
for path in (base/'tables').glob('recovery-*.json'):
    item=load(path)
    assert item['reserved']<=item['cap'] and item['vs_fund']<1e-10
    assert sorted(item['callbacks'])==sorted(item['frequencies'])
print('Evidence checks passed')
