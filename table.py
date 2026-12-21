"""Render the timing table for the report from the workload records."""
from score import *
def table(rows):
    validate(rows)
    data=compare(rows)
    print('| Geometry | Family | Unknowns | Auto s | Two s | Four s | Two vs Auto | Four vs Auto | Deferred at 2 / 4 |')
    print('|---|---|---:|---:|---:|---:|---:|---:|---:|')
    for name in FIRST+SECOND:
        q,u=[r for r in data if r['case']==name and r['arm'] in ('2','4')]
        print('| {case} | {family} | {min_n}–{max_n} | {wall_auto:.2f} | {wall_trial:.2f} | {four:.2f} | {wall_pct:+.1f}% | {d:+.1f}% | {deferrals} / {retry} |'.format(
         **q,four=u['wall_trial'],d=u['wall_pct'],retry=u['deferrals']))
if __name__=='__main__':
    table(read('all.gz')+read('extra.gz'))
