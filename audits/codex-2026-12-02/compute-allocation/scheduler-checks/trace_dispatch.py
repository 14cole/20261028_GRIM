"""Use production fresh scheduling and admission with deterministic forecasts and a virtual executor.

Run against main 3fef600: PYTHONPATH=/path/to/repo/tools/GHOST python trace_dispatch.py
No numerical work is performed. Each job lasts its assigned number of virtual ticks, regardless
of its grant. Reservations, dispatch order, and CPU grants are produced by the scheduler.
"""
import json
from collections import namedtuple
from concurrent.futures import Future
from contextlib import ExitStack
from unittest.mock import patch
from ghost_backend.execution import frequency_sweep, options, selection
from ghost_backend.twod import solver

Job = namedtuple('Job', 'reservation cost ticks')
class FakePool:
    def __init__(self, clock, specs):
        self.clock, self.specs = clock, specs

    def submit(self, fn, payload):
        f = Future()
        freq = int(payload['frequency'])
        f.freq, f.grant = freq, payload['cpus']
        f.end = self.clock[0] + self.specs[freq - 1].ticks
        f.set_result(dict(frequency=freq, profile=None, result=None, warning=None))
        return f

    def shutdown(self, **kwargs):
        pass

def trace(name, cores, budget, specs):
    clock = [0]
    active = []
    def wait(running, **unused):
        end = min(f.end for f in running)
        active.append(dict(start=clock[0], end=end, frequencies=sorted(f.freq for f in running),
                           assigned_cores=sum(f.grant for f in running)))
        clock[0] = end
        return {f for f in running if f.end == end}, set()
    def forecast(args, opts, certified):
        unit = specs[int(args['frequencies_ghz'][0]) - 1]
        return dict(selected='dense', candidates={'dense':dict(cost=unit.cost,
                                                           peak_gb=unit.reservation / 1.25)})
    with ExitStack() as stack:
        stack.enter_context(patch.object(options, 'blas_core_budget', return_value=cores))
        stack.enter_context(patch.object(frequency_sweep, '_quota_cpu_budget', side_effect=lambda n:n))
        stack.enter_context(patch.object(selection, 'select_backend', side_effect=forecast))
        stack.enter_context(patch.object(frequency_sweep, 'wait', side_effect=wait))
        stack.enter_context(patch.object(frequency_sweep, 'ProcessPoolExecutor',return_value=FakePool(clock,specs)))
        frequencies=list(range(1,len(specs)+1))
        out=frequency_sweep.compute_parallel(solver.solve_monostatic_rcs_2d_survey,
               dict(frequencies_ghz=frequencies), None, None, dict(factorization='dense'), 'double',False,'auto',budget)
    assert out['completed'] == frequencies
    return dict(case=name, cores=cores, budget_gib=budget, available_compute_gib=budget-out['details']['interpreter_reservation_gib'],
                selected_width=out['details']['workers'], maximum_in_flight=out['details']['maximum_active_workers'],
                peak_reserved_gib=out['details']['peak_reserved_gib'], intervals=active)

cases = [
    ('equal_10_seven_cores', 7, 20, [Job(.25, 10, 1)]*10),
    ('one_memory_heavy_five_small', 8, 6.1, [Job(.25, 10, 1)]*5+[Job(3.9, 90, 5)]),
    ('widest_smallest_set_only',8,6.1,[Job(.25,10,1)]*4+[Job(3.8,30,1)]*4),
    ('four_cap_12_cores',12,20,[Job(.25,10,1)]*12),
]
print(json.dumps([trace(*case) for case in cases],indent=2))
