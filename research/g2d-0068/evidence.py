"""Offline comparison of compact records. Requires NumPy. Reads no external configuration."""
from pathlib import Path
import csv,json,statistics,hashlib,sys
from collections import defaultdict
import numpy as np

sys.path.insert(0,'base')
from shapes import FAMILIES
from series import series
from audit import panel,transfer,controls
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
convergence=[]
lookup={}
exact=series(24)
assert np.max(abs(series(32)-exact))<1e-13
for scope in ('audit','controls','mixed','projection','tiled'):
    for d in sorted(Path('data',scope).glob('*')):
        if not all((d/(a+'.json')).exists() for a in ['ref','stock','shared']): continue
        b,v=read(d,'ref')
        if d.name.startswith('cyl'):
            vv,hh=np.max(abs(v/exact-1),axis=0)
            convergence.append(dict(arm='dense',case=d.name,vv=vv,hh=hh))
        for a in ('stock','shared'):
            j,y=read(d,a)
            assert b['scene']==j['scene'] and b['mesh']==j['mesh'] and b['n']==j['n']
            cols=[]
            for t,u in zip(b['batches'],j['batches'],strict=True):
                assert t['shape']==u['shape'] and t['b']==u['b']
                cols.append(t['audit'][a])
            assert len(cols)==4 and sum(t['shape'][1] for t in j['batches'])==722
            e=err(y,v)
            assert e['field_misses']==b['comparisons'][a]['misses'] and e['peak']==b['comparisons'][a]['peak']
            if scope=='audit':lookup[d.name,a]=j
            if d.name.startswith('cyl'):
                vv,hh=np.max(abs(y/exact-1),axis=0)
                convergence.append(dict(arm=a,case=d.name,vv=vv,hh=hh))
            audits.append(dict(group=scope,case=d.name,arm=a,**props(j),**e,
                phys=max(c[0] for c in cols),eq=max(c[1]for c in cols),
                phys_misses=sum(c[2] for c in cols),eq_misses=sum(c[3] for c in cols),
                mesh=b['mesh'],reference=b['fields'],scene=b['scene'],
                solution=sha(np.array([t['x'] for t in j['batches']],'S64'))))
write('audits',audits)
write('series',convergence)
assert len(lookup)==68
for a in ('stock','shared'):
    u=[r for r in audits if r['arm']==a and r['group']=='audit']
    print(a,len(u),'physical,eq,field',*[sum(int(r[k]) for r in u) for k in ('phys_misses','eq_misses','field_misses')],
        'max',*[f'{max(r[k] for r in u):.5g}' for k in ('phys','eq','peak','db','degree')])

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
clocks=[]
refs=[]
direct=[]
series_rows=[]
def timing(d,rep,check=False):
    def path(a):
        if d.parts[1]=='range':
            for section in ['range','retry','finish']:
                z=Path('data',section,d.parts[2],d.parts[3])
                if (z/(a+str(rep)+'.cost')).exists():return z
        return d
    if any(not (path(a)/(a+str(rep)+'.cost')).exists() for a in ('stock','shared')):return
    b,x=clock(path('stock'),'stock',rep)
    j,y=clock(path('shared'),'shared',rep)
    for k in ('case','ghz','mesh','scene','threads','budget','policy','n'):
        assert b[k]==j[k],(d,k)
    for row,v in [(b,x),(j,y)]:
        row['source']=row['group']
        row['group']=d.parts[1]
        k=row['case']
        f=int(row['ghz'])
        target=None
        if row['group']=='range' and (f<=3 or (f==10 and k!='airfoil')):
            if k=='airfoil' or f==10:
                if Path(f'data/direct/{k}/{f}/stock0.cost').is_file():
                    target,u=clock(Path(f'data/direct/{k}/{f}'),'stock',0)
                    if row['arm']=='stock':refs.append(target)
            else:
                ref=Path(f'data/controls/test_{k}_{f}')
                if (ref/'ref.json').is_file():target,u=read(ref,'ref')
        if row['group'] in ('automatic','compressed','scaling'):
            target,u=read(Path('data/audit',k),'ref')
        if target:
            assert row['mesh']==target['mesh'] and row['n']==target['n'],(d,rep,row['arm'])
            direct.append(dict(group=row['group'],case=k,ghz=row['ghz'],n=row['n'],rep=rep,arm=row['arm'],
                          reference=target['fields'],**err(v,u)))
    if check:
        for row in (b,j):
            t=lookup[row['case'],row['arm']]
            assert t['mesh']==row['mesh'] and t['fields']==row['fields'],(d,rep,row['arm'])
    m=dict(group=b['group'],case=b['case'],ghz=b['ghz'],rep=rep,n=b['n'],stock=b['backend'],shared=j['backend'])
    for k in ['wall','solve','cpu','rss','assembly','factor','operator_MiB','coefficients']:
        m[k]=delta(b[k],j[k])
    m.update(err(y,x))
    clocks.extend((b,j))
    pairs.append(m)
