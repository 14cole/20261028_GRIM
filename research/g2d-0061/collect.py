"""Audit only data files created by the local runner. Display every miss."""
from pathlib import Path
from statistics import median
from csv import DictWriter
import sys,json,hashlib
import numpy as np
from shapes import FAMILIES,CASES
from series import series
root,out=map(Path,sys.argv[1:3])
out.mkdir(parents=True,exist_ok=True)
def read(path):return json.loads(path.read_bytes())
def csv(name,rows):
    if not rows:return
    with (out/(name+'.csv')).open('w',newline='') as f:
        w=DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def digest(x):return hashlib.sha256(np.ascontiguousarray(x).tobytes()).hexdigest()
def array(p):
    x=np.load(p.with_suffix('.npy'),allow_pickle=False)
    assert x.shape==(361,2) and np.isfinite(x).all() and digest(x)==read(p)['fields']
    return x
def fields(x,y):
    rel=abs(x-y)/abs(y).max(axis=0)
    ok=abs(y)>=1e-4*abs(y).max(axis=0)
    ratio=x[ok]/y[ok]
    return dict(vv=float(rel[:,0].max()),hh=float(rel[:,1].max()),field_misses=int((rel>1e-10).sum()),
        db=float(abs(20*np.log10(abs(ratio))).max()),phase=float(abs(np.angle(ratio,deg=True)).max()),
        below=int((~ok).sum()),weak_max=float(rel[~ok].max(initial=0)))
def meta(p):
    a=read(p)
    q=a['parts']
    assert a['quality']
    return dict(case=a['key'],arm=a['arm'],seed_offset=a['rep'],n=a['n'],backend=a['backend'],
          proxy=int(bool(a['proxy'])),radial=a['radial'].get('eligible',0),stream=a['panels'].get('accepted',0),
          cond=a['condition'],maxrank=max([0]+[x['max_rank'] or 0 for x in q]),
          retained_mib=sum((x['retained_bytes'] or 0) for x in q)/2**20,
          coefficients=sum((x['geometry_coefficients'] or 0)/max(1,x['shared_query_targets'] or 1) for x in q),
          sampled=max([0]+[x['sampled_row_error'] or 0 for x in q]),rhs_factor=a['rhs'],field_sha256=a['fields'])
def perf(p):
    a=read(p)
    st=a['stages']
    return dict(wall=float(p.with_suffix('.wall').read_text()),solver=a['seconds'],assembly=st.get('compressed_assembly',st.get('operators',0)),factor=st.get('factorization',0),rss=a['peak'])
audits=[];convergence=[];errors=[]
for folder in ['raw','seed1','seed2','auto']:
    for p in sorted((root/folder).glob('*/ref.json')):
        d=read(p)
        y=array(p)
        assert sum(b['shape'][1] for b in d['batches'])==722
        for a in list(d['comparisons'])+['ref']:
            arm=p.with_name(a+'.json')
            m=meta(arm)
            x=array(arm)
            if a!='ref':
                assert read(arm)['mesh']==d['mesh'] and read(arm)['scene']==d['scene']
                stats=np.array([b['audit'][a] for b in d['batches']])
                ab=fields(x,y)
                assert np.isclose(max(ab['vv'],ab['hh']),d['comparisons'][a]['peak'],atol=0)
                audits.append(dict(run=folder,**m,physical=max(stats[:,0]),eq=max(stats[:,1]),physical_misses=int(stats[:,2].sum()),
                     eq_misses=int(stats[:,3].sum()),**ab,mesh_sha256=d['mesh']))
                for i,j in zip(*np.nonzero(abs(x-y)>abs(y).max(axis=0)*1e-10)):
                    errors.append(dict(run=folder,case=d['key'],arm=a,angle=int(i),pol=('VV','HH')[j],error=float(abs(x-y)[i,j]/abs(y[:,j]).max())))
            if d['key'].startswith('cyl') and folder=='raw':
                exact=series(24)
                assert max(abs(exact-series(32)))<1e-13
                v,h=np.max(abs(x/exact-1),axis=0)
                convergence.append(dict(case=d['key'],arm=a,VV=v,HH=h))
