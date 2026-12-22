"""Check the publication and recompute the comparisons using the Python standard library."""
from pathlib import Path
from hashlib import sha256
from statistics import median, mean
import csv
import json
import math
import re

root=Path(__file__).resolve().parent
out=root/'results'
if not __debug__:
    raise SystemExit('Enable assertions')
files={}
for line in (root/'SHA256SUMS').read_text().splitlines():
    digest, name=line.split('  ',1)
    path=(root/name).resolve()
    assert root in path.parents and path not in files
    assert sha256(path.read_bytes()).hexdigest()==digest, name
    files[path]=digest
assert set(files)=={p for p in root.rglob('*') if p.is_file() and p.name!='SHA256SUMS' and '__pycache__' not in p.parts}

def table(name,n):
    with (out/(name+'.csv')).open(newline='') as stream:
        rows=list(csv.DictReader(stream))
    assert len(rows)==n,(name,len(rows))
    return rows

def equal(x,y):
    assert math.isclose(float(x),float(y),rel_tol=1e-11,abs_tol=1e-14),(x,y)

def describe(rows,*names):
    for name in names:
        v=[float(r[name]) for r in rows]
        print(name,'min/median/max',*(f'{x:.6g}' for x in [min(v),median(v),max(v)]))

runs=table('accuracy',132)
idx={(r['case'],r['rep'],r['arm']):r for r in runs}
assert len(idx)==132
for r in runs:
    p=idx[r['case'],r['rep'],'parent']
    assert all(r[k]==p[k] for k in ['mesh','rhs_sha','solution_sha','fields','rhs','retained_MiB','rank','geometry_coefficients','backend'])
    for k in ['mesh','reference','fields','solution_sha','rhs_sha']:
        assert re.fullmatch('[0-9a-f]{64}',r[k])
    assert all(r[k]=='True' for k in ['same_work','same_fields','same_batches'])
    assert float(r['delta_parent'])==0
    assert all(int(r[k])==0 for k in ['physical_misses','eq_misses','misses'])
    assert 0<=float(r['physical'])<=1e-12 and 0<=float(r['equilibrated'])<=1e-12
    assert 0<=float(r['peak'])<=1e-10
    assert 0<=float(r['saved_MiB'])<=float(r['packed_from_MiB'])<=float(r['retained_MiB'])
cand=[r for r in runs if r['arm']=='shared' and r['rep']=='0']
assert len(cand)==34
print('Audited columns',len(runs)*722,'shared cases',len(cand),'active',sum(int(r['blocks'])>0 for r in cand))
describe(runs,'physical','equilibrated','peak','db','phase')
for r in table('survey',12):
    assert r['fields']==idx[r['case'],'0','parent']['fields']
for t in [table('timing',72),table('single',16)]:
    for r in t:
        a=idx[r['case'],'0',r['arm']]
        for key in ['fields','geometry_coefficients','rank','retained_MiB','saved_MiB']:
            assert r[key]==a[key]
        assert all(float(r[k])>0 for k in ['rss_MiB','solver_s','wall_s','cpu_s'])
    count=3 if len(t)==72 else 2
    for k in sorted({r['case'] for r in t}):
        pair=[[r for r in t if r['case']==k and r['arm']==a] for a in ['parent','shared']]
        assert all(sorted(int(r['rep']) for r in part)==list(range(count)) for part in pair)
        if count==3:
            m,=[r for r in table('medians',12) if r['case']==k]
            for key in ['rss_MiB','solver_s','assembly_s','factor_s','wall_s','cpu_s']:
                x,y=[median(float(r[key]) for r in part) for part in pair]
                equal(x,m['parent_'+key])
                equal(y,m['shared_'+key])
                equal(100*(y/x-1),m[key+'_pct'])
        else:
            print('Single lane',k,end=' ')
            for key in ['solver_s','wall_s','cpu_s','rss_MiB']:
                x,y=[mean(float(r[key]) for r in part) for part in pair]
                print(key,round(x,2),round(y,2),round(100*(y/x-1),2),end=' ')
            print()
    if count==2:
        for key in ['solver_s','wall_s','cpu_s']:
            x,y=[sum(float(r[key]) for r in t if r['arm']==a) for a in ['parent','shared']]
            print('total',key,x,y,100*(y/x-1))
active=[r for r in table('medians',12) if int(r['blocks'])>0]
print('Active paired timing cases',len(active))
describe(active,'rss_MiB_pct','solver_s_pct','cpu_s_pct')
large=table('scale',8)
for k in {r['case'] for r in large}:
    g=[r for r in large if r['case']==k]
    assert {r['arm'] for r in g}=={'early','late','shared','parent'}
    for key in ['fields','geometry_coefficients','rank','retained_MiB','rhs']:
        assert len({r[key] for r in g})==1
    if k.startswith('wideinsert'):
        assert all(float(r['peak_vs_dense'])<1e-10 for r in g)
press=table('pressure',12)
assert {int(r['cap']) for r in press}=={25,355,365,395,410,510}
for r in press:
    if r['cap']=='25':
        assert r['error']=='MemoryError' and not r['fields']
    else:
        assert r['same_fields']=='True' and r['fields']==r['prior_hash'] and float(r['peak'])<=1e-10
faults=table('faults',9)
for r in faults:
    assert r['passed']==r['cleanup']=='True' and r['expected']==r['observed'] and int(r['hits'])>0
    assert not r['digest'] if r['observed'] else r['digest']==idx['insert','0','parent']['fields']
assert json.loads((out/'synthetic.json').read_text())['bit_roundtrip_or_safe_skip']==96
assert json.loads((out/"boundaries.json").read_text())==dict(min_max_edges=6,partial_retries=10,previous_block_damage=8)
for r in table('physics',8):
    assert float(r['peak'])<=1e-10 and float(r['reciprocity_change'])<=1e-10 and float(r['ratio_change'])<=1e-10
for r in table('nulls',4):
    assert int(r['dark'])>0 and float(r['peak'])<=1e-10 and float(r['max_dark'])<=1.75e-11
    assert float(r['phase'])<1e-5 and float(r['db'])<1e-5
for a in ['parent','early','late','shared','dense']:
    for key in ['VV','HH']:
        x,y,z=[float(r[key]) for r in table('series',15) if r['arm']==a]
        assert 3.7<x/y<4.3 and 3.7<y/z<4.3
extra=table('cross',8)
for k in sorted({r['case'] for r in extra}):
    local=[r for r in extra if r['case']==k]
    p,=[r for r in large if r['case']==k and r['arm']=='parent']
    for r in local:
        for key in ['fields','geometry_coefficients','rank','retained_MiB','rhs']:
            assert r[key]==p[key]
        assert int(r['lane'])==(int(r['rep']) ^ int(r['arm']=='shared'))
    print('Swapped cores',k)
    for key in ['solver_s','wall_s','rss_MiB','cpu_s','packing_s','restoring_s']:
        pair=[[float(r[key]) for r in local if r['arm']==a] for a in ['parent','shared']]
        assert all(len(rows)==2 for rows in pair)
        x,y=map(mean,pair)
        print(key,round(x,3),round(y,3),round(100*(y/x-1),3) if x else '')
assert 'Ran 188 tests' in (out/'suite.txt').read_text() and (out/'suite.txt').read_text().strip().endswith('OK')
print("All checks passed for", len(files), "files")
