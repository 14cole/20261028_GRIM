"""Offline Python standard library verification. No solver, process launch or network."""
from pathlib import Path
import hashlib,ast
here=Path(__file__).resolve().parent
def digest(f):
 return hashlib.sha256(f.read_bytes()).hexdigest()
assert __debug__
paths=set()
for line in (here/'SHA256SUMS.txt').read_text().splitlines():
 h,fn=line.split('  ',1)
 f=here/fn
 assert f.resolve().is_relative_to(here) and not f.is_symlink() and h==digest(f) and fn not in paths
 paths.add(fn)
assert paths=={str(f.relative_to(here)) for f in here.rglob('*') if f.is_file() and f.name!='SHA256SUMS.txt' and '.git' not in f.parts and '__pycache__' not in f.parts}
for f in here.rglob('*.py'):compile(f.read_bytes(),f.name,'exec')
import sys
sys.path.insert(0,str(here))
from digest import run,read,case,fixtures
run()
for key,expected in [('base',[48,920,448]),('row',[0,0,432]),('svd',[0,26,428])]:
 rows=[case(f+'-'+key) for f in fixtures]
 assert [sum(r[i] for r in rows) for i in [5,7,10]]==expected
assert sum(r[2] and not r[10] for r in [case(f+'-row') for f in fixtures])==7
a=read('air-repair');b=read('air-control')
assert a['gate'] and b['gate'] and a['sha']==b['sha'] and a['backend']==b['backend']=='cpu_hmatrix'
assert b['agreement']['field'][0]==0 and b['agreement']['field'][1]<1e-10
assert len([r for r in a['records'] if r['label']=='reject' and r['scaled']>1e-11])==1
assert all(r['phys']<=1e-11 and r['scaled']<=1e-11 for r in a['records'] if r['label']!='reject')
assert len([r for r in a['records'] if r['label']=='extra'])==2
assert a['retry']['entries']==380564 and a['retry']['fraction']>.97
x=read('account')
assert x['grid']==600 and x['wider']==81 and x['denied']==474
assert [t['new_width'] for t in x['cases'][-7:]]==[256,0,194,255,256,1,0]
assert all(t['old_width']==t['new_width'] for t in x['cases'][:16])
assert x['needed']-x['cases'][-7]['old']==x['credit_for_full']
assert [i['owned'] for i in read('tokens')]==[False,False,False,True,False,False,False,True,True,True,False]
p=read('properties')
assert p['cross']==p['direct']==240 and p['max_scaled']<=1
print(len(paths),'files verified and tables regenerated in memory')
