"""Offline comparison of compact records. Requires NumPy. Reads no external configuration."""
from pathlib import Path
import csv,json,statistics,hashlib,sys
from collections import defaultdict
import numpy as np

sys.path.insert(0,'base')
from shapes import FAMILIES
from series import series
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
    return dict(n=j['n'],backend=j['backend'],condition=j['condition'],rhs=j['rhs'],rank=max([t['max_rank'] or 0 for t in p]+[0]),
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
old={r['case']:r for r in csv.DictReader(open('frozen/results/audits.csv')) if r['arm']=='stock' and r['group']=='audit'}
convergence=[]
for group in ('audit','proj','mixed','tile','confirm','check2','overlap','proj0','proj1','margin0','margin1'):
    for f in sorted(Path('data',group).glob('*/ref.json')):
        d,k=f.parent,f.parent.name
        b,v=read(d,'ref')
        if k.startswith('cyl') and group=='audit':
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
            if k.startswith('cyl') and group=='audit':
                vv,hh=np.max(abs(y/truth-1),axis=0)
                convergence.append(dict(case=k,arm=a,vv=vv,hh=hh))
            audits.append(dict(group=group,case=k,arm=a,**props(j),**e,
                phys=max(c[0] for c in cols),eq=max(c[1]for c in cols),
                phys_misses=sum(c[2] for c in cols),eq_misses=sum(c[3] for c in cols),
                mesh=b['mesh'],reference=b['fields'],scene=b['scene'],rep=j['rep'],
                solution=sha(np.array([t['x'] for t in j['batches']],'S64')),
                boxes=j.get('panels',{}).get('accepted',0),diagnostic_s=j['seconds'],rss=j['peak']))
write('audits',audits)
if convergence:write('convergence',convergence)
def printaudit(rows,label):
    print(label,len(rows),'phys eq field',*[sum(int(r[k])for r in rows) for k in ('phys_misses','eq_misses','field_misses')],
          'max',*[f'{max(float(r[k])for r in rows):.4g}'for k in ('phys','eq','peak','db','degree')])
for arm in ['stock','native','repair']:
    u=[r for r in audits if r['arm']==arm and r['group']=='audit']
    if arm=='stock':
        u=[old[r['case']]for r in audits if r['group']=='audit' and r['arm']=='native']
        write('baseline',u)
    if u:printaudit(u,arm)
if not partial:
    for r in audits:
        if r['group']=='audit':
            for field in ('reference','scene','mesh'):assert old[r['case']][field]==r[field],(field,r['case'])
        if r['group'] in ('proj','confirm','proj0','proj1','margin0','margin1'):assert r['backend']=='cpu_hmatrix'
        if r['group'] in ('tile','check2'):assert r['backend']=='cpu_compressed'
    assert len(u)==34
clocks=[]
for group in ['automatic','compressed','paired_mixed','paired_proj','paired_tile','projection_cost']:
    for d in sorted(Path('data',group).glob('*/0')):
        cases={'automatic':'audit','compressed':'audit','projection_cost':'margin0'}
        refdir=Path('data',cases.get(group,group.replace('paired_','')),d.parent.name)
        if partial and not (refdir/'ref.json').exists():continue
        ref,v=read(refdir,'ref')
        for cost in sorted(d.glob('*.cost')):
            tag=cost.stem
            r,y=clock(d,tag[:-1],int(tag[-1]))
            assert r['mesh']==ref['mesh'] and r['n']==ref['n'] and r['scene']==ref['scene']
            clocks.append(dict(**r,reference=ref['fields'],**err(y,v)))
write('clocks',clocks)
ratios=[]
for g,k in sorted({(r['group'],r['case']) for r in clocks}):
    rows=[r for r in clocks if r['group']==g and r['case']==k]
    if len(rows)<6 and partial:continue
    names=['stock','native'] if g in ['automatic','compressed'] else ['shared','guard']
    if g=='projection_cost':names=['shared','narrow']
    arms=[[r for r in rows if r['arm']==a] for a in names]
    assert all(len(ar)==3 for ar in arms)
    a,b=arms
    report=dict(group=g,case=k,family=families.get(k,'stress'),before=names[0],after=names[1],
        identical_runs=len({r['fields']for r in a})==len({r['fields']for r in b})==1,
        field_before=max(r['peak']for r in a),field_after=max(r['peak']for r in b))
    for metric in ['wall','solve','assembly','factor','rss','cpu','estimate','operator_MiB']:
        v,w=[med([r[metric]for r in ar])for ar in arms]
        report[metric+'_A']=v
        report[metric+'_B']=w
        report[metric+'_pct']=delta(v,w)
    report['wins']=sum(x['wall']>y['wall']for x,y in zip(a,b))
    ratios.append(report)
write('paired',ratios)
for g in ['automatic','compressed']:
    u=[r for r in ratios if r['group']==g]
    if not u:continue
    print(g,len(u),sum(r['wins']for r in u),'wins of',3*len(u))
    for key in ['wall','solve','assembly','factor','rss']:
        p=[r[key+'_pct']for r in u]
        print(key,'median/min/max/total',*[round(x,2)for x in [med(p),min(p),max(p),delta(*[sum(r[key+'_'+arm]for r in u)for arm in 'AB'])]])
    print('field',*[max(r['field_'+a]for r in u)for a in ('before','after')])
