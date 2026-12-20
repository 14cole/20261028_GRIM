"""Verify publication coverage and recompute scorecards. No solver or NumPy required."""
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
import csv, hashlib, json, math, re
from xml.etree import ElementTree
base=Path(__file__).resolve().parents[1]

def load(path):return json.loads((base/path).read_text())
def read(name):
    with (base/'tables'/(name+'.csv')).open() as f:return list(csv.DictReader(f))
def same(a,b):
    assert math.isclose(float(a),float(b),rel_tol=1.e-10,abs_tol=1.e-9),(a,b)
def finite(x):assert math.isfinite(float(x)) and float(x)>=0
assert __debug__,'Run without -O'
expected={'air':{'main','main2','both','both2','native'},'generous':{'main1','native1','schedule1','both1'}}
for key in ('magnet','pair','coat'):
    expected[key]=expected['generous']|{'main2','native2','both2'}
expected['generous']|={'main2','native2','schedule2','both2'}
cases={(x,y) for x in expected for y in expected[x]}
def cell(r):return r['case'],r['arm']
series=read('sweeps')
assert len(series)==len(cases) and {cell(r) for r in series}==cases
jobs=read('frequencies')
fields=read('fields')
for collection in (jobs,fields):
    assert len(collection)==10*len(cases)
    assert {(cell(r),float(r['ghz'])) for r in collection}=={(k,float(f)) for k in cases for f in range(1,11)}
assert len(read('capacity'))==len(series)
for case in expected:
    assert len({x['input_sha'] for x in series if x['case']==case})==1
    for i in range(1,11):
        assert len({x['n'] for x in jobs if x['case']==case and float(x['ghz'])==i})==1
scores=defaultdict(list)
for row in series:
    key=cell(row)
    scores[row['case'],row['policy']].append(row)
    assert row['gates']=='True' and int(row['workers'])<=4 and int(row['active'])<=int(row['workers'])
    assert float(row['reserved_gib'])<=float(row['effective_gib'])+1.e-9<=float(row['cap_gib'])+1.e-8
    assert float(row['rss_mib'])<1024*float(row['effective_gib'])
    assert 0<float(row['pss_mib'])<=float(row['rss_mib'])
    selected=[j for j in jobs if cell(j)==key]
    for j in selected:
        assert float(j['condition'])>=1 and float(j['n'])>0
        same(j['elapsed'],float(j['end'])-float(j['start']))
        active=[x for x in selected if float(x['start'])<=float(j['start'])<float(x['end'])]
        assert len(active)<=int(row['workers']) and sum(int(x['cpus']) for x in active)<=4
        total=sum(float(x['grant_gib']) for x in active)+.5*int(row['workers'])
        assert total<=float(row['reserved_gib'])+1e-8
    same(row['op_sum'],sum(float(j['operators_s']) for j in selected))
    same(row['factor_sum'],sum(float(j['factorization_s']) for j in selected))
    same(row['retries'],sum(int(j['failures']) for j in selected))
    same(row['hfill_sum'],sum(float(j['hmatrix_assembly_s']) for j in selected))
    same(row['retry_sum'],sum(float(j['retry_wall_s']) for j in selected))
    same(row['deferred'],sum(j['parent_retry']=='True' for j in selected))
    cross=[f for f in fields if cell(f)==key]
    for f in cross:
        for p in ('vv','hh','db','phase','weak_error'):finite(f[p])
        assert 0<=int(f['over'])<=722
    same(row['maximum'],max(max(float(f['vv']),float(f['hh'])) for f in cross))
    same(row['equal_frequencies'],sum(f['identical']=='True' for f in cross))
    reference=next(a for a in series if '-'.join(cell(a))==cross[0]['reference'])
    assert (row['fields_sha']==reference['fields_sha'])==(int(row['equal_frequencies'])==10)
    cap=next(c for c in read('capacity') if cell(c)==key)
    same(cap['allocated_slot_seconds'],sum(int(j['cpus'])*float(j['elapsed']) for j in selected))
    same(cap['slot_seconds'],4*float(row['wall']))
    same(cap['fraction'],float(cap['allocated_slot_seconds'])/float(cap['slot_seconds']))
for s in read('summary'):
    group=scores[cell(s)]
    assert len(group)==int(s['runs'])
    for k in ('wall','op_sum','pss_mib','rss_mib','factor_sum'):
        center=median(float(g[k]) for g in group)
        same(s[k],center)
        ref=median(float(g[k]) for g in scores[(s['case'],'main')])
        if ref:same(s[k+'_pct'],100*(center/ref-1))
    print(s['case'],s['arm'],s['runs'],round(float(s['wall']),2),'s',round(float(s['wall_pct']),2),'%',round(float(s['rss_mib'])),'MiB')
print('timed sweep coverage',len(series),len(jobs),722*len(jobs))
print('cross-run peak, misses',max(float(f[k]) for f in fields for k in ('vv','hh')),sum(int(f['over']) for f in fields))
captured=[]
baseline=[]
allfields=[]
columns=0
for c in sorted(set(expected)-{'air'}):
    audited=load('tables/'+c+'-accuracy.json')
    assert [a['f'] for a in audited]==list(range(1,11))
    for f in audited:
        assert len(f['checks'])>0 and sum(b['columns'] for b in f['checks'])==722
        assert all(b['rows']==f['n'] for b in f['checks'])
        assert set(f['fields'])==expected[c]|{'captured'}
        assert all(int(j['n'])==f['n'] for j in jobs if j['case']==c and float(j['ghz'])==f['f'])
        columns+=722
        for b in f['checks']:
            captured.append(b['candidate'])
            baseline.append(b['reference'])
        for v in f['fields'].values():allfields.append(v)
    print(c,'exact replay frequencies',dict(Counter(i for a in audited for i in a['equal_capture'] if i!='captured')))
