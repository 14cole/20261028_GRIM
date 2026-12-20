"""Read compact telemetry. Occupied time is measured in granted slots, not CPU utilization."""
import csv
from pathlib import Path
from statistics import median
from collections import defaultdict
from math import isclose
root=Path('tables')
def read(name):
    with (root/(name+'.csv')).open() as f:return list(csv.DictReader(f))
def write(name,rows):
    with (root/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def occupancy(sweep,jobs):
    cap=float(sweep['effective_gib'])
    workers=int(sweep['workers'])
    reserve=.5*workers
    jobs=[{k:float(j[k]) for k in ('start','end','cpus','grant_gib')} for j in jobs]
    times=sorted({j[k] for j in jobs for k in ('start','end')})
    total=blocked=tail=0.
    for l,r in zip(times,times[1:]):
        active=[j for j in jobs if j['start']<=l<j['end']]
        pending=[j for j in jobs if j['start']>l]
        cpu=sum(j['cpus'] for j in active)
        grant=reserve+sum(j['grant_gib'] for j in active)
        total+=cpu*(r-l)
        if pending and len(active)<workers and cpu<4 and grant+min(j['grant_gib'] for j in pending)>cap:
            blocked+=(4-cpu)*(r-l)
        if not pending:tail+=(4-cpu)*(r-l)
    assert isclose(total,sum(j['cpus']*(j['end']-j['start']) for j in jobs))
    slots=4*float(sweep['wall'])
    return dict(case=sweep['case'],arm=sweep['arm'],allocated_slot_seconds=total,slot_seconds=slots,
                fraction=total/slots,clock_before_first_job=times[0],blocked_slot_seconds=blocked,
                last_wave_idle_slot_seconds=tail)

def main():
    runs=read('sweeps')
    rows=read('frequencies')
    write('capacity',[occupancy(r,[j for j in rows if j['case']==r['case'] and j['arm']==r['arm']]) for r in runs])
    contrasts=[]
    for candidate in runs:
        case,arm=candidate['case'],candidate['arm']
        if arm.startswith('main'):continue
        suffix=arm[-1] if arm[-1:].isdigit() else ''
        for base in ['main','native','schedule']:
            if base!='main' and not arm.startswith('both'):continue
            control=next((c for c in runs if c['case']==case and c['arm']==base+suffix),None)
            if not control:continue
            row=dict(case=case,arm=arm,compared_to=base+suffix)
            for k in ('wall','rss_mib','op_sum','hfill_sum','retry_sum','worker_sum','factor_sum'):
                row[k+'_delta']=float(candidate[k])-float(control[k])
                row[k+'_pct']=100*row[k+'_delta']/float(control[k]) if float(control[k]) else None
            row['equal_digest']=control['fields_sha']==candidate['fields_sha']
            contrasts.append(row)
    if contrasts:write('contrasts',contrasts)
    air={a:{int(float(j['ghz'])):j for j in rows if j['case']=='air' and j['arm']==a} for a in ('main','main2','native','both','both2')}
    parts=[]
    for f in range(1,11):
        row=dict(ghz=f)
        for a,d in air.items():
            if d:
                for k in ('n','cpus','backend','grant_gib','elapsed','operators_s','hmatrix_assembly_s','factorization_s','condition_estimation_s','failures','retry_wall_s','operator_rank','inverse_rank','retained_mib','coefficients'):
                    row[a+'_'+k]=d[f][k]
        parts.append(row)
    write('airfoil',parts)
if __name__=='__main__':main()
