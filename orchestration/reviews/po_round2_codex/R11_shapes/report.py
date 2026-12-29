"""Roll up decision counts and dimensional errors from the completed geometry trials."""
from pathlib import Path
import csv
from statistics import median

root = Path(__file__).resolve().parent
with (root/'cases.csv').open(newline='') as file:
    cases=list(csv.DictReader(file))
with (root/'poses.csv').open(newline='') as file:
    poses=list(csv.DictReader(file))
assert [int(r["case"]) for r in cases]==list(range(1000))
assert len(poses)==24
for row in poses:
    if row["rotate"]==row["translate"]==row["binary32"]=="True":
        ref=cases[int(row['case'])]
        assert all(row[k]==ref[k] for k in ('found','correct','faces_after'))
        for k in ['radius_error_fraction','center_offset_over_radius','axis_error_deg']:
            if ref[k]:
                assert abs(float(row[k])-float(ref[k]))<1e-6
print('Reference solids with matching internal faces removed',
      sum(int(r['faces_after'] or 0)==6*int(r['sides']) for r in cases if r['kind']=='paired_cylinders'))
summary=[]
for kind in sorted(set(r['kind'] for r in cases)):
    sub=[r for r in cases if r['kind']==kind]
    stats={'kind':kind,'cases':len(sub),'expected':sub[0]['expected'],
           'found':sum(r['found']=='True' for r in sub),
           'none':sum(r['found']=='False' for r in sub),
           'exceptions':sum(bool(r['exception']) for r in sub),
           'correct_class':sum(r['correct']=='True' for r in sub)}
    for col in ('center_offset_over_radius','radius_error_fraction','axis_error_deg'):
        values=[float(r[col]) for r in sub if r[col]]
        stats[col+'_median']=median(values) if values else ''
        stats[col+'_max']=max(values) if values else ''
        if col!='axis_error_deg':
            stats[col+'_above_1pct']=sum(x>.01 for x in values) if values else ''
    summary.append(stats)
with (root/'summary.csv').open('w',newline='') as out:
    w=csv.DictWriter(out,fieldnames=list(summary[0]),lineterminator='\n')
    w.writeheader()
    w.writerows(summary)
