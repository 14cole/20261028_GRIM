"""Verify expected coverage and summarize effects of changing a single feature."""
from analyze import datafile, score, methods, save, root, record
from pathlib import Path
import argparse, json
import numpy as np

def review(require_all):
    expected = {(t,f) for t,c in score.cases.items() for f in c[-1]}
    assert len(expected)==34
    rows=[]
    missing=[]
    for t,f in sorted(expected):
        path=datafile(t,f)
        if not path.exists():
            missing.append((t,f))
            path=path.with_name(path.name.replace('_screen','_fixed'))
        m=json.loads(path.read_text())
        assert (m['tag'],m['f'])==(t,f) and m['status']=='ok'
        d=np.load(path.with_suffix('.npz'))
        labels = [k for k in methods if k+'_diff' in d]
        assert labels==(['fixed'] if (t,f) in missing else list(methods))
        assert len(list(record(path)))==74*len(labels)
        if (t,f) in missing:continue
        other=path.with_name(path.name.replace('_screen','_fixed'))
        if other.exists():
            old=np.load(other.with_suffix('.npz'))
            for key in old.files:assert np.array_equal(d[key],old[key])
        for a,b in methods.values():
            assert not m[a]['checked'] and not m[b]['checked']
            assert m[a]['n_outer']==len(d[a+'_edges'])
            assert m[b]['n_outer']==len(d[b+'_edges'])
        assert m['shared_equal']
        r,_,ok,angle,_=score.truth(t,f)
        assert ok.all()
        for a,b in [('fixed','one'),('fixed','lip32'),('lip32','shared')]:
            for i,pol in enumerate(['HH','VV']):
                v=d[a+'_diff'][i]
                u=d[b+'_diff'][i]
                ch=score.db(u/v)
                j=np.argmax(abs(ch))
                pk=max(abs(r[i]))
                rows.append(dict(case=t,GHz=f,before=a,after=b,pol=pol,
                                 angle=angle[j],level_change_db=ch[j],
                                 depth=max(0.,-score.db(r[i,j]/pk)),
                                 magnitude_pct=100*abs(abs(u[j])-abs(v[j]))/pk,
                                 max_complex_pct=100*max(abs(u-v))/pk))
    print('Fixed pairs 34, remaining additional variants',missing)
    if require_all:assert not missing
    save('changes.csv',rows)
    for label in ['one','lip32','shared']:
        for pol in ['HH','VV']:
            candidates=[x for x in rows if x['after']==label and x['pol']==pol]
            if not candidates:continue
            worst=max(candidates,key=lambda y:abs(y['level_change_db']))
            print('{before} to {after} {pol} max absolute change {case} {GHz} GHz {angle:g} degrees {level_change_db:+.7g} dB'.format(**worst))
    for t,f in [('D',3.02),('E',3),('A',3)]:
        for unit,density in [('meters',1.5),('inches',1)]:
            path=root/'checks'/f'{t}_{f:g}_{unit}_{density:g}_fixed.json'
            if not require_all and not path.exists():continue
            assert len(list(record(path)))==74
        for method in ['fixed','lip32']:
            path=root/'cost'/f'{t}_{f:g}_meters_1_{method}.json'
            timed=np.load(path.with_suffix('.npz'))
            base=np.load(datafile(t,f).with_suffix('.npz'))
            for name in timed.files:
                assert np.array_equal(timed[name],base[name])
    print('Six cold repeat runs identical to screening in saved fields and edges.')
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--all',action='store_true')
    review(parser.parse_args().all)
