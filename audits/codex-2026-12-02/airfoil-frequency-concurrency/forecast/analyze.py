"""Calculate scheduler overlap bounds, allowing every completion order within the real forecast."""
import argparse
import functools
import itertools
import json
from pathlib import Path

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('input',type=Path)
parser.add_argument('output',type=Path)
args=parser.parse_args()
rows=[]
for s in json.loads(args.input.read_text())['scenarios']:
    width=s['pool_width']
    lo=hi=1
    if width>1:
        plan=s['plans'][-1]
        costs=tuple(r['memory_gib'] for r in plan['records'])
        budget=plan['numerical_budget_gib']
        @functools.lru_cache(None)
        def explore(running,pending):
            running=list(running)
            pending=list(pending)
            used=sum(costs[i] for i in running)
            for i in pending[:]:
                if len(running)<width and used+costs[i]<=budget:
                    pending.remove(i)
                    running.append(i)
                    used+=costs[i]
            n=len(running)
            low=high=n
            if pending and running:
                successors=[]
                for k in range(1,n+1):
                    for completed in itertools.combinations(running,k):
                        successors.append(explore(tuple(sorted(set(running)-set(completed))),tuple(pending)))
                low=max(low,min(x[0] for x in successors))
                high=max(high,max(x[1] for x in successors))
            return low,high
        lo,hi=explore((),tuple(range(len(costs))))
    rows.append(dict(angles=s['angles'],cores=s['cores'],budget_gib=s['budget_gib'],pool=width,
                     first=s['first_frequencies_ghz'],peak_activity_min=lo,peak_activity_max=hi,
                     max_packable_ignoring_order=s['max_packable']))
args.output.write_text(json.dumps(dict(model='Bounds on peak active submissions given successful completion of every admitted job and recovery with zero retained results. Every nonempty completion subset is allowed at a scheduler poll. Peak counts are simulated and timing is not modeled.',rows=rows),indent=1)+'\n')
