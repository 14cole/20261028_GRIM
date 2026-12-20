"""Read-only verification. Inputs are the evidence directory and the pinned null-study sources."""
import csv,hashlib,math,sys
from pathlib import Path
import numpy as np
from report import fits,read,scores
from controls import mesh,corner
from summary import timing,monostatic
assert __debug__

def checksum():
    paths=set()
    for line in Path('SHA256SUMS.txt').read_text().splitlines():
        expected,filename=line.split('  ',1)
        path=Path(filename).resolve()
        assert Path.cwd() in path.parents and path not in paths
        assert hashlib.sha256(path.read_bytes()).hexdigest()==expected,filename
        paths.add(path)
    print('Checksums',len(paths))
def table(name,generator):
    rows=list(generator)
    ref=list(csv.DictReader(open(name+'.csv')))
    assert len(rows)==len(ref)>0,(name,len(rows),len(ref))
    for item,record in zip(rows,ref):
        assert item.keys()==record.keys()
        for key,value in item.items():
            expect=record[key]
            if str(value)==expect:continue
            assert math.isclose(float(value),float(expect),rel_tol=2.e-11,abs_tol=5.e-24),(name,key,value,expect)
    print(name,len(rows))
    return rows
def verify():
    if '--data' not in sys.argv:checksum()
    data=table('fits',list(fits())+list(fits('refine'))+list(fits('targeted')))
    assert all(r['gate'] and r['columns']==8 for r in data)
    targeted=[r for r in data if r['case'][-2]=='t']
    assert len(data)==68 and len(targeted)==10
    assert sum(r['dark'] for r in targeted)==1721
    assert all(not any(r[k] for k in ['miss','floor_miss','field_miss','phase_miss','db_miss']) for r in targeted)
    assert len({(r['mode'],r['case']) for r in data})==len(data)
    assert len(data)==sum(1 for f in ('raw','refine','targeted') for p in Path(f).glob('*.npz') if not p.stem.endswith('-lu'))
    for f in ('raw','refine','targeted'):
        for p in Path(f).glob('*-lu.json'):
            x=read(p)
            assert x['gate'] and x['backend']=='cpu'
            if f=='raw':continue
            stem=p.stem[:-3]
            name=stem[:-2]
            ref=Path('raw')/(name+'-lu.json')
            if name=='dual736':continue
            assert ref.is_file() and read(ref)['digest']==x['digest'],p
    for case in ('shell432','loss512','hot608'):
        base=read(Path('raw')/(case+'-base.json'))
        if case.startswith('shell'):
            for k in ['sample','narrow']:
                assert read(Path('raw')/(case+'-'+k+'.json'))['digest']==base['digest']
            for sub,key in [('refine','s0'),('targeted','t0')]:
                assert read(Path(sub)/(case+key+'-interface.json'))['digest']==base['digest']
    for n in (688,736,800):
        d={r['mode']:r for r in data if r['case']=='grain'+str(n)}
        assert d['base']['floor_miss'] and not d['half']['floor_miss']
    seed7=next(r for r in data if r['case']=='grain736s7' and r['mode']=='te')
    assert seed7['floor_miss'] and seed7['phase_miss']
    d=read(Path('angles/lu.json'))
    ref=np.load('angles/lu.npy',allow_pickle=False)
    for key in ['base','interface']:
        arr=np.load('angles/'+key+'.npy',allow_pickle=False)
        assert scores(arr[None],ref[None])==d[key]
        assert hashlib.sha256(arr.tobytes()).hexdigest()==read(Path('angles/'+key+'.json'))['digest']
        assert np.concatenate([r[key] for r in d['checks']],axis=1).shape==(2,722)
    mon=table('monostatic',monostatic())
    assert len(mon)==10 and all(r['field']<1.e-10 for r in mon)
    assert [r['case'] for r in mon if r['residual_misses']]==['coat']
    for name in ('metal','magnet'):
        r=read(Path(f'mono/null-{name}.json'))
        s=r['checks']
        assert r['gate'] and s['dark']==53 and s['floor_miss']==s['phase_miss']==s['db_miss']==s['field_miss']==0
    table('mesh',mesh())
    table('corner',corner())
    assert read(Path('bench/corner-verify.json'))['pairs']==7392
    assert 'Ran 188 tests' in Path('bench/unittest.txt').read_text()
    summary=table('timings',timing())
    assert {k['profile'] for k in summary}=={'pec','dense','parallel','disjoint','fit736','target736'}
    print('Fresh timings',sum(r['reps'] for r in summary))
if __name__=='__main__':verify()
