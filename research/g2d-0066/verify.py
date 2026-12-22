"""Check saved counts and decisions with standard Python only. No solver or Git needed."""
from pathlib import Path
import csv,hashlib,math,json,statistics
home=Path(__file__).resolve().parent
def require(ok,label):
    if not ok:raise ValueError(label)
def load(name,expected):
    with (home/'results'/(name+'.csv')).open() as f:
        rows=list(csv.DictReader(f))
    require(len(rows)==expected,name)
    return rows
manifest=(home/'SHA256SUMS').read_text().splitlines()
listed=set()
for line in manifest:
    sha,name=line.split(None,1)
    p=(home/name).resolve()
    require(p.is_relative_to(home) and hashlib.sha256(p.read_bytes()).hexdigest()==sha,name)
    listed.add(p)
require(len(listed)==len(manifest),'duplicate paths')
a=load('accuracy',140)
models={m['arm'] for m in a}
require(models==set('parent solo half combo lean'.split()),'arms')
index={(r['case'],r['arm']):r for r in a}
require(len(index)==140 and len({r['case'] for r in a})==28,'case count')
for (case,arm),r in index.items():
    require(r['mesh']==index[case,'parent']['mesh'],'mesh')
    for col,limit in [('peak',1e-10),('physical',1e-12),('equilibrated',1e-12)]:
        require(0<=float(r[col])<=limit,(case,col))
    require(all(int(r[key])==0 for key in ['eq_misses','physical_misses','misses']),case)
    require(float(r['peak'])==max(float(r['vv']),float(r['hh'])),case)
    if arm=='lean':
        require(r['same_fields']=='True' and r['same_solution']=='True',case)
t=load('timing',120)
pairs=load('percent',48)
require(len({(r['case'],r['arm'],r['rep']) for r in t})==120,'repeats')
for r in t:
    require(r['fields']==index[r['case'],r['arm']]['fields'],'timed field')
require(len(set((r['arm'],r['case']) for r in pairs))==48,'pairs')
for p in pairs:
    for m in p.keys()-{'case','arm'}:
        def avg(arm):
            v=[float(x[m]) for x in t if x['case']==p['case'] and x['arm']==arm]
            require(len(v)==2,'missing repeat')
            return statistics.median(v)
        require(math.isclose(float(p[m]),100*(avg(p['arm'])/avg('parent')-1),abs_tol=1e-9),m)
for a0 in ['solo','half','combo','lean']:
    group=[p for p in pairs if p['arm']==a0]
    require(len(group)==12,'pair group')
    print(a0,*(round(statistics.median(float(r[m]) for r in group),2) for m in ('rss_MiB','wall_s','solver_s','geometry_coefficients')))
for r in load('scale',6):
    require(r['backend']=='cpu_hmatrix','scale backend')
    if r['peak_dense']:require(float(r['peak_dense'])<=1e-10 and int(r['field_misses'])==0,'wide dense')
for r in load('nulls',4):
    require(int(r['dark'])>0 and float(r['max_dark'])<1e-10,'dark')
for r in load('physics',8):
    require(max(float(r[k]) for k in ['peak','reciprocity_change','ratio_change'])<=1e-10,'physical diagnostic')
series=load('series',18)
for arm in models|{'dense'}:
    for m in ['VV','HH']:
        v=[float(r[m]) for r in series if r['arm']==arm]
        require(len(v)==3 and all(3.8<x/y<4.2 for x,y in zip(v,v[1:])),'mesh trend')
for r in load('probe',14):
    require(r['normalized_equal']=='True','synthetic comparison')
for r in load('recovery',14):
    require(r['pass']=='True','recovery')
pricing=load('quotes',116)
for r in pricing:
    if r['case'] in set(k for k,a in index):
        require(int(index[r['case'],'parent']['n'])==int(r['n']),r['case'])
w=json.loads((home/'windows.json').read_text())
require(w['summary']['miss entries']==12128,'Windows inventory')
for t in ['1','4']:
    require(w['counts'][t+'-stock']==[0,2068,634,2071] and w['counts'][t+'-both']==[0,961,182,961],'Windows count')
for r in load('cpu',20):
    require(r['fields']==index[r['case'],r['arm']]['fields'] and float(r['cpu_s'])>0,'cpu crosscheck')
load('overlap',12)
print('Verified',len(listed),'digests, 140 comparisons, 120 timed runs, 6 scale observations and diagnostic records.')
