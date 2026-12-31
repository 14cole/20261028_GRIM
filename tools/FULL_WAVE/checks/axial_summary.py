"""Summarize sampled IDs. The prediction counts entries, not wall time."""
from collections import defaultdict
import sys
from .rocket_report import read


def report(files):
    groups = defaultdict(list)
    for filename in files:
        for row in read(filename):
            key = tuple(row[k] for k in ('cpu','system','threads','native_threads','ghz','kind',
                                         'leaf','tol','gap','strips','dof','quality','spacing'))
            groups[key].append(row)
    for (cpu,system,blas,native,ghz,kind,leaf,tol,gap,count,n,q,spacing),rows in groups.items():
        accepted = [v for r in rows for v in r['accepted']]
        def total(key):
            return sum(r[key] for r in rows)
        print(f'{cpu} {system} BLAS {blas} native {native} {ghz:g} GHz {kind} {q} spacing {spacing} '
              f'leaf {leaf} gap {gap} tolerance {tol:g} currents {n} strips {len(rows)}/{count} '
              f'accepted {len(accepted)}/{total("trials")} estimated entries {total("predicted")/total("full"):.4%} '
              f'max rank {max((a["rank"] for a in accepted),default=None)} '
              f'column check {max((a["error"] for a in accepted),default=None)} '
              f'pilot plus setup {rows[0]["setup_s"]+total("seconds"):.2f} s '
              f'peak {max(r["peak_MiB"] for r in rows):.2f} MiB')


if __name__=='__main__':
    report(sys.argv[1:] or ['results/axial_cost.jsonl'])
