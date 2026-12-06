import json
from contextlib import ExitStack
from unittest.mock import patch
from ghost_backend.execution import options, selection
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.linalg.hierarchical import HierarchicalProbeStall
from ghost_backend.twod import solver
from test_certified_dense_retry import forecast

profile = dict(options.EFFICIENT_DEFAULTS, ram_budget_gib=6.)
attempts = []

def phase(**kwargs):
    active = options.current_options()
    row = [kwargs['frequencies_ghz'][0], active['basis_order'], active['factorization']]
    attempts.append(row)
    if row == [3., 2, 'compressed']:
        raise HierarchicalProbeStall('synthetic quadratic probe cap')
    return dict(samples=[], co_solved_samples={'VV': [], 'HH': []}, metadata={})

def plan(kwargs, opts, certified=False, checkpoint=None):
    return dict(forecast(opts['basis_order']), retry_order=['dense'])

with ExitStack() as stack:
    stack.enter_context(options.execution_scope(profile))
    stack.enter_context(patch.object(solver, '_detect_available_gb', return_value=16.))
    stack.enter_context(patch('ghost_backend.twod.preparation.prepare_geometry', return_value=(None, None, {}, 1.)))
    stack.enter_context(patch('ghost_backend.twod.adaptive_geometry.eligible_snapshot', return_value=(True, '')))
    stack.enter_context(patch('ghost_backend.twod.adaptive_geometry.initial_coarsening', return_value=4.))
    stack.enter_context(patch.object(selection, 'select_backend', side_effect=plan))
    stack.enter_context(patch.object(solver, 'solve_monostatic_rcs_2d', side_effect=phase))
    stack.enter_context(patch.object(solver, '_finish_certified_2d_pair', side_effect=lambda base, fine, policy: fine))
    args=dict(geometry_snapshot={}, frequencies_ghz=[3.,4.], elevations_deg=[0.,90.])
    result=run_fresh(solver.solve_monostatic_rcs_2d_certified, args, profile, 'double', True, frequency_workers=1)
print(json.dumps(dict(attempts=attempts,frequency_execution=result['metadata']['frequency_execution'])))
assert attempts == [[3.,2,'compressed'],[3.,2,'dense'],[3.,3,'dense'],[4.,2,'compressed'],[4.,3,'compressed']]