for b in captured+baseline:
    for x in b:finite(x)
print('all-row columns',columns)
for name,group in [('captured',captured),('dense',baseline)]:
    print(name,'physical/equilibrated, misses',*(max(g[k] for g in group) for k in (0,1)),*(sum(g[k] for g in group) for k in (2,3)))
print('material field comparisons vs LU including replays',len(allfields)*722)
for i in range(1,5):
    ref=load(f'tables/air-lu-{i}.json')
    assert ref['ghz']==i and sum(c[0] for c in ref['checks'])==722 and set(ref['metrics'])==expected['air']
    assert all(int(j['n'])==ref['n'] for j in jobs if j['case']=='air' and float(j['ghz'])==i)
    allfields.extend(ref['metrics'].values())
for r in allfields:
    for x in r['field']+[r['db'],r['phase'],r['low_error']]:finite(x)
print('field audit vs LU',722*len(allfields),'worst',max(max(r['field']) for r in allfields),'misses',sum(r['over'] for r in allfields))
print('magnitude/phase maxima',max(r['db'] for r in allfields),max(r['phase'] for r in allfields),'below -80 dB',sum(r['low'] for r in allfields))
for mode in ['compiled','older','missing','disabled']:
    q=load('bench/'+mode+'.json')
    assert q['entries']==46656 and q['nonidentical']==0 and q['checks']==648
    assert all(v==(324 if mode=='compiled' else 0) for v in q['native_calls'].values())
for case in load('tables/series.json'):
    assert [r['n'] for r in case['rows']]==[96,192,384]
    for r in case['rows']:same(max(max(k) for k in r['errors']),r['peak'])
    print('series',case['case'],[r['peak'] for r in case['rows']],case['orders'])
for file,n in (('suite',188),('width',7)):
    t=(base/'bench'/(file+'.txt')).read_text()
    assert f'Ran {n} tests' in t and t.strip().endswith('OK')
assert '3000' in (base/'bench/floor.txt').read_text()
smoke=[json.loads(t) for t in (base/'bench/smoke.jsonl').read_text().splitlines()]
assert len(smoke)==8 and smoke[0]['library_sha']!=smoke[1]['library_sha']
assert not smoke[0]['candidate'] and smoke[1]['candidate']
assert all(int(v)>0 for v in smoke[1]['calls'].values())
assert {k['case'] for k in smoke[2:]}=={c+'-'+m for c in ['magnet','pair','coat'] for m in ['dense','compressed']}
assert all(k['vs_same']<=1.e-10 and k['vs_dense']<=1.e-10 for k in smoke[2:])
with (base/'bench/paired.csv').open() as f:
    blocks=list(csv.DictReader(f))
assert {row['case'] for row in blocks}=={'magnet','foil','coat','pair'}
assert all(int(row['calls']) and int(row['changed'])==0 for row in blocks)
for k in ['fixed','touch']:
    a=[r for r in blocks if r['kind']==k]
    assert {int(r['native_first']) for r in a}=={0,1}
    stats={name:sum(float(r[name]) for r in a) for name in ['main_s','native_s']}
    print('paired blocks',k,sum(int(r['entries']) for r in a),'entries',stats)
hashes=load('bench/source-hashes.json')
assert hashes['B']['ghost_backend/twod/assembly/native/libghost_near.so']==smoke[1]['library_sha']
assert hashes['BASE']['ghost_backend/twod/assembly/native/libghost_near.so']==smoke[0]['library_sha']
challenges=load('tables/high-contrast.json')+load('tables/high-contrast-113.json')
assert [(d['BASE-dense']['case'],d['BASE-dense']['frequency']) for d in challenges]==[(c,f) for f in (1.,1.13) for c in (100,400)]
for study in challenges:
    ref=study['BASE-dense']
    for method in ('automatic','compressed','dense'):
        a,b=[study[x+'-'+method] for x in ['BASE','B']]
        assert a['fields_sha']==b['fields_sha'] and a['backend']==b['backend']
        for x,y in zip(a['blocks'],b['blocks'],strict=True):
            assert all(x[k]==v for k,v in y.items())
        assert sum(r['columns'] for r in b['blocks'])==722
        field=ref['audit']['B-'+method]
        eq=sum(r['B-'+method][3] for r in ref['blocks'])
        print('stress',ref['frequency'],ref['case'],method,'same fields, field/equilibrated misses',field['over'],eq)
exception=load('tables/coat10.json')
assert len(exception)==8
for k in ('automatic','off'):
    rhs='auto' if k=='automatic' else k
    for mode in ('compressed','dense'):
        trials=[r for r in exception if r['mode']==mode and r['rhs']==rhs]
        assert {r['tree'] for r in trials}=={'BASE','B'}
        assert len({r['sha'] for r in trials})==1
        assert all(r['vs_dense']['over']==len(r['exceedances']) for r in trials)
        print('coating 10 GHz',mode,rhs,'main/candidate identical, misses',trials[0]['vs_dense']['over'])
ElementTree.parse(base/'tables/airfoil.svg')
print('Published records and arithmetic verified')
