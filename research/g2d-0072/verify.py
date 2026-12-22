"""Offline checks of the evidence and the comparisons. Uses only the standard library."""
from pathlib import Path
from collections import Counter,defaultdict
from statistics import median
from math import isclose,isfinite
from hashlib import sha256
import json,csv
if not __debug__:raise RuntimeError('Use Python without -O')
root=Path(__file__).resolve().parent
results=root/'results'
lines=(root/'SHA256SUMS').read_text().splitlines()
listed=[line.split('  ',1)[1] for line in lines]
assert len(listed)==len(set(listed)) and {'README.md','report.py','verify.py','results/timings.csv'}<=set(listed)
for line in lines:
    expected,path=line.split('  ',1)
    p=(root/path).resolve()
    assert root in p.parents and sha256(p.read_bytes()).hexdigest()==expected,path
def rows(name,n):
    with (results/(name+'.csv')).open() as f:
        records=list(csv.DictReader(f))
    assert len(records)==n,name
    return records
def load(name):return json.loads((results/(name+'.json')).read_text())
def most(s,k):return max(float(r[k])for r in s)
def total(s,k):return sum(int(r[k])for r in s)
def nonnegative(s,*keys):
    for r in s:
        for k in keys:assert isfinite(float(r[k])) and float(r[k])>=0,(k,r['case'])
a=rows('audits',105)
assert Counter(r['group']for r in a)==dict(probe0=16,verify0=12,verify1=8,verify2=8,broad=34,project=7,tile=6,mixed=2,retain=4,plain=6,pec=2)
nonnegative(a,'eq','phys','peak','db','degree','below')
for arm,count,miss in [('onlycross',18,0),('refined',18,0),('middle',4,71),('onlytail',4,137),('combined',50,0),('tuned',11,0)]:
    s=[r for r in a if r['arm']==arm]
    assert len(s)==count and total(s,'field_misses')==miss
    assert total(s,'eq_misses')==total(s,'phys_misses')==0
    assert max(most(s,'eq'),most(s,'phys'))<=1e-12
    assert most(s,'db')<=1e-5 and most(s,'degree')<=1e-5 and most(s,'below')<=1.75e-11
    print(arm,count*722,'columns. Max physical, equilibrated, field',*(format(most(s,k),'.4g') for k in ['phys','eq','peak']),'field misses',miss)
    if miss==0:assert most(s,'peak')<=1e-10
assert len({(r['case'],r['group'],r['arm'])for r in a})==len(a)
ref={(r['case'],r['rep']):(r['mesh'],r['scene'],r['reference'])for r in a}
assert all(ref[r['case'],r['rep']]==(r['mesh'],r['scene'],r['reference'])for r in a)
b=rows('baseline',34)
assert {r['new_hash']for r in b}=={r['fields']for r in a if r['group']=='broad'}
t=rows('timings',278)
nonnegative(t,'wall','cpu','peak','db','degree','rss')
assert total(t,'field_misses')==0 and most(t,'peak')<=1e-10
assert most(t,'db')<=1e-5 and most(t,'degree')<=1e-5 and most(t,'below')<=1.75e-11
samples=defaultdict(list)
for r in t:
    assert ref[r['case'],'0']==(r['mesh'],r['scene'],r['reference'])
    samples[r['group'],r['case'],r['arm']].append(r)
assert len(samples)==94
p=rows('pairs',47)
for r in p:
    for label,arm in [('before','refined'),('after',r['candidate'])]:
        s=samples[r['group'],r['case'],arm]
        assert sorted(x['rep']for x in s)==(['0','1'] if r['group']=='quiet' else ['0','1','2'])
        for key in ('wall','cpu','rss','assembly','factor','coefficients','rank','dense_lists','operator_MiB','rhs'):
            assert median(float(x[key])for x in s)==float(r[label+'_'+key])
for g,count in [('auto',16),('compressed',16),('fit',4),('interval',6),('large',3),('quiet',2)]:
    s=[r for r in p if r['group']==g]
    assert len(s)==count
    for key in ('wall','cpu','assembly','rss'):
        x,y=[sum(float(r[side+'_'+key])for r in s)for side in ['before','after']]
        print(g,key,'sum of per-case medians %+.2f%%, median change %+.2f%%'%(100*(y/x-1),median(float(r['pct_'+key]) for r in s)))
f=rows('farbench',48)
for r in f:
    same=[z for z in f if all(z[k]==r[k]for k in ('order','ops','geometry'))]
    assert len(same)==4 and len(set(z['digest']for z in same))==1
    trials=list(map(float,r['trials'].split()))
    assert len(trials)==5 and isclose(median(trials),float(r['median']),abs_tol=6e-9)
j=load('checks')
assert j['interval']['probes']==j['interval']['threaded']==768 and j['interval']['independent']==60
assert max(j['interval'][key]for key in ['series64','stock_relative'])<2e-12
assert j['far']['cases']==j['far']['threaded']==630
assert list(load('partial').values())==[72]*6
c=rows('convergence',6)
for arm in ('ref','combined'):
    for k in ('vv','hh'):
        seq=sorted(float(r[k])for r in c if r['arm']==arm)
        assert len(seq)==3 and all(3.8<y/x<4.2 for x,y in zip(seq,seq[1:]))
n=rows('nulls',4)
h=rows('physics',8)
assert total(n,'dark')>0 and most(n,'max_dark')<=1.75e-11
for s in (n,h):
    assert most(s,'peak')<=1e-10 and max(most(s,'db'),most(s,'phase'))<=1e-5
r=rows('resources',3)
assert r[0]['error']=='MemoryError' and r[1]['returned']=='cpu_compressed' and float(r[1]['peak'])<1e-10 and r[2]['error']=='KeyboardInterrupt'
s=rows('suite',1)[0]
assert s['count']=='188' and s['result']=='OK'
print('Verified',len(lines),'file hashes and all summary checks.')
