"""Run scripts/benchmark_twod_direct_flux.py unchanged and also record what its report omits.
usage: bx.py GHOST_ROOT OUT.json <arguments of the benchmark driver>
Adds: stage seconds, retained operator bytes, tiles/blocks, peak RSS of child processes, CPU seconds."""
import json, os, sys, resource
root, out = sys.argv[1:3]; sys.argv = ['benchmark_twod_direct_flux.py'] + sys.argv[3:]
os.chdir(root); sys.path.insert(0, root)
import argparse
from pathlib import Path
from scripts import benchmark_twod_direct_flux as b
keep = {}
_solve = b.solve_monostatic_rcs_2d
def solve(*a, **k):
    r = _solve(*a, **k); keep['meta'] = r['metadata']; return r
b.solve_monostatic_rcs_2d = solve
p = argparse.ArgumentParser()
p.add_argument('case'); p.add_argument('method'); p.add_argument('--direct', action='store_true'); p.add_argument('--threads', type=int, default=4)
p.add_argument('--check-native', action='store_true'); p.add_argument('--seed', type=int, default=501782); p.add_argument('--save', type=Path); p.add_argument('--reference', type=Path)
args = p.parse_args()
try: rep = b.run(args)
except Exception as exc: rep = dict(case=args.case, direct=args.direct, threads=args.threads, seed=args.seed, error=f'{type(exc).__name__}: {exc}'[:300])
m = keep.get('meta') or {}
cf = m.get('compressed_factors') or []
c = [x.get('compressed') or {} for x in cf]
rep.update(method=args.method, stages=(m.get('runtime_profile') or {}).get('stage_seconds'), retained_bytes=[x.get('retained_bytes') for x in c], operator=[x.get('operator') for x in c],
           operator_max_rank=[x.get('max_rank') for x in c], inverse_ranks=[[q.get('max_rank') for q in (x.get('preconditioners') or [])] for x in cf],
           factor_bytes=[[q.get('bytes') or q.get('factor_bytes') for q in (x.get('preconditioners') or [])] for x in cf],
           coefficients_each=[x.get('geometry_coefficients') for x in c], projection_check=[x.get('projection_check') for x in c], condition=m.get('condition_est_max'),
           children_peak_mib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss/1024, cpu_seconds=sum(resource.getrusage(resource.RUSAGE_SELF)[:2]) + sum(resource.getrusage(resource.RUSAGE_CHILDREN)[:2]))
json.dump(rep, open(out, 'w'), indent=1); print(json.dumps({k: v for k, v in rep.items() if k != 'stages'}))
