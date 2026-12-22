"""Generate data-only reports. A partial invocation is for local inspection only."""
from campaign import panel,transfer
from clock import groups
from pathlib import Path
import numpy as np,csv,hashlib,json,sys,statistics as st
sys.path.insert(0,'base')
from series import series
from shapes import FAMILIES
out=Path('q/results')
out.mkdir(exist_ok=True)
partial='partial' in sys.argv
def get(p):return json.loads(Path(p).read_bytes())
def emit(name,rows):
    if not rows: assert partial;return
    with (out/(name+'.csv')).open('w') as f:
        w=csv.DictWriter(f,list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def data(d,tag):
    j=get(d/(tag+'.json'))
    y=np.load(d/(tag+'.npy'),allow_pickle=False)
    assert y.shape==(361,2) and hashlib.sha256(y.tobytes()).hexdigest()==j['fields'] and j['quality']
    return j,y
def props(j):
    p=j['parts']
    return dict(case=j['key'],n=j['n'],backend=j['backend'],rank=max(x['max_rank'] or 0 for x in p),
        shared=max(x['shared_query_targets'] or 1 for x in p),cond=j['condition'],rhs=j['rhs'],
        geometry_coefficients=sum((x['geometry_coefficients'] or 0)/max(x['shared_query_targets'] or 1,1) for x in p),
        retained_MiB=sum(x['retained_bytes'] or 0 for x in p)/2**20,fields=j['fields'])
def cost(d,j):
    stg=j['stages']
    return dict(wall_s=float((d/(j['tag']+'.wall')).read_text()),solver_s=j['seconds'],
       assembly_s=stg.get('hmatrix_assembly',stg['operators']),factor_s=stg.get('factorization'),
       condition_s=stg.get('condition_estimation'),sweep_s=stg.get('rhs_compression'),solve_s=stg.get('linear_solve'),rss_MiB=j['peak'])
names='parent solo half combo lean'.split()
accuracy=[]
conv=[]
lookup={}
exact=series(24)
assert abs(exact-series(32)).max()<1e-13
for k in panel+transfer:
    d=Path('audits')/k
    parent,pfield=data(d,'parent')
    for a in names:
        home=Path('lean_audit')/k if a=='lean' else d
        if partial and not (home/'ref.json').exists():continue
        j,y=data(home,a)
        q='refhalf' if a in ['half','combo'] else 'ref'
        match=Path('matched')/k/q
        if not match.exists() or a=='lean':match,q=home,'ref'
        b,v=data(match,q)
        assert j['mesh']==b['mesh']==parent['mesh'] and j['scene']==b['scene']==parent['scene']
        columns=[]
        for r,c in zip(j['batches'],b['batches'],strict=True):
            assert r['b']==c['b'] and r['shape']==c['shape']
            columns.append(c['audit'][a])
        assert len(columns)==4 and sum(t['shape'][1] for t in j['batches'])==722
        comp=b['comparisons'][a]
        diff=abs(y-v)/abs(v).max(axis=0)
        assert diff.max()==comp['peak'] and np.count_nonzero(diff>1e-10)==comp['misses']
        accuracy.append(dict(arm=a,**props(j),**comp,physical=max(c[0] for c in columns),
            equilibrated=max(c[1] for c in columns),physical_misses=sum(c[2] for c in columns),
            eq_misses=sum(c[3] for c in columns),mesh=j['mesh'],reference=b['fields'],
            same_fields=j['fields']==parent['fields'],same_solution=all(t['x']==u['x'] for t,u in zip(j['batches'],parent['batches'])),
            delta_parent=float(np.max(abs(y-pfield)/abs(pfield).max(axis=0)))))
        lookup[k,a]=j
        if k.startswith('cyl'):
            for label,s in [(a,y)]+([('dense',v)] if a=='parent' else []):
                vv,hh=abs(s/exact-1).max(axis=0)
                conv.append(dict(arm=label,case=k,VV=vv,HH=hh))
emit('accuracy',accuracy)
emit('series',conv)
for a in names:
    g=[r for r in accuracy if r['arm']==a]
    if g:print(a,len(g),sum(r['same_fields'] for r in g),sum(r['same_solution'] for r in g),*[f'{max(r[key] for r in g):.4g}' for key in ['physical','equilibrated','peak','db','phase']])
trials=[]
pairs=[]
for k in sum(groups,[]):
    d=Path('time')/k
    for a in names:
        for i in range(2):
            p=d/f'time{i}{a}.json'
            if partial and (not p.exists() or (k,a) not in lookup):continue
            j=get(p)
            assert j['fields']==lookup[k,a]['fields'] and j['quality'] and j['scene']==lookup[k,a]['scene'],p
            trials.append(dict(arm=a,rep=i,**props(j),**cost(d,j)))
    for a in names[1:]:
        metrics={}
        for m in ['rss_MiB','solver_s','wall_s','assembly_s','factor_s','geometry_coefficients','retained_MiB']:
            def mid(t):
                v=[row[m] for row in trials if row['case']==k and row['arm']==t]
                return st.median(v) if len(v)==2 else None
            u,v=mid('parent'),mid(a)
            if u and v:metrics[m]=100*(v/u-1)
        if 'rss_MiB' in metrics:pairs.append(dict(case=k,arm=a,**metrics))
emit('timing',trials)
emit('percent',pairs)
for a in names[1:]:
    g=[r for r in pairs if r['arm']==a]
    if g:print(a,len(g),*[round(st.median(r[key] for r in g),2) for key in ['rss_MiB','solver_s','wall_s','assembly_s']],sum(r['rss_MiB']<0 for r in g))
if not partial:assert len(accuracy)==140 and len(trials)==120 and len(pairs)==48
probe=[]
p0,p1=[get('logs/final-'+v+'.json') for v in ('parent','lean')]
for u,v in zip(p0,p1,strict=True):
    assert u['label']==v['label'] and u['event']==v['event'] and u['normalized']==v['normalized']
    probe.append(dict(case=u['label'],order=u['order'],digest_equal=u['digest']==v['digest'],
            normalized_equal=True,baseline_bytes=u['peak'],lean_bytes=v['peak'],**u['event']))
assert len(probe)==14
emit('probe',probe)
ph=[]
for k in 'notch shield ramp magnet backed insert islands loose'.split():
    if partial and not Path(f'phy/{k}-both.json').exists():continue
    r=get(f'phy/{k}-both.json')
    b=get(f'phy/{k}-ref.json')
    def change(t):return max(abs(np.array(r[t])-b[t]))
    ph.append(dict(case=k,peak=r['vs_ref']['peak'],reciprocity=max(r['reciprocity']),
        reciprocity_change=change('reciprocity'),min_ratio=min(r['scatter_extinction_min']),
        max_ratio=max(r['scatter_extinction_max']),ratio_change=max(change('scatter_extinction_'+s) for s in ['min','max'])))
emit('physics',ph)
dark=[get(p) for p in sorted(Path('deep').glob('null-*-both-compressed.json'))]
if not partial:assert len(dark)==4
emit('nulls',dark)
failures=[get(p) for p in sorted(Path('faults').glob('*.json'))]
if not partial:assert len(failures)==14
assert all(r['pass'] for r in failures)
emit('recovery',failures)
tracks=[]
for k in ['insert','notch','extreme','finP3']:
    for mode in ['paired','solo']:
        d=Path('diag')/k
        for i,r in enumerate(get(d/(mode+'.json'))):
            tracks.append(dict(case=k,arm=mode,idx=i,**r))
emit('lifetime',tracks)
wide=[]
for k in ['wideember_8.2_2','wideinsert_16_2.5']:
    d=Path('scale')/k
    if partial and not (d/'timeparent.json').exists():continue
    b,x=data(d,'timeparent')
    for a in ['parent','lean','solo']:
        if partial and not (d/f'time{a}.json').exists():continue
        j,y=data(d,'time'+a)
        assert b['scene']==j['scene'] and b['quality'] and j['quality']
        delta=abs(y-x)/abs(x).max(axis=0)
        row=dict(arm=a,**props(j),**cost(d,j),delta_parent=delta.max())
        if k.startswith('wideinsert'):
            ref,t=data(Path('large')/k,'ref')
            assert ref['scene']==j['scene']
            diff=abs(y-t)/abs(t).max(axis=0)
            row.update(peak_dense=diff.max(),field_misses=int((diff>1e-10).sum()),dense=ref['fields'])
        wide.append(row)
emit('scale',wide)
cpu=[]
for path in sorted(Path('cpu').glob('*/*.cpu')):
    d=path.parent
    j=get(path.with_suffix('.json'))
    tag=j['tag']
    arm=tag[5:]
    assert j['quality'] and j['fields']==lookup[j['key'],arm]['fields']
    cpu.append(dict(arm=arm,rep=int(tag[4]),**props(j),**cost(d,j),cpu_s=float(path.read_text())))
if not partial:assert len(cpu)==20
emit('cpu',cpu)
# Case-level overlap and price against measured process peaks.
lifetime=[]
for k in sorted(set(j['case'] for j in trials)):
    arms={a:[v for v in trials if v['case']==k and v['arm']==a] for a in names}
    if min(map(len,arms.values()))!=2:continue
    def mid(a):return st.median(r['rss_MiB'] for r in arms[a])
    p=lookup[k,'parent']['parts']
    lifetime.append(dict(case=k,shared=arms['parent'][0]['shared'],
        parent_MiB=mid('parent'),partner_MiB=p[1]['retained_bytes']/2**20,
        avoided_MiB=mid('parent')-mid('solo'),half_avoided_MiB=mid('parent')-mid('half'),
        lean_avoided_MiB=mid('parent')-mid('lean')))
if not partial:assert len(lifetime)==12
emit('overlap',lifetime)
