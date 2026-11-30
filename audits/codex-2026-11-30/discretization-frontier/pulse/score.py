"""Calculate errors from every archived public and research field, never using square symmetry."""
import json
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parent
refs=root/'refs'


def arrays(path):
    with np.load(path,allow_pickle=False) as z:
        assert np.array_equal(z['angles'],np.arange(0,360,2))
        assert z['TE'].shape==(180,) and z['TM'].shape==(180,)
        return {k:z[k].copy() for k in ('TE','TM')}


def diff(a,b):
    return {k:float(np.max(abs(a[k]-b[k]))/np.max(abs(b[k]))) for k in ('TE','TM')}


def pair(case,tone):
    if case=='square':
        return [refs/f'square-{tone}-galerkin{n}.npz' for n in [32,64]]
    rcip='L5-rcip-s5-d18-q12' if tone=='5' else 'L15-rcip-s8-d18-q12'
    ghost='L5-ghost-s80-d0-q0' if tone=='5' else 'L15-ghost-s56-d0-q0'
    return [refs/(ghost+'.npz'),refs/(rcip+'.npz')]


def evaluate(case,tone):
    sources=pair(case,tone)
    comparison,ref=map(arrays,sources)
    tol=diff(comparison,ref)
    report=dict(reference_files=[x.name for x in sources],reference_spread=tol,runs={},checked={})
    for n in (8,16,32,64,128,256):
        for rule in ('uniform','graded'):
            key=f'{rule}-{n}'
            path=root/'runs'/f'{case}-{tone}-{key}.npz'
            if not path.exists(): continue
            m=json.loads(path.with_suffix('.json').read_text())
            err=diff(arrays(path),ref)
            report['runs'][key]={**m,'error':err}
    for t in (.01,.001):
        key=f'{case}-{tone}-{t}'
        path=root/'check'/(key+'.json')
        if not path.exists():continue
        m=json.loads(path.read_text())
        if m['published']:
            err=diff(arrays(root/'check'/(key+'.npz')),ref)
            m.update(error=err,within_target_with_observed_spread=all(err[k]+tol[k]<t for k in ('TE','TM')))
        report['checked'][str(t)]=m
    stock=refs/(f'square-{tone}-galerkin0' if case=='square' else f'L{tone}-stock-s1-d0-q0')
    if stock.with_suffix('.npz').exists():
        m=json.loads(stock.with_suffix('.json').read_text())
        report['automatic']={**m,'error':diff(arrays(stock.with_suffix('.npz')),ref)}
    return report


if __name__=='__main__':
    result={}
    for case,t in [('square','1'),('square','5'),('square','mode'),('square','mode-up1pc'),
                   ('square','mode-up01pc'),('square','mode-down01pc'),('L','5'),('L','15')]:
        result[f'{case}-{t}']=evaluate(case,t)
    for case,t in [('square','mode'),('L','15')]:
        path=root/'runs'/f'{case}-{t}-graded-64'
        result[f'{case}-{t}']['quadrature_delta']=diff(arrays(path.with_suffix('.npz')),arrays(path.parent/(path.name+'-q10.npz')))
    (root/'scores.json').write_text(json.dumps(result,indent=2)+'\n')
    controls=result['square-mode']['checked']['0.01']
    assert controls['published'] and controls['error']['TE']>.50
    assert max(controls['steps'][-1]['changes'].values())<.01
    assert max(x['cond_1_est'] for x in controls['steps'][-1]['metrics'].values())<1e6
    assert len(result['L-15']['runs'])==12
    print('Verified eight reference comparisons, graded and uniform arrays, and exact-mode false acceptance.')
