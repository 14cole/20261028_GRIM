"""Independently rescore the retained survey-rebuttal evidence using NumPy only."""
import argparse
import json
from pathlib import Path
from statistics import median
import numpy as np

POLS = ('TE', 'TM')
ANGLES = np.arange(0., 360., 2.)


def record(path):
    return json.loads(path.read_text())


def fields(folder, stem, prefix=''):
    with np.load(folder / (stem + '.npz'), allow_pickle=False) as z:
        if 'angles' in z:
            np.testing.assert_array_equal(z['angles'], ANGLES)
        result = np.stack([z[prefix + pol] for pol in POLS])
    assert result.shape == (2, 180) and np.iscomplexobj(result) and np.isfinite(result).all(), stem
    return result


def relative(candidate, reference):
    peaks = np.max(abs(reference), axis=1)
    assert np.all(peaks > 0.)
    return (np.max(abs(candidate-reference), axis=1) / peaks).tolist()


def oblique(root):
    loc = root / 'oblique/results'
    accepted = []
    for stem, source in [('star_ppw19', 'star'), ('plus1_ppw19', 'plus1')]:
        a = fields(loc, stem+'-auto')
        ref = fields(loc, source+'-reference')
        vol = fields(loc, source+'-fem12')
        changes = record(loc/(stem+'-auto.json'))['mesh_convergence']
        assert changes['passed'] and all(changes['channels'][k]['passed'] for k in ('VV','HH'))
        assert changes['complex_max_normalized'] < 1e-3
        e, f = relative(a,ref), relative(a,vol)
        assert min(e[0],f[0]) > 1.05e-3 and max(e[1],f[1]) < 7e-4
        assert max(relative(vol,ref)) < 3e-6
        accepted.append(dict(input=stem, pair=changes['complex_max_normalized'], error_native=e, error_volume=f))
    assert np.array_equal(fields(loc,'star_ppw19-standard'),fields(loc,'star_ppw19-auto'))
    return accepted


def inner_core(root):
    loc = root / 'replay/guard_fields'
    outcomes = {}
    for offset in ('0','0.001'):
        ref = fields(loc,offset+'_native_8_12')
        assert max(relative(fields(loc,offset+'_volume'),ref)) < 4e-6
        prior = None
        errors, changes = [], []
        for level in ('6_6','8_10','10_14'):
            tag = offset+'_multi_'+level
            vals = fields(loc,tag)
            assert record(loc/(tag+'.json'))['air_guard'] > .01
            if prior is not None:
                changes.append(max(relative(prior,vals)))
            errors.append(relative(vals,ref)); prior=vals
        decisions = {str(t): next((i+1 for i,d in enumerate(changes) if d <= t/2), None) for t in (.001,.0001)}
        if offset == '0':
            assert min(e[0] for e in errors) > 1. and all(level is None for level in decisions.values())
        else:
            assert max(errors[1]) < 2e-7 and all(level == 1 for level in decisions.values())
        outcomes[offset]=dict(errors=errors, pair_changes=changes, published_level=decisions)
    return outcomes


def quadrature(root):
    loc = root / 'guard/results'
    stop = record(loc/'stock-5-8.json')
    assert stop['status']=='refused' and stop['failing']['depth']==24
    change=stop['failing']['K']['change']
    floor=stop['failing']['K']['absolute_floor']
    assert 1e-9 < change/floor < 1.01e-9
    patch = fields(root/'patchcheck/results','applied-source-5-8')
    for tag in ('applied-patch-5-8','compensated-5-8'):
        assert np.array_equal(patch,fields(loc,tag))
    assert np.array_equal(fields(loc,'stock-8-12'),fields(loc,'compensated-8-12'))
    err=relative(patch,fields(loc,'original-top_held_3'))
    assert max(err)<1.1e-6
    ctl=record(loc/'hard-control.json')['compensated']
    assert ctl['4.11e-07']['completed'] and not ctl['4.11e-14']['completed']
    with np.load(loc/'comp-blocks.npz',allow_pickle=False) as z:
        matched=0
        for name in z.files:
            if name.endswith('-stock'):
                assert np.array_equal(z[name],z[name.removesuffix('-stock')+'-compensated'])
                matched+=1
        assert matched>0
    return dict(shipping_error_estimate=change/floor,error_vs_independent=err,unchanged_control_blocks=matched)


