"""Generate data-only reports. A partial invocation is for local inspection only."""
from validate import panel,transfer,controls
from pathlib import Path
import numpy as np,csv,hashlib,json,sys,statistics as st
sys.path.insert(0,'base')
from series import series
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
def packing(j):
    def total(k):return sum(x.get(k) or 0 for x in j['parts'])
    return dict(blocks=total('shared_blocks'),saved_MiB=total('saved_bytes')/2**20,
                packed_from_MiB=total('logical_bytes')/2**20)
def work(j):
    return tuple((t['shared_query_targets'],t['geometry_coefficients'],t['max_rank'],t['retained_bytes'],
                  t['dense_interaction_lists']) for t in j['parts'])
def summary(j,a):
    return dict(arm=a,**props(j),**packing(j))
def digest(batches,key):
    return hashlib.sha256(''.join(t[key] for t in batches).encode()).hexdigest()
exact=series(24)
assert abs(exact-series(32)).max()<1e-13
accuracy=[]
conv=[]
lookup={}
for k in panel+transfer+controls:
    base=Path('checked' if k in controls else 'audit')/k
    for run,names,seed in [('audit',['parent','early','late'],0)]*(k not in controls)+[
        ('checked',(['parent'] if k in controls else [])+['shared'],0)]+[
        ('repeat',['parent','shared'],1)]*(k in ['prism','insert','stack','extreme']):
        home=Path(run)/k
        if partial and not (home/'ref.json').exists():continue
        parent,pfield=data(home if seed else base,'parent')
        b,v=data(home,'ref')
        for a in names:
            j,y=data(home,a)
            assert j['mesh']==b['mesh']==parent['mesh'] and j['scene']==b['scene']==parent['scene']
            columns=[]
            for r,c in zip(j['batches'],b['batches'],strict=True):
                assert r['b']==c['b'] and r['shape']==c['shape']
                columns.append(c['audit'][a])
            assert len(columns)==4 and sum(t['shape'][1] for t in j['batches'])==722
            comp=b['comparisons'][a]
            diff=abs(y-v)/abs(v).max(axis=0)
            assert diff.max()==comp['peak'] and np.count_nonzero(diff>1e-10)==comp['misses']
            accuracy.append(dict(threads=j['threads'],rep=seed,**summary(j,a),**comp,physical=max(c[0] for c in columns),
                equilibrated=max(c[1] for c in columns),physical_misses=sum(c[2] for c in columns),
                eq_misses=sum(c[3] for c in columns),mesh=j['mesh'],reference=b['fields'],
                rhs_sha=digest(j['batches'],'b'),solution_sha=digest(j['batches'],'x'),
                same_fields=j['fields']==parent['fields'],same_batches=j['batches']==parent['batches'],
                same_work=work(j)==work(parent),delta_parent=float(np.max(abs(y-pfield)/abs(pfield).max(axis=0)))))
            if not seed:lookup[k,a]=j
            if k.startswith('cyl'):
                for label,s in [(a,y)]+([('dense',v)] if a=='parent' else []):
                    vv,hh=abs(s/exact-1).max(axis=0)
                    conv.append(dict(arm=label,case=k,VV=vv,HH=hh))
emit('accuracy',accuracy)
emit('series',conv)
for a in ['parent','early','late','shared']:
    g=[r for r in accuracy if r['arm']==a]
    if g:print(a,len(g),sum(r['same_fields'] and r['same_batches'] and r['same_work'] for r in g),
          sum(r['blocks']>0 for r in g),*[f'{max(r[key] for r in g):.4g}' for key in ['physical','equilibrated','peak','db','phase']])
surveys=[]
for d in sorted(Path('scan').iterdir()):
    j=get(d/'timescan.json')
    assert j['fields']==lookup[d.name,'parent']['fields']
    surveys.append(dict(case=d.name,fields=j['fields'],**get(d/'survey.json')))
