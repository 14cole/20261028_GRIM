"""Verify the complete supplied candidate rankings and summarize the observed choices."""
import csv,json,math
from pathlib import Path
from optselect import prepare,rank,solve,axis,reject_duplicates

def read(path):return json.loads(Path(path).read_text())
def checks():
    partial=rank([((1,),-math.inf,0),((2,),-15,-14)],1,-10)
    assert partial['winner'] is None and len(partial['shortlist'])==2
    assert partial['qualified_choice_index'] is None and partial['feasibility']=='pass'
    tied=rank([((1,),-13,-13),((2,),-13,-13),((3,),-3,-3)],1,-10)
    assert tied['winner'] is None and tied['possible_winners']==[0,1]
    failed=rank([((1,),-9,-8),((2,),-6,-5)],1,-10)
    assert failed['winner']['index']==0 and failed['qualified_choice_index'] is None
    assert failed['feasibility']=='fail'
    assert rank([((1,),-15,-8),((2,),-4,-2)],1,-10)['feasibility']=='unresolved'
    assert axis([.02,.11,.04])==[.02,.06,.1]
    p=read('cases/optrequests.json')[0]
    for change in [dict(keep=0),dict(degrees=[90]),dict(pol='te'),dict(objective='other'),
                   dict(shared_percent=[99,1,0]),dict(GHz=[-1]),dict(GHz=[1,1]),
                   dict(degrees=[]),dict(ohm_sq=[3,1,1]),dict(ohm_sq=[3,5,0]),dict(target_db=float('nan'))]:
        try:prepare(dict(p,**change))
        except ValueError:continue
        raise AssertionError(change)
    try:json.loads('{"keep":1,"keep":2}',object_pairs_hook=reject_duplicates)
    except ValueError:pass
    else:raise AssertionError()
    # A separate positive-loss stack exercises the normal-incidence interval fallback.
    for j in read('cases/t2_joint.json'):
        if j['name']!='joint':continue
        q=dict(p,ohm_sq=j['R'],layers=[dict(inches=d,eps=e,mu=m,loss_tangent=l) for d,e,m,l in j['layers']],
               GHz=j['GHz'],degrees=[0],shared_percent=[6,2.1,1.8],target_db=-10.,keep=1)
        assert solve(q,cap=2)['feasibility']=='unresolved'
        answer=solve(q)
        assert answer['feasibility']=='fail' and answer['winner']['low_db']<=-3.94824<=answer['winner']['high_db']
    for status,best in [('pass',0),('fail',1),('unresolved',None)]:
        q=rank([((1,),-15,-14),((2,),-13,-12)],1,-10,[status,'pass'])
        assert q['qualified_choice_index']==best
        if status=='unresolved':assert q['possible_winners']==[0,1] and len(q['shortlist'])==2
    expected=read('cases/optlimits_expected.json')
    constraints=read('out/optlimits.json')
    assert len(constraints)==len(expected)==6
    expected_scores=read('cases/optexpect.json')
    means={tuple(row['x']):row['score_dB'] for row in expected_scores['mean']}
    peaks={tuple(row['x']):row['score_dB'] for row in expected_scores['peak']}
    for q in constraints:
        for v in q['all']:
            key=tuple(v['parameters'])
            assert v['low_db']<=means[key]<=v['high_db']
            assert v['peak_low_db']<=peaks[key]<=v['peak_high_db']
            assert (v['eligibility']=='pass')==(peaks[key]<=q['request']['peak_limit_db'])
            assert (v['objective_decision']=='pass')==(means[key]<=q['target_db'])
        r=expected[q['name']]
        assert len(q['all'])==99 and q['retained_order_proven']
        assert sum(v['eligibility']=='pass' for v in q['all'])==r['eligible']
        assert [v['parameters'] for v in q['shortlist']]==r['top']
        assert [v['parameters'] for v in q['all'] if v['decision']=='pass']==r['qualifying']
        assert q['feasibility']==('pass' if r['qualifying'] else 'fail')
        if r['qualifying']:
            assert q['winner']['index']==q['qualified_choice_index']
            assert q['winner']['parameters']==r['qualifying'][0]
        else:assert q['qualified_choice_index'] is None
    print('6 additional constrained requests, all 594 evaluations and top choices checked')
    print('negative tests, ties, overlapping bounds, off-step grids, unsupported inputs and lossy fallback passed')

def report():
    rec=read('out/optfinal.json')
    expected=read('cases/optexpect.json')
    actual=read('out/optcompare.json')
    second=read('out/optinv_final.json')
    assert len(rec)==len(expected)==11 and len(actual)==22 and len(second)==2
    independent=read('cases/optinv_mirror.json')
    mirror=next(x for x in second if x['name']=='optinv-mirror')
    assert mirror['winner'] is None and len(mirror['possible_winners'])==2
    for candidate in mirror['all']:
        row=independent['records'][candidate['index']]
        assert row['x']==candidate['parameters']
        assert candidate['low_db']<=row['peak']+independent['target']<=candidate['high_db']
    records=[]
    for d in rec:
        name=d['name']
        ref=expected[name]
        assert d['retained_order_proven'] and d['combinations']==len(ref)
        assert len(d['all'])==len(ref)
        for i,(rr,y) in enumerate(zip(d['all'],ref)):
            assert rr['parameters']==y['x'],(name,i)
            assert rr['low_db']<=y['score_dB']<=rr['high_db'],(name,i)
            assert (rr['decision']=='pass')==(y['score_dB']<=d['target_db'])
        assert [rr['parameters'] for rr in d['shortlist']]==[y['x'] for y in ref[:3]]
        for k in (1,3):
            alt=next(a for a in actual if a['name']==name and a['keep']==k)
            assert len(alt['returned'])==k
            item=alt['returned'][0]
            found=next(v for v in d['all'] if v['parameters']==item['x'])
            regret=item['expected_db']-ref[0]['score_dB']
            assert (regret>.1)==(name in ('mirror5','mirror7','cap'))
            if name not in ('mirror5','mirror7','cap'):
                assert [a['x'] for a in alt['returned']]==[a['x'] for a in ref[:k]]
            records.append(dict(study=name,objective=d['objective'],limit_db=d['target_db'],keep=k,total=d['combinations'],
                passing=sum(x['decision']=='pass' for x in d['all']),freddy_parameters=item['x'],
                freddy_score_db=item['actual_db'],independent_score_of_freddy_pick_db=item['expected_db'],
                optimum_parameters=ref[0]['x'],optimum_score_db=ref[0]['score_dB'],penalty_db=regret,
                optimum_peak_upper_db=d['winner']['peak_high_db'],objective_status=d['feasibility'],
                whole_band_at_optimum=d['winner']['peak_decision'],cap_warning=alt['warning']))
    with open('cases/optcomparison.csv','w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(records[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(records)
    print('12 distinct grids: all',sum(len(j['all']) for j in rec+[mirror]),'enclosures checked')
    print('11 proved top threes and one unresolved winning pair')
    print('FREDDY Keep 1 and 3 independently compared. See cases/optcomparison.csv.')
if __name__=='__main__':
    checks();report()