for group in ['compressed','automatic','range','scaling']:
    for d in sorted(Path('data',group).glob('*/*')):
        for rep in range(3):
            timing(d,rep,check=group=='compressed')
write('clocks',clocks)
write('pairs',pairs)
from breadth import comparisons
cases,summary,sensitivity=comparisons(clocks,pairs,families,panel)
write('cases',cases)
write('families',summary)
write('sensitivity',sensitivity)
scaling=[]
for k in panel[1::2]:
    d=[p for p in pairs if p['group']=='scaling' and p['case']==k]
    if len(d)!=3:continue
    times=[r for r in clocks if r['group']=='scaling' and r['case']==k]
    fields=[r for r in direct if r['group']=='scaling' and r['case']==k]
    scaling.append(dict(case=k,family=families[k],wall=med(t['wall'] for t in d),rss=med(t['rss'] for t in d),
                        faster=sum(t['wall']<0 for t in d),**{a+'_peak':max(t['peak'] for t in fields if t['arm']==a)
                                                         for a in ('stock','shared')},
                        **{a+'_bitwise':sum(t['fields']==lookup[k,a]['fields'] for t in times if t['arm']==a)
                           for a in ('stock','shared')}))
write('scaling',scaling)
print('complete timing cases',len(cases),'faster',sum(r['wall']<0 for r in cases))
for r in sensitivity:
    if r['selection']=='all':print(r)
write('vs_dense',direct)
write('references',refs)
failed=[]
for file in sorted(Path('data').glob('*/*/*/*.failed')):
    _,group,k,ghz,arm=file.parts
    cause=file.with_suffix('.log').read_text().splitlines()[-1]
    assert cause.startswith('MemoryError:') and '/' not in cause
    failed.append(dict(group=group,case=k,ghz=ghz,arm=arm.split('.')[0][:-1],**load(file),reason=cause))
if failed:write('admission',failed)
for k in ['airfoil','duet','mantle']:
    for a in ('stock','shared'):
        r=[t for t in clocks if t['group']=='range' and t['arm']==a and t['case']==k]
        if len(r)!=10:
            assert partial,(k,len(r))
            continue
        assert sorted(t['ghz'] for t in r)==list(range(1,11))
        limited=[t for t in failed if t['case']==k and t['arm']==a]
        m=dict(case=k,arm=a,low_n=min(t['n'] for t in r),high_n=max(t['n'] for t in r),
            peak=max(t['rss'] for t in r),admission_misses=len(limited),failed_wall=sum(t['wall'] for t in limited))
        for col in ['wall','cpu','solve','assembly','factor','estimate','rhs_time','far','pack']:
            m[col]=sum(t[col] for t in r)
        series_rows.append(m)
