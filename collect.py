"""Reconcile captures and timed runs, check field and coefficient digests, emit compact CSV."""
import csv,json,math,sys
from pathlib import Path
from statistics import median
from compare import study,trial,np
from shapes import CASES,FAMILIES
out=study/'results'
run=study/'work'
def read(f):
    return json.loads(f.read_bytes())
def dump(name,rows):
    with (out/(name+'.csv')).open('w',newline='') as stream:
        dest=csv.DictWriter(stream,list(rows[0]),lineterminator='\n')
        dest.writeheader()
        dest.writerows(rows)
def quantities(r):
    parts=r['parts']
    assert r['quality'] and r['backend']=='cpu_hmatrix' and len(parts)==2
    assert r['threads'] in (1,2)
    count=max(p['shared_query_targets'] for p in parts)
    t=r['stages']
    return dict(scene=r['scene'],threads=r['threads'],solver=r['seconds'],assembly=t['hmatrix_assembly'],operators=t.get('operators',0.),
                factor=t['factorization'],peak_MiB=r['peak'],rank=max(p['max_rank']for p in parts),
                retained_MiB=sum(p['retained_bytes']for p in parts)/2**20,
                queries=sum(p['geometry_coefficients']for p in parts)//count,targets=count,
                sample=max(p['sampled_row_error']for p in parts),condition=r['condition'],rhs=r['rhs'])
def load(d,arm):
    rec=read(d/(arm+'.json'))
    x=np.load(d/(arm+'.npy'),allow_pickle=False)
    assert rec['quality'] and x.shape==(361,2) and np.isfinite(x).all() and rec['fields']==trial.sha(x)
    assert [b['shape']for b in rec['batches']]==[[rec['n'],j]for j in [256,105]*2]
    return rec,x
def audit(key,ref):
    d=run/key
    r,y=load(d,ref)
    for arm,claim in r['comparisons'].items():
        s,x=load(d,arm)
        assert s['mesh']==r['mesh'] and s['scene']==r['scene']
        errors=[]
        for i,(b,c) in enumerate(zip(s['batches'],r['batches'])):
            a=np.load(d/(arm+'-x%d.npy'%i),allow_pickle=False,mmap_mode='r')
            assert b['b']==c['b'] and trial.sha(a)==b['x']
            errors.append(c['audit'][arm])
        assert trial.compare(x,y)==claim
        p,q,m,n=zip(*errors)
        counts=s['events']
        fam=next((name for name,cases in FAMILIES.items() if key in cases),'additional')
        yield dict(key=key,family=fam,arm=arm,n=s['n'],**quantities(s),**claim,
                physical=max(p),eq=max(q),p_miss=sum(m),eq_miss=sum(n),
                joint=counts.get('attempts',0),fused=counts['chunks'],far_lists=counts['lists'],
                initial=counts['initial'],original=counts['stock_initial'],
                mesh=s['mesh'],fields=s['fields'],dense=r['fields'])
def time_record(group,key,j,arm):
    k=group=='material'
    d=(study.parent/'lab'/'work' if k else run)/key
    name=('time'+str(j+1) if k else 'time'+group+str(j))+arm
    r=read(d/(name+'.json'))
    ctrl=read(d/(arm+'.json'))
    assert all(r[q]==ctrl[q] for q in ['seeds','n','quality','scene','fields','parts','rhs','backend'])
    return dict(group=group,key=key,pair=j+1,arm=arm,n=r['n'],fields=r['fields'],
                wall=float((d/(name+'.wall')).read_text()),**quantities(r))
def extra(k,arm):
    d=run/k
    a,x=load(d,'base')
    r,y=load(d,arm)
    assert a['mesh']==r['mesh'] and a['scene']==r['scene']
    diffs=[]
    for j,(b,c) in enumerate(zip(a['batches'],r['batches'])):
        assert b['b']==c['b']
        u,v=[np.load(d/(p+'-x%d.npy'%j),mmap_mode='r',allow_pickle=False)for p in ['base',arm]]
        assert trial.sha(u)==b['x'] and trial.sha(v)==c['x']
        diffs.append(float((np.max(abs(u-v),axis=0)/np.max(abs(u),axis=0)).max()))
    return dict(key=k,arm=arm,n=a['n'],**quantities(r),**trial.compare(y,x),
                x_peak=max(diffs),fused=r['events']['chunks'],mesh=a['mesh'],fields=r['fields'],stock=a['fields'])
def collect(final):
    rows=[]
    for key in CASES+['freshstrips','smallcards','fansmall','cyl384','cyl768']:
        ref='newref' if key in ('ramp','strips') else 'dense'
        if not final and not (run/key/(ref+'.json')).exists():continue
        rows.extend(audit(key,ref))
    dump('audits',rows)
    for arm in ('base','lean','adj','joint','dual','together'):
        data=[v for v in rows if v['arm']==arm]
        if data:
            print(arm,len(data),*[max(r[key]for r in data) for key in ['physical','eq','peak']],
                  *[sum(r[key]for r in data) for key in ['p_miss','eq_miss','misses']])
    series=[]
    for key,arm in [('cards','together'),('fan','together'),('shell','radial')]:
        if not final and not (run/key/(arm+'.json')).exists():continue
        for a in ('base',arm):series.append(extra(key,a))
    if series:dump('scale',series)
    times=[]
    summaries=[]
    checks=[]
    for k in ['fancheck','order2']:
        if not final and not (run/k/'dense_0_1.json').exists():continue
        checks.extend(audit(k,'dense_0_1'))
    if checks:dump('stress',checks)
    for group,keys,arms in [
        ('material',['magnetic','skew3750'],['base','radial']),
        ('share',['ramp','smallcards','strips','freshstrips'],['base','radial','dual','together']),
        ('large',['cards'],['base','together']),
        ('far',CASES,['base','lean','adj'])]:
        for k in keys:
            try:trials=[[time_record(group,k,j,a)for a in arms]for j in range(3)]
            except FileNotFoundError:
                if final:raise
                continue
            times.extend(item for pair in trials for item in pair)
            for i,a in enumerate(arms[1:],1):
                metrics={}
                for col in ('wall','solver','assembly','operators','factor','peak_MiB','retained_MiB','queries','rank'):
                    rel=[100*(p[i][col]/p[0][col]-1) for p in trials if p[0][col]>0]
                    if col=='wall':
                        metrics['wins']=sum(t<0 for t in rel)
                        metrics['low'],metrics['high']=min(rel),max(rel)
                    metrics[col]=median(rel) if rel else 0.
                print(group,k,a,*(round(metrics[col],2) for col in ('wall','assembly','peak_MiB','queries','wins')))
                summaries.append(dict(group=group,key=k,arm=a,**metrics))
    dump('timings',times)
    dump('paired',summaries)
if __name__=='__main__':collect('--partial' not in sys.argv)
