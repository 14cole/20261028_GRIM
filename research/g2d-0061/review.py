"""Recompute the key claims from pinned CSV records. No imports from the submissions."""
from pathlib import Path
from statistics import median
from collections import defaultdict
import json,sys,csv
def read(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def groups(rows,*fields):
    out=defaultdict(list)
    for row in rows:out[tuple(row[f] for f in fields)].append(row)
    return out
def change(x,y):return 100*(float(y)/float(x)-1)
def windows(root):
    def data(k):return read(root/'data'/(k+'.csv'))
    runs,channels,batches,fields=map(data,('runs','channels','batch_audit','field_audit'))
    assert len(runs)==44 and len(batches)==96 and len(fields)==48
    assert all(r['quality']=='True' and r['rhs_request_columns']=='722' for r in runs)
    assert all(b[f+'_failures']=='0' for b in batches for f in ['physical','equilibrated','field'])
    assert all(sorted(int(b['columns']) for b in rows)==[105,256] for rows in groups(batches,'threads','case','arm','polarization').values())
    assert sum(int(b['columns']) for b in batches)==17328
    def identical(rows,*keys):return len({tuple(r[k] for k in keys) for r in rows})==1
    procs={r['sequence']:r for r in data('processes')}
    assert all(procs[r['sequence']]['exit_code']=='0' and procs[r['sequence']]['timeout']=='False' for r in runs)
    ramp=[c for c in channels if c['sequence']=='1']
    assert [int(c['factor_columns']) for c in ramp]==[282,282] and sum(int(c['input_columns']) for c in ramp)==722
    assert int(runs[0]['rhs_factor_columns'])==564
    samples=[c for c in channels if c['case']=='cards']
    assert len(samples)==24
    for c in samples:
        assert float(c['sampled_backward_max'])<=float(c['sampled_backward_limit'])<=1e-12
        assert float(c['scaled_operator_sample_error'])<=float(c['operator_limit'])
    small=[r for r in runs if r['case']!='cards']
    for k,rows in groups(small,'threads','case').items():
        assert {r['arm'] for r in rows}=={'stock','paired','light','dense'}
        assert identical(rows,'mesh_sha256','scene_sha256')
        assert identical([r for r in rows if r['arm'] in ('paired','light')],'field_sha256')
    for k,rows in groups(batches,'threads','case','polarization','batch').items():
        assert identical(rows,'rhs_sha256','dense_x_sha256')
        assert identical([r for r in rows if r['arm']!='stock'],'x_sha256')
    for k,rows in groups([c for c in channels if c['arm'] in ('light','paired')],'threads','case','round','polarization').items():
        assert len(rows)==2 and identical(rows,'operator_record_sha256','inverse_method_sha256'),k
    large=[r for r in runs if r['case']=='cards']
    assert len(large)==12 and identical(large,'mesh_sha256','scene_sha256','field_sha256')
    result=dict(small_columns=17328,first_factor_columns=564,first_requested=722,
           cards_max_sampled=max(float(c['sampled_backward_max']) for c in samples),small_maxima={k:max(float(b[k]) for b in batches) for k in ('physical','equilibrated','field')},
           small_peak_db_phase=[max(float(r['max_abs_'+m+'_above_floor']) for r in fields) for m in ('db','phase_deg')],
           cards_field=large[0]['field_sha256'])
    for threads in ('1','4'):
        info={}
        for key in ('ws_mib','commit_mib','solver_s','process_s'):
            values=[]
            for pair in groups([x for x in large if x['threads']==threads],'round').values():
                light,paired=sorted(pair,key=lambda x:x['arm'])
                assert light['arm']=='light' and paired['arm']=='paired'
                values.append(change(paired[key],light[key]))
            assert len(values)==3
            info[key]=dict(pct=values,median=median(values))
        result[threads]=info
    return result
def opus(root):
    timing=read(root/'results/timing.csv')
    trials=[t for t in timing if t['set']=='3_automatic']
    stats={}
    for (case,),rows in groups(trials,'case_scale_freq').items():
        info={}
        for key in ('wall_s','peak_mib','assembly_s'):
            changes=[];base=[];test=[]
            for pair in groups(rows,'repeat').values():
                f,s=sorted(pair,key=lambda t:t['arm'])
                assert s['arm']=='stock' and f['arm']=='final'
                base.append(float(s[key]));test.append(float(f[key]))
                changes.append(change(s[key],f[key]))
            assert len(changes)==3
            info[key]=dict(ratio_of_medians=change(median(base),median(test)),median_of_pairs=median(changes),pairs=changes)
        stats[case]=info
    stage={}
    for (case,),rows in groups(read(root/'results/stages_final.csv'),'case').items():
        f,s=sorted(rows,key=lambda t:t['arm'])
        stage[case]=float(f['far_s'])/float(s['far_s'])
    assert len(stats)==7 and len(stage)==9
    matched={}
    controls=[t for t in timing if t['set']=='matched_controls']
    for (case,arm),rows in groups(controls,'case_scale_freq','arm').items():
        assert len(rows)==3
        matched.setdefault(case,{})[arm]=dict(seconds=median(float(r['wall_s']) for r in rows),
            field=max(float(r[k]) for r in rows for k in ('field_tm','field_te')))
    return dict(matched=matched,far_ratio=stage,above_stop=sum(x>0.4 for x in stage.values()),cases=stats,
        faster=sum(d<0 for info in stats.values() for d in info['wall_s']['pairs']),
        median={k:median(info[k]['ratio_of_medians'] for info in stats.values()) for k in info})
if __name__=='__main__':
    print(json.dumps({'windows':windows(Path(sys.argv[1])),'opus':opus(Path(sys.argv[2]))},indent=2))