csv('audits',audits);csv('series',convergence);csv('field-misses',errors)
raw=[];pairs=[];bycase=[]
for key in CASES:
    new=[]
    for i in range(3):
        pair=[]
        for a in ['stock','both']:
            p=root/'timing'/key/f'time{a}{i}.json'
            if not p.exists():continue
            sm=root/'raw'/key/(a+'.json')
            m=meta(p)
            if sm.exists():assert m['field_sha256']==read(sm)['fields'],(key,a)
            r=perf(p)
            raw.append(dict(rep=i,**m,**r))
            pair.append(r)
        if len(pair)==2:
            delta={k:100*(pair[1][k]/pair[0][k]-1) for k in pair[0] if pair[0][k]}
            pairs.append(dict(case=key,rep=i,**delta))
            new.append(delta)
    if len(new)==3:
        bycase.append(dict(case=key,family=next(k for k,v in FAMILIES.items() if key in v),wins=sum(x['wall']<0 for x in new),
               **{k:median(p[k] for p in new) for k in new[0]}))
csv('timing',raw);csv('paired-percent',pairs);csv('case-percent',bycase)
if len(bycase)==len(CASES):
    byfam=[]
    for f in FAMILIES:
        xy=[v for v in bycase if v['family']==f]
        byfam.append(dict(family=f,**{k:median(m[k] for m in xy) for k in ['wall','rss','assembly','factor','solver']}))
    csv('family-percent',byfam)
    def balanced(rows):
        return median(median(v['wall'] for v in rows if v['family']==f) for f in {v['family'] for v in rows})
    d=dict(balanced=balanced(bycase),cases=median(x['wall'] for x in bycase),without_foil=balanced([v for v in bycase if v['case']!='foil']),
           transfer=balanced(bycase[1::2]),wins=sum(v['wins'] for v in bycase),rss=median(v['rss'] for v in byfam),
           without={f:balanced([v for v in bycase if v['family']!=f]) for f in FAMILIES})
    (out/'sensitivity.json').write_text(json.dumps(d,indent=2,sort_keys=True)+'\n')
    print(d)
for arm in ('both','stock','far','near'):
    rows=[r for r in audits if r['run']=='raw' and r['arm']==arm]
    print(arm,len(rows),*[sum(x[k] for x in rows) for k in ('physical_misses','eq_misses','field_misses')],[(r['case'],r['eq_misses'],r['field_misses']) for r in rows if r['eq_misses'] or r['field_misses']])
for folder in ('scaling','second'):
    scaled=[]
    for p in sorted((root/folder).glob('*/timestock0.json')):
        c=p.with_name('timeboth0.json')
        if not c.exists():continue
        assert read(c)['scene']==read(p)['scene']
        for arm in (p,c):scaled.append(dict(**meta(arm),**perf(arm),**fields(array(arm),array(p))))
    csv(folder,scaled)
observed=[]
for p in sorted((root/'phy').glob('*.json')):
    r=read(p)
    k,arm=p.stem.split('-')
    v=r.get('vs_ref',{})
    observed.append(dict(case=k,arm=arm,n=r['n'],backend=r['backend'],proxy=r['proxy'],reciprocity=max(r['reciprocity']),
                  min_energy=min(r['scatter_extinction_min']),max_energy=max(r['scatter_extinction_max']),
                  vs_dense=v.get('peak',0),db=v.get('db',0),phase=v.get('phase',0)))
csv('physics',observed)
separate=[];joined=[]
for key in CASES[::2]:
    for i in range(3):
        row=[]
        for a in ('near','both'):
            p=root/'incremental'/key/f'time{a}{i}.json'
            if not p.exists():continue
            m=meta(p)
            assert m['field_sha256']==read(root/'raw'/key/(a+'.json'))['fields']
            sep=perf(p)
            row.append(sep)
            separate.append(dict(rep=i,**m,**sep))
        if len(row)==2:joined.append(dict(case=key,rep=i,**{k:100*(row[1][k]/row[0][k]-1) for k in row[0]}))
csv('incremental-raw',separate);csv('incremental-percent',joined)
if joined:
    print('Incremental',len(joined),sum(x['wall']<0 for x in joined),median(median(v['wall'] for v in joined if v['case']==key) for key in set(v['case'] for v in joined)))
dark=[]
for p in sorted((root/'nulls').glob('null-*.json')):
    d=read(p)
    assert d['reference']==read(p.with_name('null-'+d['case']+'-stock-dense.json'))['digest']
    dark.append(d)
csv('nulls',dark)
