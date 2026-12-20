"""Offline verification of published arrays and audit reductions. No solver imports."""
import os, sys, csv, hashlib, io, json, math, contextlib
from pathlib import Path
import numpy as np
import rollup, modal, compare, details

root=Path(__file__).resolve().parents[1]
assert __debug__, 'Use ordinary Python without -O'

def check(actual, expected):
    assert len(actual)==len(expected)
    for a,b in zip(actual,expected):
        assert a.keys()==b.keys()
        for key,x in a.items():
            y=b[key]
            if x is None:x=''
            if str(x)==y:continue
            assert math.isclose(float(x),float(y),rel_tol=2e-8,abs_tol=3e-15), (key,x,y)
def integrity():
    manifest=root/'SHA256SUMS.txt'
    seen=set()
    for line in manifest.read_text().splitlines():
        hexd, name=line.split('  ',1)
        path=(root/name).resolve()
        assert root in path.parents and path not in seen
        assert hashlib.sha256(path.read_bytes()).hexdigest()==hexd, name
        seen.add(path)
    actual={f for f in root.rglob('*') if f.is_file() and '.git' not in f.parts and '__pycache__' not in f.parts and f!=manifest}
    assert seen==actual
    print(len(seen),'checksums')
def validate():
    exceptions={x['tag']:x for x in rollup.records(root/'exceptions.csv')}
    gathered=[]
    for job in sorted((root/'jobs').iterdir()):
        if not job.is_dir():continue
        label,case,*runs=json.loads((job/'spec.json').read_text())
        assert job.name==label
        names=[label+'-'+q[0]+q[1]+'v'+q[2] for q in (x.split(',') for x in runs)]
        for name in set(names)&set(exceptions):
            assert exceptions.pop(name)['case']==case and not (job/'raw'/(name+'.npy')).exists()
            names.remove(name)
        assert {p.stem for p in (job/'raw').glob('*.json')}==set(names+[label+'-lu'])
        with contextlib.chdir(job), contextlib.redirect_stdout(io.StringIO()):
            rows=compare.assemble(save=False)
            assert [r['tag'] for r in rows]==names
            assert all(r['case']==case and r['checked_columns']==722 for r in rows)
            check(rows,rollup.records(job/'comparisons.csv'))
            check([details.summary(x) for x in rows],rollup.records(job/'details.csv'))
            gathered+=rows
    assert not exceptions
    check(list(rollup.rows(root)),rollup.records(root/'scorecard.csv'))
    check(modal.assess(root/'jobs'),rollup.records(root/'modal.csv'))
    print(len(gathered),'compressed runs,',len(gathered)*722,'paired field samples, all audit summaries checked')
    for threads in [1,4]:
        folder=root/('smoke'+str(threads))
        with contextlib.chdir(folder), contextlib.redirect_stdout(io.StringIO()):
            rerun=compare.assemble(save=False)
            check(rerun,rollup.records(folder/'comparisons.csv'))
            for r in rerun:
                _,test=compare.read(r['tag'])
                first=np.load(root/'jobs'/'mag320'/'raw'/('mag320-'+r['tag'].split('-')[1]+'.npy'),allow_pickle=False)
                assert np.array_equal(test,first) and r['strict_ok']
    sets=0
    for p in sorted((root/'layout').glob('*.csv')):
        samples=rollup.records(p)
        assert [int(s['seed']) for s in samples]==list(range(256))
        for s in samples:
            assert s['case']==p.stem and int(s['lost'])==0
            assert 0<int(s['original'])<=int(s['guarded'])<=int(s['repaired'])<=int(s['groups'])
            if s['small_span']=='1' and s['samples']==s['leaves']:
                assert int(s['repaired'])<int(s['groups'])
        info=json.loads(p.with_suffix('.json').read_text())
        adj=[set(a) for a in info['leaf_ids_by_block']]
        deficiency=max(len(t)-len(set().union(*t)) for t in
          ([a for j,a in enumerate(adj) if mask & (1<<j)] for mask in range(1<<len(adj))))
        assert info['leaves']+deficiency==info['minimum']==len(set(info['witness']))
        assert info['additional']==max(0,info['minimum']-info['budget'])
        sets+=1
    print(sets,'layout summaries checked')
if __name__=='__main__':
    integrity()
    validate()
