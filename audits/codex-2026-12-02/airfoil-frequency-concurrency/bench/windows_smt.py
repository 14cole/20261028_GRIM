"""Exercise the shipped Solver tab with a parent-only Windows SMT planning experiment."""
import json
import os
import platform
import sys
from pathlib import Path
from unittest.mock import patch


def main():
    import psutil
    from gui_sweep import main as launch
    from ghost_backend.execution import frequency_sweep
    from ghost_backend.execution.options import allocated_cpu_budget, blas_core_budget

    route = sys.argv.pop(1)
    output = Path(sys.argv[2]).resolve()
    affinity = psutil.Process().cpu_affinity()
    host = dict(route=route, platform=platform.platform(), cpu=platform.processor(),
                physical=psutil.cpu_count(logical=False), logical=psutil.cpu_count(),
                affinity=affinity, allocated=allocated_cpu_budget(), physical_budget=blas_core_budget(),
                total_gib=psutil.virtual_memory().total / 2**30,
                available_gib=psutil.virtual_memory().available / 2**30)
    print(json.dumps(host), flush=True)
    if sys.platform != 'win32' or host['physical_budget'] != 2 or len(affinity) != 4 or host['allocated'] != 4:
        raise SystemExit('This experiment requires two available physical cores and four logical CPUs in affinity.')
    if route not in ('A', 'B'):
        raise ValueError(route)
    calls = []

    def logical_budget(physical):
        logical = min(len(psutil.Process().cpu_affinity()), allocated_cpu_budget())
        calls.append(dict(physical_input=physical, logical_output=logical, pid=os.getpid()))
        return logical

    if route == 'B':
        # The unmodified Windows helper returns its physical-core argument. The replacement
        # is reached only by the fresh automatic sweep planner, in the parent process.
        with patch.object(frequency_sweep, '_quota_cpu_budget', logical_budget):
            status = launch()
        assert calls and all(row['physical_input'] == 2 and row['logical_output'] == 4 for row in calls)
    else:
        status = launch()
    (output / 'smt-host.json').write_text(json.dumps(dict(**host, planner_calls=calls), indent=2))
    return status


if __name__ == '__main__':
    sys.exit(main())
