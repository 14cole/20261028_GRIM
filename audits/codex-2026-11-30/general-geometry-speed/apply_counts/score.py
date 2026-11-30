"""Break down measured full, restricted and adjoint work without double counting."""
from pathlib import Path
from collections import Counter
import json
root=Path(__file__).resolve().parent
summary={}
for path in sorted((root/'results').glob('*.json')):
    record=json.loads(path.read_text())
    rows=[]
    for operator in map(int,record['low_rank_far_rows']):
        events=[e for e in record['events'] if e['operator']==operator]
        for kind in ('full','range','subset'):
            for trans in (0,1,2):
                match=[e for e in events if e['kind']==kind and e['trans']==trans]
                if not match:continue
                rows.append(dict(operator=operator,kind=kind,trans=trans,calls=len(match),
                   widths=dict(sorted(Counter(e['rhs'] for e in match).items())),
                   calls_by_site=dict(sorted(Counter(e['caller'] for e in match).items())),
                   rhs=sum(e['rhs'] for e in match),secs=sum(e['seconds'] for e in match),
                   whole_domain_calls=sum(e['h']==e['n'] and e['w']==e['n'] for e in match),
                   eligible_far_secs=sum(e['far_s'] for e in match)))
    elig=[e for e in rows if e['kind']=='full' and e['trans']==0]
    excess=sum(e['eligible_far_secs'] for e in elig)
    prev=json.loads((root.parent/'shared'/'results'/(record['case']+'-0-apply-180.json')).read_text())
    delt=prev['applications']['original_packed']['median_wall_s']-prev['applications']['shared_packed']['median_wall_s']
    conversion=prev['conversion_seconds']
    summary[record['case']]=dict(trace_wall_s=record['wall_s'],matched_fields=record['field_differences'],
                operators=rows,eligible_far_seconds=excess,eligible_percent=100*excess/record['wall_s'],
                measured_180rhs_break_even_op0=conversion/delt,full_forward_equivalents={r['operator']:r['rhs']/180 for r in elig},
                conversion_op0_seconds=conversion)
(root/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
for name,row in summary.items():
    print(name,[(r['operator'],r['kind'],r['trans'],r['widths'],round(r['secs'],3),round(r['eligible_far_secs'],3)) for r in row['operators']],
        row['full_forward_equivalents'],row['eligible_percent'],row['measured_180rhs_break_even_op0'])
