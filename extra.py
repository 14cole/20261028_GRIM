"""G2D-0049 diagnostics. Run after report.py, layout.py and scan.py."""
from report import p,read,stats,csvout,save,fields,sha
from balance import balanced,groups
import numpy as np
import json
import sys


def sample_tests():
    assert groups([0],{}) is None
    assert groups([1],{'dof_map':{0:(0,2),1:(3,10)}}) is None
    layout={'dof_map':{0:(0,2),1:(2,10)}}
    assert groups([12],layout) is None
    assert list(groups([1,2,3],layout))==[0,1,1]
    rng=np.random.default_rng(4912)
    for i in range(600):
        w=rng.integers(1,100,size=rng.integers(1,8))
        n=int(sum(w))
        g=rng.integers(0,(i%5)+1,size=n)
        s=np.sort(rng.choice(n, size=(n if i%7==0 else rng.integers(1,n+1)),replace=False))
        for rule in ('strata','local'):
            result,_=balanced(s,w,g,rule)
            assert np.array_equal(np.searchsorted(s,w.cumsum()),np.searchsorted(result,w.cumsum()))
            if len(s)==n or np.ptp(g) == 0:
                assert np.array_equal(s,result)
    print('1,200 deterministic sampling invariants checked')


def gap():
    info={}
    ids=np.load(p/'map.npz',allow_pickle=False)['ids']
    selected=np.arange(180,356,3)
    assert len(selected)==59 and np.all(np.diff(ids[selected])==-1)
    assert 7262<=min(ids[selected])<=max(ids[selected])<14206
    stock=read('foil-stock/results.json')
    for name in ('observe','strata'):
        folder='foil-'+name+'/'
        log=read(folder+'trace.json')['log']
        row,=[r for r in log if r['node']==140]
        assert row['ids_hash']==sha(ids) and row['rank_guess']==70 and row['count']==103
        hits=np.intersect1d(row['selected'],selected)
        assert len(hits)==(0 if name=='observe' else 6)
        data=read(folder+'results.json')
        if name=='observe':
            assert stock['details']==data['details']
        mass={}
        for pol in ['TE','TM']:
            x=np.load(p/folder/(pol+'-private.npz'),allow_pickle=False)
            error=(x['u']@x['v']).T-x['ref']*x['scale']
            energy=(abs(error)**2).sum(0)
            mass[pol]=float(energy[selected].sum()/energy.sum())
        info[name]=dict(trace=row,lists=len(log),changed_lists=sum(r['changed']>0 for r in log),
                        hits=hits.tolist(),share_of_squared_error=mass)
    info['positions']=selected.tolist()
    info['dofs']=ids[selected].tolist()
    save('coverage.json',info)
    rows=[]
    for name in ('stock','tail','observe','tenth','strata'):
        folder='foil-'+name+'/'
        for pol in ['TE','TM']:
            for dof,ph,sc,part in read(folder+pol+'-rows.json'):
                rows.append(dict(variant=name,pol=pol,dof=dof,physical=ph,scaled=sc,contribution=part))
    csvout('rows.csv',rows)


def sensitivity():
    rows=[]
    for r in read('foil-stock/sensitivity.json'):
        te,tm=r['channels']
        rows.append({k:r[k] for k in ['method','guess','seed','initial','queries','estimate']} |
                    dict(te_rank=te['rank'],tm_rank=tm['rank'],te=te['peak'],tm=tm['peak'],
                         over=te['over']+tm['over']))
    assert len(rows)==1164
    csvout('sensitivity.csv',rows)
    for k in ['stock','strata','local','jitter']:
        a=[r for r in rows if r['method']==k]
        print(k,len(a),sum(x['over']>0 for x in a),np.mean([x['queries'] for x in a]),
              max(max(x['te'],x['tm']) for x in a))


def single():
    data=[]
    for t in ['solo0s','quiet0w','quiet1w','quiet1s']:
        d=stats(t)
        base=t[-1]
        assert d['n']==12000 and d['quality'] and d['parts']==stats(base)['parts']
        assert np.array_equal(fields(t),fields(base))
        times=d['stages']
        data.append(dict(tag=t,mode=base,solver=d['seconds'],elapsed=d['elapsed'],peak_mib=d['peak'],
            assembly=times['hmatrix_assembly'],factor=times['factorization'],
            operator_mib=sum(q['retained_bytes'] for q in d['parts'])/2**20,
            rank=max(q['max_rank'] for q in d['parts']),coeff=d['parts'][0]['geometry_coefficients'],
            field_hash=d['fields']))
    csvout('single.csv',data)
    for key in ('solver','elapsed','assembly','factor','peak_mib','operator_mib','coeff'):
        x=np.array([r[key] for r in data])
        print(key,x,x[1:3].mean()/x[[0,3]].mean()-1)


if __name__=='__main__':
    sample_tests()
    gap()
    sensitivity()
    if 'single' in sys.argv:
        single()
