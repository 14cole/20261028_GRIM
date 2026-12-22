"""Offline comparison of compact records. Requires NumPy. Reads no external configuration."""
from pathlib import Path
import csv,json,statistics,hashlib,sys
from collections import defaultdict
import numpy as np

sys.path.insert(0,'base')
from shapes import FAMILIES
from series import series
from probe import arms
from run_audit import panel,transfer,controls
out=Path('q/results')
out.mkdir(exist_ok=True)
partial='partial' in sys.argv
med=statistics.median
families={k:f for f,p in FAMILIES.items() for k in p}
def load(file):return json.loads(Path(file).read_bytes())
def sha(y):return hashlib.sha256(np.ascontiguousarray(y).tobytes()).hexdigest()
def read(d,name):
    r=load(d/(name+'.json'))
    y=np.load(d/(name+'.npy'),allow_pickle=False)
    assert y.shape==(361,2) and np.isfinite(y).all() and sha(y)==r['fields'] and r['quality']
    return r,y

def write(name,rows):
    if not rows:
        assert partial,name
        return
    with (out/(name+'.csv')).open('w') as h:
        w=csv.DictWriter(h,list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

def err(x,y):
    peak=abs(y).max(axis=0)
    diff=abs(x-y)/peak
    s=abs(y)/peak
    seen=s>=1e-4
    ratio=x[seen]/y[seen]
    return dict(peak=diff.max(),vv=diff[:,0].max(),hh=diff[:,1].max(),field_misses=np.sum(diff>1e-10),
         db=np.max(abs(20*np.log10(abs(ratio)))),degree=np.max(abs(np.angle(ratio,deg=True))),
         weakest=s.min(),dark=np.sum(~seen),below=diff[~seen].max(initial=0))

def props(j):
    p=j['parts']
    def count(k):return sum(t.get(k) or 0 for t in p)
    return dict(dense_lists=count('dense_interaction_lists'),n=j['n'],backend=j['backend'],condition=j['condition'],rhs=j['rhs'],rank=max([t['max_rank'] or 0 for t in p]+[0]),
        coefficients=sum((t['geometry_coefficients'] or 0)/max(1,t['shared_query_targets'] or 1)for t in p),
        operator_MiB=count('retained_bytes')/2**20,saved_MiB=count('saved_bytes')/2**20,blocks=count('shared_blocks'),
        proxy=int(bool(j['proxy'])),near=j.get('near',j.get('radial',{})).get('eligible',0),fields=j['fields'])
audits=[]
def clock(d,a,rep):
    tag=a+str(rep)
    cost=load(d/(tag+'.cost'))
    j,y=read(d,tag)
    t=j['stages']
    assert cost['exit']==0 and j['arm']==a and j['mesh']
    assert len(set(j['mesh']))==1
    return dict(group=d.parts[1],case=j['case'],arm=a,rep=rep,ghz=j['ghz'],**props(j),mesh=j['mesh'][0],
        builds=len(j['mesh']),scene=j['scene'],policy=j['policy'],threads=j['threads'],budget=j['budget'],
        warnings=len(j['warnings']),wall=cost['wall'],cpu=cost['cpu'],solve=j['seconds'],
        assembly=t.get('hmatrix_assembly',t.get('operators',0)),factor=t.get('factorization',0),
        estimate=t.get('condition_estimation',0),pack=t.get('partner_pack',0)+t.get('partner_restore',0),rhs_time=t.get('rhs_compression',0),far=t.get('far_field',0),rss=j['peak']),y
def delta(s,x):
    return (x/s-1)*100 if s else None
pairs=[]
truth=series(24)
assert np.max(abs(truth-series(32))) < 1e-13
convergence=[]
for group in ('probe0','verify0','verify1','verify2','broad','project','tile','mixed','plain','retain','pec'):
    for f in sorted(Path('data',group).glob('*/ref.json')):
        d,k=f.parent,f.parent.name
        b,v=read(d,'ref')
        if k.startswith('cyl') and group=='broad':
            vv,hh=np.max(abs(v/truth-1),axis=0)
            convergence.append(dict(case=k,arm='ref',vv=vv,hh=hh))
        for a in sorted(b['comparisons']):
            j,y=read(d,a)
            for field in ['scene','mesh','n']:
                assert j[field]==b[field]
            cols=[]
            for t,u in zip(b['batches'],j['batches'],strict=True):
                assert t['shape']==u['shape'] and t['b']==u['b']
                cols.append(t['audit'][a])
            assert len(cols)==4 and sum(t['shape'][1] for t in b['batches'])==722
            e=err(y,v)
            assert e['field_misses']==b['comparisons'][a]['misses'] and e['peak']==b['comparisons'][a]['peak']
            if k.startswith('cyl') and group=='broad':
                vv,hh=np.max(abs(y/truth-1),axis=0)
                convergence.append(dict(case=k,arm=a,vv=vv,hh=hh))
            audits.append(dict(group=group,case=k,arm=a,**props(j),**e,
                phys=max(c[0] for c in cols),eq=max(c[1]for c in cols),
                phys_misses=sum(c[2] for c in cols),eq_misses=sum(c[3] for c in cols),
                mesh=b['mesh'],reference=b['fields'],scene=b['scene'],rep=j['rep'],
                solution=sha(np.array([t['x'] for t in j['batches']],'S64')),
                diagnostic_s=j['seconds'],rss=j['peak']))
write('audits',audits)
if convergence:write('convergence',convergence)
def printaudit(rows,label):
    print(label,len(rows),'phys eq field',*[sum(int(r[k])for r in rows) for k in ('phys_misses','eq_misses','field_misses')],
          'max',*[f'{max(float(r[k])for r in rows):.4g}'for k in ('phys','eq','peak','db','degree')])
prior={(r['case'],r['group'],r['arm']):r for r in csv.DictReader(open('study71/results/audits.csv'))}
crosscheck=[]
for a in audits:
    if a['group']!='broad':continue
    k=a['case']
    b=prior.get((k,'overlap','refined'),prior.get((k,'audit','repair')))
    assert b and all(a[i]==b[i]for i in ('scene','mesh','reference')),k
    crosscheck.append(dict(case=k,previous=b['arm'],same_fields=a['fields']==b['fields'],same_solution=a['solution']==b['solution'],
        previous_peak=b['peak'],new_peak=a['peak'],previous_eq=b['eq'],new_eq=a['eq'],previous_hash=b['fields'],new_hash=a['fields']))
if crosscheck:write('baseline',crosscheck)
for label in ('refined','onlycross','onlytail','middle','broad','project','tile','mixed','plain','retain','pec'):
    subset=[r for r in audits if label in (r['group'],r['arm'])]
    if subset:printaudit(subset,label)
timings=[]
for group,right in [('fit','onlycross'),('interval','adaptive'),('compressed','combined'),('auto','combined'),('large','tuned'),('quiet','tuned')]:
    for d in sorted(Path('data',group).glob('*/0')):
        k=d.parent.name
        reps=2 if group=='quiet' else 3
        if not all((d/(a+str(reps-1)+'.cost')).exists()for a in ['refined',right]):
            assert partial
            continue
        ref=Path('data','probe0' if k in ('skew400','pecnear') or group=='fit' else 'broad',k)
        b,v=read(ref,'ref')
        row=dict(group=group,case=k,candidate=right,n=b['n'])
        for a,side in [('refined','before'),(right,'after')]:
            runs=[]
            for i in range(reps):
                z,y=clock(d,a,i)
                assert all(z[f]==b[f]for f in ('mesh','scene','n')),(group,k,a)
                z.update(err(y,v),reference=b['fields'])
                timings.append(z)
                runs.append(z)
            row[side+'_backend']=runs[0]['backend']
            row[side+'_digests']=len(set(r['fields']for r in runs))
            row[side+'_peak']=max(r['peak'] for r in runs)
            for f in ('wall','cpu','assembly','factor','rss','operator_MiB','coefficients','dense_lists','rank','rhs'):
                row[side+'_'+f]=med(r[f]for r in runs)
                if side=='after':row['pct_'+f]=delta(row['before_'+f],row['after_'+f])
        pairs.append(row)
    selection=[p for p in pairs if p['group']==group]
    if not selection:continue
    print(group,len(selection),'wall cpu assembly rss')
    for f in ['wall','cpu','assembly','rss']:
        m=med(p['pct_'+f]for p in selection)
        total=[sum(p[side+'_'+f]for p in selection) for side in ['before','after']]
        print('   ',f,*(round(x,2) for x in [m,*total,delta(*total)]),sum(p['pct_'+f]<0 for p in selection))
write('timings',timings)
write('pairs',pairs)
if not partial:
    assert len(timings)==278 and len(pairs)==47 and len(audits)==105 and len(crosscheck)==34
