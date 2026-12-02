"""Counterfactual fixed-duration replay. Not a measurement of candidate wall speed."""
import json,sys
from pathlib import Path

def replay(path):
    a=json.loads(Path(path).read_text())
    e=a['execution']
    records=a['plans'][-1]['records']
    limits=e['memory_budget_gib']-e['interpreter_reservation_gib']
    order={r['frequency']:r['cost'] for r in records}
    ram={r['frequency']:r['memory_gib'] for r in records}
    duration={s['frequency']:s['end']-s['start'] for s in a['intervals']}
    rules={'shipping_cost': lambda f:order[f], 'index':lambda f:f,'largest_reservation': lambda f:ram[f],
           'cost_over_ram': lambda f:order[f]/ram[f], 'cost_times_ram':lambda f:order[f]*ram[f],
           'longest_measured_oracle':lambda f:duration[f], 'longest_by_measured_per_ram_oracle':lambda f:duration[f]/ram[f]}
    def run(priority):
        pending=sorted(order,key=lambda f:(-priority(f), f))
        now=0.
        active={}
        while pending or active:
            for f in pending[:]:
                if len(active)<e['workers'] and sum(ram[k] for k in active)+ram[f]<=limits:
                    active[f]=now+duration[f]
                    pending.remove(f)
            if not active: raise ValueError('cannot admit any')
            now=min(active.values())
            active={k:v for k,v in active.items() if v>now+1e-8}
        return round(now,3)
    return dict(path=path,seconds={k:run(v) for k,v in rules.items()})
print(json.dumps([replay(s) for s in sys.argv[1:]],indent=2))