emit('survey',surveys)
def clock(d,a,r):
    tag='time'+str(r)+a
    j=get(d/(tag+'.json'))
    t=j['stages']
    return j,dict(rep=r,**summary(j,a),**cost(d,j),cpu_s=float((d/(tag+'.cpu')).read_text()),
               packing_s=t.get('partner_pack',0),restoring_s=t.get('partner_restore',0))
times=[]
medians=[]
for d in sorted(Path('timing').iterdir()):
    k=d.name
    pair=[]
    if partial and (len(list(d.glob('*.cpu')))<6 or (k,'shared') not in lookup):continue
    for r in range(3):
        for a in ['parent','shared']:
            j,row=clock(d,a,r)
            assert j['fields']==lookup[k,a]['fields'] and work(j)==work(lookup[k,a])
            pair.append(row)
    times+=pair
    m=dict(case=k,blocks=pair[1]['blocks'],saved_MiB=pair[1]['saved_MiB'])
    for col in ['solver_s','wall_s','cpu_s','rss_MiB','assembly_s','factor_s','packing_s','restoring_s']:
        x,y=[st.median(row[col] for row in pair if row['arm']==a) for a in ('parent','shared')]
        m['parent_'+col]=x
        m['shared_'+col]=y
        if x:m[col+'_pct']=100*(y/x-1)
    medians.append(m)
emit('timing',times)
emit('medians',medians)
scale=[]
for d in sorted(Path('scale').iterdir()):
    k=d.name
    p,u=data(d,'time0parent')
    for a in ['parent','early','late','shared']:
        if partial and not (d/f'time0{a}.cpu').exists():continue
        j,row=clock(d,a,0)
        _,v=data(d,'time0'+a)
        assert j['fields']==p['fields'] and work(j)==work(p)
        if k.startswith('wideinsert'):
            dense,z=data(Path('large')/k,'ref')
            assert dense['scene']==p['scene']
            row.update(peak_vs_dense=(abs(v-z)/abs(z).max(axis=0)).max(),reference=dense['fields'])
        scale.append(row)
emit('scale',scale)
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
faults=[get(p) for p in sorted(Path('inject').glob('*.json'))]
emit('faults',faults)
press=[]
previous={(r['case'],r['arm']):r['fields'] for r in csv.DictReader(open('orig/results/accuracy.csv'))}
for p in sorted(Path('pressure').glob('*.json')):
    r=get(p)
    r.pop('reason',None)
    r['issued']=' '.join(map(str,r['issued']))
    if 'error' not in r:
        target={1:{128:'combo',256:'solo'},2:{128:'half',256:'parent'}}[r['paired']][r['requested']]
        r['matched_to']=target
        r['prior_hash']=previous[r['case'],target]
        r['same_fields']=r['prior_hash']==r['fields']
    press.append(r)
emit('pressure',press)
single=[]
for d in sorted(Path('single').glob('*')):
    for r in [0,1]:
        for a in ['parent','shared']:
            if partial and not (d/f'time{r}{a}.cpu').exists():continue
            j,row=clock(d,a,r)
            assert j['fields']==lookup[d.name,a]['fields'] and work(j)==work(lookup[d.name,a])
            single.append(row)
emit('single',single)
if not partial:
    assert [len(t) for t in [accuracy,conv,surveys,times,medians,scale,ph,dark,faults,press,single]]==[132,15,12,72,12,8,8,4,9,12,16]
cross=[]
for d in sorted(Path('cross').glob('*')):
    k=d.name
    for r in [0,1]:
        for i,a in enumerate(('parent','shared')):
            if partial and not (d/f'time{r}{a}.cpu').exists():continue
            j,row=clock(d,a,r)
            _,v=data(d,j['tag'])
            p,u=data(Path('scale')/k,'time0parent')
            assert j['scene']==p['scene'] and j['fields']==p['fields'] and work(j)==work(p)
            row['lane']=i^r
            cross.append(row)
emit('cross',cross)
if not partial:assert len(cross)==8