write('sweeps',series_rows)
warm=[]
for d in sorted(Path('data/warm').glob('*')):
    if not all((d/(a+'.wall')).is_file() for a in ('stock','shared')):continue
    for a in ('stock','shared'):
        j=load(d/(a+'.json'))
        v=np.load(d/(a+'.npy'),allow_pickle=False)
        if a=='stock':
            w=v
            base=j
        assert j['mesh']==base['mesh'] and len(j['details'])==3 and v.shape==(3,361,2)
        for r,h,y,z in zip(j['details'],base['details'],v,w,strict=True):
            assert r['n']==h['n'] and r['fields']==sha(y)
            f=int(r['f'])
            b,t=read(Path(f'data/controls/test_{d.name}_{f}'),'ref')
            same=(b['mesh'] in j['mesh'] and b['n']==r['n'])
            warm.append(dict(case=d.name,arm=a,**r,total_wall=float((d/(a+'.wall')).read_text()),rss=j['peak'],
                        total_solve=j['seconds'],mesh=b['mesh'] if same else '',vs_main=err(y,z)['peak'],
                        **(err(y,t) if same else {})))
write('requests',warm)
phy=[]
for js in sorted(Path('data/phy').glob('*.json')):
    r=load(js)
    key,arm=js.stem.split('-')
    phy.append(dict(case=key,arm={'both':'shared','ref':'dense'}.get(arm,arm),n=r['n'],backend=r['backend'],
           reciprocity=max(r['reciprocity']),min_ratio=min(r['scatter_extinction_min']),max_ratio=max(r['scatter_extinction_max']),
           **r.get('vs_ref',{})))
write('bistatic',phy)
dark=[]
for js in sorted(Path('data/deep').glob('null-*.json')):
    r=load(js)
    key=r['case']
    arr=np.load(js.parent/key/(r['method']+r['mode']+'.npy'),allow_pickle=False)
    ref=np.load(js.parent/key/'stockdense.npy',allow_pickle=False)
    assert sha(arr)==r['digest'] and sha(ref)==r['reference']
    peak=np.max(abs(ref),axis=1,keepdims=True)
    test=abs(ref)/peak<1e-4
    below=abs(arr-ref)/peak
    assert np.count_nonzero(test)==r['dark'] and below[test].max()==r['max_dark']
    dark.append(dict(arm='dense' if r['mode']=='dense' else 'shared' if r['method']=='both' else 'stock',
                     **r,dark_misses=sum(below[test]>1.75e-11)))
write('nulls',dark)
import re
suites=[]
for a in ['stock','shared']:
    log=Path('logs',a+'-suite')
    if not log.exists():continue
    data=log.read_text()
    m=re.search(r'Ran (\d+) tests in ([0-9.]+)s',data)
    if not m and partial:continue
    assert m and data.strip().endswith('OK')
    suites.append(dict(arm=a,passed=m[1],seconds=m[2]))
write('suite',suites)
ep=[]
for k in ['duet','mantle']:
    ref=Path('data/direct')/k/'10'
    d=Path('data')/('endpoint' if k=='duet' else 'segmented')/k/'10'
    if not (ref/'stock0.cost').exists():continue
    b,t=clock(ref,'stock',0)
    probe=load(ref/'stock0.batches')
    for a in ('stock','shared'):
        j,v=read(d,a)
        assert b['mesh']==j['mesh'][0] and b['scene']==j['scene'] and b['n']==j['n']
        batches=load(d/(a+'.batches'))
        assert sum(p['shape'][1] for p in probe)==722
        for r,c in zip(probe,batches,strict=True):
            assert r['b']==c['b'] and r['shape']==c['shape']
        ep.append(dict(case=k,arm=a,capture_seconds=j['seconds'],batch=max(p['shape'][1] for p in probe),batches=len(probe),**props(j),**err(v,t),mesh=b['mesh'],reference=b['fields'],
                phys=max(p[a]['phys'] for p in probe),eq=max(p[a]['eq'] for p in probe),
                phys_misses=sum(p[a]['phys_misses']for p in probe),eq_misses=sum(p[a]['eq_misses']for p in probe)))
write('endpoints',ep)
