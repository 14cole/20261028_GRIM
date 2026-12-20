"""Offline verification. No solver import and no product or evidence writes."""
import collections,contextlib,hashlib,io
from analyze import ROOT,read,projections,conditions
from tables import cost,angle_sensitivity
import compare,details
import numpy as np
import json,math,sys
assert __debug__
def checksums():
    paths=set()
    for line in (ROOT/'SHA256SUMS.txt').read_text().splitlines():
        h,p=line.split('  ',1)
        path=(ROOT/p).resolve()
        assert ROOT in path.parents and path not in paths
        assert hashlib.sha256(path.read_bytes()).hexdigest()==h,p
        paths.add(path)
    assert paths=={p for p in ROOT.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt' and '.git' not in p.parts and '__pycache__' not in p.parts}
    print('verified',len(paths),'checksums')
def exact(rows,table):
    rows=list(rows)
    assert len(rows)==len(table)
    for d,value in zip(rows,table):
        assert set(d)==set(value)
        for key,x in d.items():
            if x is None:x=''
            if str(x)==value[key]:continue
            assert math.isclose(float(x),float(value[key]),rel_tol=1e-7,abs_tol=3e-15),(key,x,value[key])
def validate(full=True):
    digest=collections.defaultdict(set)
    counts={}
    for d in sorted([*(ROOT/'data').iterdir(),*(ROOT/'transfer').iterdir()]):
        if not full and not (d/'comparisons.csv').exists():continue
        with contextlib.chdir(d),contextlib.redirect_stdout(io.StringIO()):
            label,*requests=json.loads((d/'spec.json').read_text())
            assert d.name==label
            tags=[label+'-'+x.split(',')[0] for x in requests]
            ref,arr=compare.read(label+'-lu')
            digest[ref['case']].add(ref['digest'])
            assert arr.shape==(361,2)
            assert [c['form'] for c in json.loads((d/'dual/checks.json').read_text())]==['TE','TE','TM','TM']
            assert sorted(ref['checks'])==sorted(tags)
            values=compare.assemble(save=False)
            assert len(tags)==len(values)
            for row in values:
                assert row['checked_columns']==722 and row['backend']=='cpu_hmatrix'
                m,a=compare.read(row['tag'])
                assert m['angles']==361 and m['fit']==['weighted','weighted'] and m['dofs']==4*int(ref['case'].split('_')[-1])
                if '-i' in row['tag']:
                    n=m['dofs']//4
                    assert m['test_variant']['doubled_flux']==[[n*2,n]]
            counts[label]=len(values)
            exact(values,read(d/'comparisons.csv'))
            exact([details.summary(z) for z in values],read(d/'details.csv'))
    print('paired runs',counts,'dense field digests',{k:len(v) for k,v in digest.items()})
    p=list(projections())
    assert max(r['direct_check'] for r in p)<1e-13 and max(r['closure'] for r in p)<3e-13
    assert {r['tag'] for r in p if r['misses'] and r['tag'].startswith('initial')}=={'initial-f32','initial-f33','initial-f34'}
    assert all(.97<r['inner_flux_aligned']<1.03 for r in p if r['misses'] and r['tag'].startswith('initial'))
    print('max direct projection error and closure',max(r['direct_check'] for r in p),max(r['closure'] for r in p))
    if full:
        assert counts==dict(initial=6,channel=6,inner=6,petal=4,split=4)
        for values,path in ((p,'sensitivity'),(cost(),'paired'),(angle_sensitivity(),'angle_probes'),(conditions(),'condition')):
            exact(values,read(ROOT/(path+'.csv')))
        from economy import rows as thresholds
        exact(thresholds(),read(ROOT/'policy.csv'))
        cond=list(conditions())
        assert len(cond)==26 and all(r['scaled_defect']<1e-7 for r in cond)
        for r in cond:
            assert abs(r['est2']/r['production']-1)<1e-8
            assert all(r['est'+k]<=r['exact']*(1+1e-9) for k in ('2','4','8','16','repeat1','repeat2','repeat3'))
        streams=read(ROOT/'streams.csv')
        assert len(streams)==128 and len({(r['case'],r['stream']) for r in streams})==128
        for r in streams:
            ref=next(c for c in cond if c['case']==r['case'] and c['channel']=='VV')
            assert abs(float(r['full'])/ref['exact']-1)<1e-8
            if int(r['stream'])==0:
                assert all(abs(float(r[k])/ref['est'+k]-1)<1e-8 for k in ('2','4','8','16'))
        print('checked condition reports, streams and data tables')
if __name__=='__main__':
    checksums()
    validate()
