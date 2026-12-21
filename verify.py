"""Offline consistency and regression checks. No solving, subprocess, code from records or network."""
import sys,math,hashlib,json,csv
from pathlib import Path
from statistics import median
import importlib.util
assert __debug__
root=Path(__file__).resolve().parent
assert Path.cwd()==root
if '--regenerated' not in sys.argv:
    files=set()
    for line in (root/'SHA256SUMS').read_text().splitlines():
        sig,name=line.split('  ',1)
        path=(root/name).resolve()
        assert path.is_relative_to(root) and name not in files and sig==hashlib.sha256(path.read_bytes()).hexdigest(),name
        files.add(name)
    assert files.issuperset({'score.py','verify.py','README.md','REPRODUCE.md'})
    assert {x.as_posix()for x in Path('results').glob('*') if x.is_file()}=={s for s in files if s.startswith('results/')}
    print(len(files),'checksums verified')
spec=importlib.util.spec_from_file_location('score',root/'score.py')
score=importlib.util.module_from_spec(spec)
spec.loader.exec_module(score)
read=lambda k:json.loads((score.out/(k+'.json')).read_bytes())
table=score.table
def close(x,y):return math.isclose(float(x),float(y),abs_tol=1.e-11,rel_tol=2.e-12)
def fail(r):return sum(int(r[k])for k in ('eq_miss','p_miss','misses'))
for stem,n in [('audits',80),('stress',9),('scale',6)]:
    data=table(stem)
    stamps=read('manifest-'+stem)
    assert len(data)==len(stamps)==n
    assert len({(r['key'],r['arm'])for r in data})==n
    for row,m in zip(data,stamps):
        assert m['backend']=='cpu_hmatrix' and m['quality'] and len(m['solution'])==len(m['rhs'])==4
        assert all(row[k]==m[k] for k in ('key','arm'))
        assert all(len(t)==64 for t in m['rhs']+m['solution']+[row['scene'],row['mesh'],row['fields']])
        assert float(row['peak'])==max(float(row['vv']),float(row['hh']))
        if stem=='scale':
            assert float(row['peak'])<1e-10
        else:
            for k,c,lim in [('physical','p_miss',1e-12),('eq','eq_miss',1e-12),('peak','misses',1e-10)]:
                assert math.isfinite(float(row[k])) and (float(row[k])>lim)==(int(row[c])>0)
            if not row['key'].startswith('cyl'):assert fail(row)==0
    for key in {r['key']for r in data}:
        assert len({(r['scene'],r['mesh'],tuple(m['rhs'])) for r,m in zip(data,stamps) if r['key']==key})==1
s=table('stress')
assert len({r['fields']for r in s if r['key']=='order2'})==1
assert len({r['fields']for r in s if r['arm'].startswith('together_0') and r['key']=='fancheck'})==1
a=table('audits')
panel=[r for r in a if r['key'] in score.panel and r['arm'] in ('base','lean','adj')]
assert len(panel)==48
print('Broad dense checks',len(panel)*722,'max physical, equilibrated, field',*(max(float(r[k])for r in panel) for k in ('physical','eq','peak')))
for k in ('cyl384','cyl768'):
    print(k,[(r['arm'],r['eq_miss'],r['misses'])for r in a if r['key']==k])
for k in ('base','lean','adj','dense'):
    aa,bb=[read('series-cyl%d-%s'%(m,k)) for m in (384,768)]
    assert max(aa['series_change'],bb['series_change'])<1e-12
    assert all(3.8<x/y<4.2 for x,y in zip(aa['relative_error'],bb['relative_error']))
for k in ('ramp','fansmall','notch','magnet'):
    d=read('physics-'+k+'-dense')
    for file in score.out.glob('physics-'+k+'-*.json'):
        v=json.loads(file.read_bytes())
        assert v['error']['peak']<1e-10
        for col in ('power_max','power_min','reciprocity'):
            assert max(abs(x-y)for x,y in zip(d[col],v[col]))<1e-10
for k in ('cards','magnetic','shield15','skew3750'):
    for key in (k,'small'+k):
        runs=[read('full-'+key+'-'+c)for c in ('TE','TM')]
        assert len({r['mesh']for r in runs})==1
        for arm in ['base','radial']+(['together'] if key=='cards'else []):
            batches=[v for r in runs for v in r['batches']]
            assert [b['columns']for b in batches]==[256,105]*2
            phys,eq,pn,en=zip(*(b[arm]for b in batches))
            assert sum(pn)==0 and max(phys)<=1e-12
            assert sum(en)==(722 if key=='skew3750' else 0)
            if not key.startswith('small'):print(key,arm,'max eq',max(eq),'misses',sum(en))
for k,arm in [('fan','together'),('shell','radial')]:
    z=read('rows-'+k)
    assert set(z)=={'TE','TM'}
    for i,c in enumerate(('TE','TM')):
        assert z[c]['rows']==320
        assert [b['columns'] for b in z[c]['batches']]==[256,105]
        for j,b in enumerate(z[c]['batches']):
            assert [m['method'] for m in b['measurements']]==['base',arm]
            for m in b['measurements']:
                meta=next(d for d in read('manifest-scale') if d['key']==k and d['arm']==m['method'])
                assert b['rhs']==meta['rhs'][2*i+j] and m['physical_max']<=1e-12 and m['above']==0
tim=table('timings')
pairs=table('paired')
assert len(tim)==210 and len(pairs)==47
def pick(row,j,arm):
    hits=[r for r in tim if (r['group'],r['key'],r['pair'],r['arm'])==(row['group'],row['key'],str(j),arm)]
    assert len(hits)==1
    return hits[0]
for r in pairs:
    matches=[(pick(r,j,'base'),pick(r,j,r['arm']))for j in (1,2,3)]
    for i in [0,1]:
        assert len({m[i]['fields']for m in matches})==1
    for k in ('wall','solver','assembly','operators','factor','peak_MiB','retained_MiB','queries','rank'):
        vals=[100*(float(c[k])/float(b[k])-1) for b,c in matches if float(b[k])>0]
        assert close(median(vals)if vals else 0,r[k])
        if k=='wall':assert sum(x<0 for x in vals)==int(r['wins']) and close(min(vals),r['low']) and close(max(vals),r['high'])
assert read('families')==score.summarize()
assert set(read('tests'))=={'unit','base','lean','adj','together'}
for m,r in read('tests').items():
    assert r['passed']==(3 if m=='unit'else 188) and not (r['errors']+r['failures']+r['skips'])
print('Offline reconciliation passed, including the recorded failures')
