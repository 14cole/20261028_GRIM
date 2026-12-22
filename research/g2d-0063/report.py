"""Rebuild the compact scorecards from the local numerical outputs. All failures survive."""
import json,csv,hashlib,sys,math,statistics
from pathlib import Path
import numpy as np
from campaign import panel,transfer
sys.path.insert(0,'base')
from series import series
from shapes import FAMILIES
med=statistics.median
out=Path(sys.argv[1])
out.mkdir(exist_ok=True)
def load(p):return json.loads(Path(p).read_bytes())
def emit(name,rows):
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with (out/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys,lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def digest(y):
    return hashlib.sha256(np.ascontiguousarray(y).tobytes()).hexdigest()
def fields(d,j):
    v=np.load(d/(j['tag']+'.npy'),allow_pickle=False)
    assert v.shape==(361,2) and np.isfinite(v).all() and digest(v)==j['fields']
    return v
def meta(j):
    assert j['quality']
    p=j['parts']
    return dict(case=j['key'],n=j['n'],backend=j['backend'],proxy=int(bool(j['proxy'])),seed_offset=j['rep'],
        cond=j['condition'],retained_mib=sum(x['retained_bytes'] or 0 for x in p)/2**20,
        coefficients=sum((x['geometry_coefficients'] or 0)/max(x['shared_query_targets'] or 1,1) for x in p),
        maxrank=max([0]+[x['max_rank'] or 0 for x in p]),rhs_factor=j['rhs'],
        field_sha256=j['fields'])
def perf(d,j):
    st=j['stages']
    path=d/(j['tag']+'.wall')
    return dict(wall=float(path.read_text()) if path.exists() else None,
        solver=j['seconds'],assembly=st.get('hmatrix_assembly',st.get('compressed_assembly',st['operators'])),factor=st.get('factorization'),
        linear_solve=st.get('linear_solve'),rss=j['peak'])
def score(d,tag):
    r=load(d/'ref.json')
    j=load(d/(tag+'.json'))
    assert j['scene']==r['scene'] and j['mesh']==r['mesh'] and r['quality']
    x,y=fields(d,j),fields(d,r)
    peak=np.abs(y).max(axis=0)
    delta=np.abs(x-y)/peak
    v=r['comparisons'][tag]
    assert delta.max()==v['peak'] and int((delta>1e-10).sum())==v['misses']
    assert len(j['batches'])==len(r['batches'])==4
    assert [b['shape'][1] for b in r['batches']]==[256,105,256,105]
    assert all(a['b']==b['b'] for a,b in zip(r['batches'],j['batches']))
    batches=[b['audit'][tag]for b in r['batches']]
    assert np.isfinite(batches).all()
    return dict(arm=tag,**meta(j),physical=max(b[0]for b in batches),eq=max(b[1]for b in batches),
        physical_misses=sum(b[2]for b in batches),eq_misses=sum(b[3]for b in batches),
        vv=v['vv'],hh=v['hh'],field_misses=v['misses'],db=v['db'],phase=v['phase'],below=v['nulls'],
        weak_max=v['below'],mesh_sha256=j['mesh'],ref_sha256=r['fields'])
prior=list(csv.DictReader(open('ref61/results/audits.csv')))
lookup={(j['case'],j['arm']):j for j in prior if j['run']=='raw'}
rows=[]
for d in sorted(Path('audits').iterdir()):
    new=score(d,'new')
    for name,old in [('stock','stock'),('old','both')]:
        r=lookup[d.name,old]
        assert r['mesh_sha256']==new['mesh_sha256']
        rows.append(dict(set='panel' if d.name in panel else 'transfer',source='0061',**{k:name if k=='arm' else r[k] for k in new if k!='ref_sha256'}))
    rows.append(dict(set='panel' if d.name in panel else 'transfer',source='0063',**new))
assert len(rows)==84
for d in sorted(Path('challenge').iterdir()):
    for tag in ('stock','old','new'):
        rows.append(dict(set='challenge',source='0063',**score(d,tag)))
assert len(rows)==102
emit('accuracy',rows)
for name in ('stock','old','new'):
    t=[r for r in rows if r['arm']==name]
    print(name,len(t),[sum(int(r[k])for r in t)for k in ('physical_misses','eq_misses','field_misses')],
          [max(float(r[k])for r in t)for k in ('physical','eq','vv','hh','db','phase')])
check=[]
for group in ('seed1','seed2','split','multithread'):
    for d in sorted(Path(group).glob('*/ref.json')):
        for tag in sorted(load(d)['comparisons']):
            check.append(dict(trial=group,**score(d.parent,tag),**perf(d.parent,load(d.parent/(tag+'.json')))))
emit('controls',check)
exact=series(24)
assert np.max(abs(exact-series(32)))<1e-13
s=[]
for k in ('cyl192','cyl384','cyl768'):
    for tag in ('new','ref'):
        y=np.load(Path('audits')/k/(tag+'.npy'),allow_pickle=False)
        v=np.max(abs(y/exact-1),axis=0)
        s.append(dict(case=k,arm=tag,vv=v[0],hh=v[1]))
emit('series',s)
ps=[]
for p in sorted(Path('phy').glob('*-both.json')):
    r=load(p)
    b=load(p.with_name(p.name.replace('both','ref')))
    rec=max(r['reciprocity'])
    def difference(k):return max(abs(np.array(r[k])-np.array(b[k])))
    ps.append(dict(case=p.name.split('-')[0],peak=r['vs_ref']['peak'],reciprocity=rec,
        reciprocity_change=difference('reciprocity'),min_ratio=min(r['scatter_extinction_min']),
        max_ratio=max(r['scatter_extinction_max']),extrema_change=max(difference('scatter_extinction_min'),difference('scatter_extinction_max'))))
emit('physics',ps)
emit('nulls',[load(p) for p in sorted(Path('deep').glob('null-*-both-compressed.json'))])
faults=[load(Path('retry')/p.name if (Path('retry')/p.name).exists() else p)for p in sorted(Path('faults').glob('*.json'))]
emit('recovery',faults)
diag=[]
for f in sorted(Path('profile').glob('*/ref.json')):
    r=load(f)
    j=load(f.parent/'both.json')
    diag.append(dict(study=f.parent.name,**meta(j),**{k:max(t['decompose']['both'][i]for t in r['batches'])
        for i,k in enumerate(['retained','approximation'])},eq=max(t['audit']['both'][1]for t in r['batches']),
        field=r['comparisons']['both']['peak'],rss=j['peak']))
emit('diagnosis',diag)
if 'partial' in sys.argv:sys.exit()
assert len(check)==6+16+5
assert len(ps)==8 and len(faults)==14 and all(z['pass'] for z in faults)
assert len(set(r['case'] for r in rows))==34
# Throughput scorecard. Pair relatives within a rotation before taking medians.
metrics=['wall','solver','assembly','factor','linear_solve','rss','retained_mib','coefficients','maxrank']
timed=[]
pairs=[]
groups={k:g for g,family in FAMILIES.items() for k in family}
totals={a:0 for a in ('stock','old','new')}
for k in panel+['extreme','cyl768','xfer_skew','xfer_p2']:
    d=Path('times')/k
    arms=['old','new'] if k not in panel else ['stock','old','new']
    for i in range(3):
        sets={}
        for a in arms:
            obj=load(d/f'time{i}{a}.json')
            expected=next(v['field_sha256']for v in rows if v['case']==k and v['arm']==a)
            rec=dict(family=groups.get(k,'stress'),rep=i,arm=a,**meta(obj),**perf(d,obj),exact_hash=int(expected==obj['fields']))
            timed.append(rec)
            sets[a]=rec
            if k in panel:totals[a]+=rec['wall']
        for ref in arms[:-1]:
            pairs.append(dict(case=k,family=groups.get(k,'stress'),rep=i,ref=ref,
                **{m:100*(sets['new'][m]/sets[ref][m]-1)for m in metrics}))
emit('time',timed)
emit('pairs',pairs)
per=[]
for k,ref in sorted(set((r['case'],r['ref'])for r in pairs)):
    src=[r for r in pairs if r['case']==k and r['ref']==ref]
    per.append(dict(case=k,family=src[0]['family'],ref=ref,**{m:med(z[m]for z in src) for m in metrics}))
emit('case-percent',per)
for ref in ('old','stock'):
    block=[r for r in per if r['ref']==ref and r['case'] in panel]
    print('median by case vs',ref,'total %',100*(totals['new']/totals[ref]-1),[(m,round(med(z[m]for z in block),2)) for m in metrics])
    print('wins',sum(z['wall']<0 for z in block),sum(z['rss']<0 for z in block))
print('timing hashes',sum(x['exact_hash'] for x in timed),len(timed))
examples=[]
for folder in sorted(Path('scaling').iterdir()):
    a,b=[load(folder/('time'+k+'.json')) for k in ('old','new')]
    assert a['scene']==b['scene']
    x,y=fields(folder,a),fields(folder,b)
    for o in [a,b]:
        examples.append(dict(arm=o['tag'],**meta(o),**perf(folder,o),between=float(np.max(abs(x-y)/abs(x).max(axis=0)))))
emit('scale',examples)
trace=[json.loads(line) for line in Path('logs/trace').read_text().splitlines()]
assert len(trace)==6 and all(a['digest']==b['digest'] for a,b in zip(trace[::2],trace[1::2]))
emit('workspace',trace)
retry=[]
for group in ['fallback','recovery_check','large']:
    for f in sorted(Path(group).glob('*/ref.json')):
        for tag in sorted(load(f)['comparisons']):
            d=f.parent
            j=load(d/(tag+'.json'))
            retry.append(dict(group=group,**score(d,tag),**perf(d,j)))
emit('extra-audits',retry)
completed=[load(p) for p in sorted(Path('completed').glob('*.json'))]
if completed:
    assert len(completed)==14 and all(v['pass'] for v in completed)
    emit('recovery-tile-check',completed)
