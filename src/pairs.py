"""Summaries of repeated trials. Assembly wall is the 'operators' stage within each backend."""
from pathlib import Path
from collections import defaultdict
from statistics import median
import csv,json
def emit(path,rows):
    with open(path,'w',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
rows=[]
for case in ('metal','pair','magnet'):
    stats={}
    for arm in ('main','numpy','native'):
        s=[json.loads(Path('bench',f'time-{case}-{rep}-{arm}.json').read_text()) for rep in (1,2,3)]
        assert all(q['gate'] for q in s)
        if arm=='main':base=s[0]
        assert all(all(q[k]==base[k] for k in ('field_sha','input_sha','unknowns','operators','irank','backend')) for q in s)
        data=dict(case=case,arm=arm,wall_s=median(x['seconds'] for x in s),cpu_s=median(x['cpu'] for x in s),
                  rss_mib=median(x['peak'] for x in s),operators_s=median(x['stages']['operators'] for x in s),
                  factor_s=median(x['stages']['factorization'] for x in s))
        stats[arm]=data
        for k in ('wall_s','operators_s'):
            data[k+'_delta_pct']=100*(data[k]/stats['main'][k]-1)
        rows.append(data)
        print(case,arm,*[round(data[k],4) for k in ('wall_s','rss_mib','operators_s','wall_s_delta_pct','operators_s_delta_pct')])
emit('tables/assembly.csv',rows)
allruns=defaultdict(list)
for r in csv.DictReader(open('tables/sweeps.csv')):
    allruns[(r['case'],r['arm'].rstrip('12'))].append(r)
stats=[]
for (case,arm),runs in allruns.items():
    m=lambda v,k:median(float(j[k]) for j in v)
    metric=lambda k:m(runs,k)
    baseline=allruns[(case,'main')]
    entry=dict(case=case,arm=arm,runs=len(runs),wall_s=metric('wall_s'),rss_mib=metric('rss_mib'),pss_mib=metric('pss_mib'),
               wall_change_pct=100*(metric('wall_s')/m(baseline,'wall_s')-1),
               rss_change_pct=100*(metric('rss_mib')/m(baseline,'rss_mib')-1))
    stats.append(entry)
    print(case,arm,round(entry['wall_s'],2),round(entry['rss_mib']),round(entry['wall_change_pct'],1))
emit('tables/schedule.csv',stats)
