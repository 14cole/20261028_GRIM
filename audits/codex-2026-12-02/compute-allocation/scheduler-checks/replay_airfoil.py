"""Reclassify unused worker CPU grants with the archived controller budgets and measured PID intervals.

Usage: python replay_airfoil.py candidate/analysis.json candidate2/analysis.json
Analysis is limited to first worker start through last worker finish; no synthetic timings.
Inputs come from audits/codex-2026-12-02/airfoil-frequency-concurrency.
"""
import json, sys
from collections import defaultdict
from pathlib import Path

def score(file):
    a=json.loads(Path(file).read_text())
    execution=a['execution']
    planner=a['plans'][-1]
    capacity=execution['cpu_budget']
    solve_budget=execution['memory_budget_gib']-execution['interpreter_reservation_gib']
    reserve={s['frequency']:s['memory_gib'] for s in planner['records']}
    schedule=a['intervals']
    boundaries=sorted({t for i in schedule for t in (i['start'],i['end'])})
    durations=defaultdict(float)
    unused=defaultdict(float)
    for start,end in zip(boundaries,boundaries[1:]):
        t=(start+end)/2
        active=[i for i in schedule if i['start']<=t<i['end']]
        pending=[i for i in schedule if i['start']>t]
        used=sum(i['cpus'] for i in active)
        memory=sum(reserve[i['frequency']] for i in active)
        if used>=capacity:
            reason='all_grants_in_use'
        elif not pending:
            reason='tail_no_more_to_launch'
        elif min(reserve[i['frequency']] for i in pending)+memory>solve_budget:
            reason='no_waiting_frequency_fits_ram'
        else:
            reason='eligible_or_in_dispatch'
        durations[reason]+=end-start
        unused[reason]+=(capacity-used)*(end-start)
    return dict(file=file, wall_secs=round(a['seconds'],2), cpu_seconds=a['cpu_seconds'],
                average_total_tree_cores=round(a['cpu_seconds']/a['seconds'],3),
                pool_lifetime=round(boundaries[-1]-boundaries[0],3),
                seconds={k: round(v,3) for k,v in durations.items()},
                unassigned_core_seconds={k: round(v,3) for k,v in unused.items()})
print(json.dumps([score(f) for f in sys.argv[1:]],indent=2))
