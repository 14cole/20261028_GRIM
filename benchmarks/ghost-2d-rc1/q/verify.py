"""Check the published record using Python's standard library. No solver runs."""
from pathlib import Path
from statistics import median
from math import isfinite, isclose
from collections import Counter
import csv, hashlib, json, sys

root=Path(__file__).resolve().parent.parent
out=root/'q/results'
def require(value,context):
    if not value:raise ValueError(context)
def rows(name):
    with (out/(name+'.csv')).open() as f: return list(csv.DictReader(f))
def num(row,key):
    x=float(row[key])
    require(isfinite(x),key)
    return x
def read(name):return json.loads((out/(name+'.json')).read_bytes())

if '--data-only' not in sys.argv:
    inventory=(root/'SHA256SUMS').read_text().splitlines()
    seen=set()
    for line in inventory:
        sha,pathname=line.split('  ',1)
        p=(root/pathname).resolve()
        require(root in p.parents and p not in seen and not (root/pathname).is_symlink(),pathname)
        require(hashlib.sha256(p.read_bytes()).hexdigest()==sha,pathname)
        seen.add(p)
    require(all(p in seen for p in out.glob('*') if p.is_file()),'uninventoried result')
    print('SHA-256 verified',len(seen))
aud=rows('audits')
by_key={(r['group'],r['case'],r['arm']):r for r in aud}
expected={'audit':36,'tile':6,'project':6,'wide':8,'threads':6,'seed1':3,'seed2':3}
require(len(by_key)==len(aud),'duplicate audit')
require(Counter(r['group'] for r in aud)==Counter({g:2*n for g,n in expected.items()}),'audit coverage')
for g,n in expected.items():
    for a in ('main','rc'):
        rr=[r for r in aud if r['group']==g and r['arm']==a]
        require(len(rr)==n,(g,a))
        for r in rr:
            base=by_key[g,r['case'],'main']
            require(all(base[k]==r[k]for k in ('mesh','reference','scene','n')),r['case'])
            for k,lim,miss in [('phys',1e-12,'phys_misses'),('eq',1e-12,'eq_misses'),('peak',1e-10,'field_misses')]:
                require((num(r,k)>lim)==(int(r[miss])>0) and 0<=int(r[miss])<=722,(g,r['case'],miss))
        print(g,a,n,'cases, misses physical / equilibrated / field',*[sum(int(r[k])for r in rr)for k in ('phys_misses','eq_misses','field_misses')])
t=rows('timings')
pairs=rows('pairs')
require(len(t)==192 and len(pairs)==32,'performance coverage')
for g in ('automatic','compressed'):
    data=[p for p in pairs if p['group']==g]
    require(len({p['case']for p in data})==len(data)==16,g)
    for p in data:
        for a,side in [('stock','before'),('rc','after')]:
            rr=[r for r in t if r['group']==g and r['case']==p['case'] and r['arm']==a]
            require(sorted(int(r['rep']) for r in rr)==[0,1,2],p['case'])
            require(len({r['fields']for r in rr})==1,'reproducibility')
            for r in rr:
                b=by_key['audit',r['case'],'main']
                require(all(b[k]==r[k]for k in ('mesh','scene','reference','n')),r['case'])
                require(num(r,'peak')<=1e-10 and r['policy']==g and num(r,'wall')>0,r['case'])
            for k in ('wall','cpu','assembly','factor','rss','operator_MiB','coefficients','rank','rhs'):
                v=median(num(r,k) for r in rr)
                require(isclose(v,num(p,side+'_'+k)),(p['case'],k))
                if side=='after' and num(p,'before_'+k):
                    require(isclose(100*(v/num(p,'before_'+k)-1),num(p,'pct_'+k),abs_tol=1e-11),k)
    x,y=[sum(num(p,k+'_wall')for p in data) for k in ('before','after')]
    print(g,'seconds',round(x,2),round(y,2),'change %',round(100*(y/x-1),2),'wins',sum(num(p,'pct_wall')<0 for p in data))
for label in ['sweeps','repeats']:
    s=rows(label)
    require(len(s)==12,'sweep coverage')
    for k in ['duet','mantle']:
        for a in ('stock','rc'):
            rr=[r for r in s if r['arm']==a and r['case']==k]
            require(sorted(r['repeat'] for r in rr)==['0','1','2'],(k,a))
            require(len({r['fields']for r in rr})==1,(k,a))
            for r in rr:
                for f in range(1,4):
                    b=by_key['wide',f'test_{k}_{f}','main']
                    require(b['mesh'] in r['meshes'].split() and num(r,'err'+str(f))<=1e-10,(k,f))
            print(k,a,'wall',round(median(num(r,'wall') for r in rr),2))
for name in ('duet','mantle'):
    for arm in ('stock','rc'):
        require(len({r['fields'] for k in ('sweeps','repeats') for r in rows(k) if r['case']==name and r['arm']==arm})==1,'cross-block fields')
c=rows('convergence')
for a in ['rc','ref','main']:
    for pol in ['vv','hh']:
        errors=[num(r,pol) for r in c if r['arm']==a]
        require(len(errors)==3 and all(3.7<x/y<4.3 for x,y in zip(errors,errors[1:])),(a,pol))
p=rows('physics')
require(len(p)==8 and all(num(r,k)<=1e-10 for r in p for k in ['peak','delta_reciprocity','delta_scatter_extinction_max','delta_scatter_extinction_min']),'physics')
d=rows('nulls')
require(len(d)==4 and all(int(r['dark'])>0 and num(r,'minimum')<1e-4 and num(r,'peak')<=1e-10 for r in d),'deep nulls')
r=rows('resources')
require([x['scenario']for x in r]==['plan','reserve','cancel'] and r[0]['error']=='MemoryError' and r[1]['returned']=='cpu_compressed' and num(r[1],'peak')<1e-10 and r[2]['error']=='KeyboardInterrupt','pressure')
s=rows('suite')
require({(r['arm'],r['count'],r['result'])for r in s}=={(a,'188','OK')for a in ('stock','rc','projection')},'suite')
require(len(read('manifests'))==8,'manifest')
k=read('checks')
require(k['far']['cases']==630 and k['interval']['probes']==768 and k['interval']['series64']<2e-12,'kernels')
print('Record checks passed. Consult the miss counts and disposition separately.')
