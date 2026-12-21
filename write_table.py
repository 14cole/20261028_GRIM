from pathlib import Path
from statistics import median
import json
from verify_results import rows
root=Path("results")
stats=json.loads((root/'summary.json').read_text())
allpairs=[]
md="""| Benchmark | Complete pairs | Equal fields | Wall Δ | Solver Δ | Parent RSS Δ | Max child RSS Δ |
|---|---:|---:|---:|---:|---:|---:|
"""
for group,desc in [('pool-main','Pool, main'),('pool-pr79','Pool, PR 79'),('api-main','Full requests, main'),('api-pr79','Full requests, PR 79')]:
 s=stats[group]
 md+=f"| {desc} | {s['identical']}/{s['total_pairs']} | {s['fields_compared']:,} | {s['wall_delta_pct']:+.2f}% | {s['solve_delta_pct']:+.2f}% | {s['parent_delta_pct']:+.2f}% | {s['max_child_delta_pct']:+.2f}% |\n"
 r=rows(root/(group+'.jsonl'))
 for a,b in zip(r[::2],r[1::2]):
    if a['version']:a,b=b,a
    if a['exit']==0:
        assert a['digest']==b['digest'] and a['job']==b['job']
        allpairs.append((a,b))
n=len(allpairs);equal=sum(x['n'] for x,y in allpairs);amplitude=sum(x['n'] for x,y in allpairs if ' bor ' not in x['job'])
d=[100*(b['wall']/a['wall']-1) for a,b in allpairs]
changes=[100*(b['seconds']/a['seconds']-1) for a,b in allpairs]
close=[1000*median(p[i]['close'] for p in allpairs) for i in (0,1)]
md+=f"""
Across {n} completed pairs, all {equal:,} complex values matched bit for bit ({amplitude:,} 2D and {equal-amplitude} BoR, including repeated observations). The median wall change was {median(d):+.2f}% and the median change inside the request timer was {median(changes):+.2f}%. The candidate won {sum(v<0 for v in d)} of {n} by wall time. The individual wall changes ranged from {min(d):+.1f}% to {max(d):+.1f}%. Median ordinary close time was {close[0]:.1f} ms before and {close[1]:.1f} ms after. These are small test workloads on a shared Linux host. Several early pool trials overlapped harness checks. Some individual timing pairs are noisy. The gain is removal of a shutdown hazard. No general speed or RAM saving is established.

The pool-only harness made 45 paired attempts including PEC, surface impedance, sheets, magnetic and nested dielectric, multiple bodies, coated conductor and a sheet bridge. It covered two to four workers, two to eight frequencies, both polarizations, monostatic, compressed, adaptive and recovery paths. The [eight incomplete pairs](results/deferrals.json) were symmetric memory deferrals. They remain in the denominator. The low-level harness deliberately stops before parent fallback. Both sides reported the same dense residual workspace refusal, with no workers lost. We kept the budget intact.

The complete requests used precompiled imports. They include the impedance shield, a bistatic PEC notch and the dielectric gap through run_fresh. The shield and bistatic requests exercised the parent route. The full gap request admitted its workers in the outer execution scope. Both arms agreed on the deferrals. Automatic adaptive mesh runs used default thread controls, the four-frequency nested and coated shapes, and four active workers, including recovery and no-listener cases. These are independent controls, not the Windows B3. The BoR control used the shared pool at 16 modes.
"""
print(md)