def placement(root):
    loc=root/'p3/results'
    result={}
    for case in ('step','slot'):
        boundary=fields(loc,case+'-1-rule-9-11-r0')
        vol=fields(loc,case+'-FEM-4-19-13')
        assert max(relative(vol,boundary))<2e-5
        baseline=fields(loc,case+'-1-rule-5-8-r0')
        assert np.array_equal(baseline,fields(loc,case+'-4-canonical-5-8-r0'))
        rb,rv=relative(baseline,boundary), relative(baseline,vol)
        assert max(*rb,*rv)<1e-5
        jobs={}
        for tag in ('1-auto-20-0','1-strict-20-0','4-auto-20-0','4-strict-20-0'):
            name=case+'-'+tag+'-r0'
            j=record(loc/(name+'.json'))
            if j['computed']:
                assert j['certified'] and ('quality_passed' not in j or j['quality_passed'])
                a=fields(loc,name)
                jobs[tag]=dict(error_bem=relative(a,boundary),error_fem=relative(a,vol))
            else:
                assert not (loc/(name+'.npz')).exists() and j['reason']
                jobs[tag]={'refused':True}
        ladder=record(loc/(case+'-multi-ladder.json'))
        accepted=ladder['accepted']
        if case=='slot':
            assert ladder['guard']<.01 and not ladder['levels'] and all(i is None for i in accepted.values())
            assert all(jobs[t].get('refused') for t in ('1-auto-20-0','1-strict-20-0','4-strict-20-0'))
            assert max(jobs['4-auto-20-0']['error_bem'])>1e-3
        else:
            assert ladder['guard']>.01 and all(i==1 for i in accepted.values())
            a,b=[fields(loc,case+'-multi-ladder',prefix=str(i)+'_') for i in (0,1)]
            assert max(relative(a,b)) < .0001/2 and max(relative(b,vol)) < 1e-6
            assert not any(q.get('refused') for q in jobs.values())
        result[case]=dict(rule_error_bem=rb,rule_error_fem=rv,native=jobs,prototype_accepted=accepted)
    return result


def occlusion(root):
    loc=root/'occluded/results';r={}
    for case in ('open','blocked'):
        ref=fields(loc,case+'-fem-36-13')
        other=fields(loc,case+'-ghost-exact-8-11')
        assert max(relative(other,ref)) < 1.1e-6
        tag=case+'-native-20'
        a,b,f=[fields(loc,tag,prefix=s+'_') for s in ('coarse','fine','published')]
        assert record(loc/(tag+'.json'))['accepted']
        change=relative(a,b); e=relative(f,ref)
        assert max(change)<.001 and (e[0]>.001)==(case=='blocked')
        assert (relative(f,other)[0]>.001)==(case=='blocked')
        exact=record(loc/(case+'-mesh-exact-2-6.json'))['panels_planned']
        visible=record(loc/(case+'-mesh-visible-2-6.json'))['panels_planned']
        assert (exact,visible)==((321,280) if case=='blocked' else (140,140))
        r[case]=dict(panels=[exact,visible],pair_change=change,error_volume=e)
    return r


def diagnostic_cost(root):
    loc=root/'prototype_cost/results'; sets={}; timing={}
    for row in sorted(loc.glob('*.npz')):
        label=row.stem.split('-',1)[1]
        if label not in ('exact','omit'):continue
        with np.load(row,allow_pickle=False) as z:
            assert {'L0_TE','L0_TM','L1_TE','L1_TM','TE','TM'} == set(z.files)
            data=np.stack([z[key] for key in sorted(z.files)])
            assert data.shape==(6,180) and np.isfinite(data).all()
        sets.setdefault(label,[]).append(data)
        tree=record(loc/(row.stem+'.host.json'))
        timing.setdefault(label,[]).append(tree['wall_s'])
    assert min(map(len,sets.values()))>=2 and len(sets)==2
    all_rows=sets['exact']+sets['omit']
    assert all(np.array_equal(all_rows[0],d) for d in all_rows)
    return {key:median(values) for key,values in timing.items()}


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent)
    p.add_argument('--output',type=Path)
    a=p.parse_args()
    result={fn.__name__:fn(a.root.resolve()) for fn in (oblique,inner_core,quadrature,placement,occlusion,diagnostic_cost)}
    rendered=json.dumps(result,indent=2,allow_nan=False)+'\n'
    if a.output:a.output.write_text(rendered)
    print(rendered,end='')
