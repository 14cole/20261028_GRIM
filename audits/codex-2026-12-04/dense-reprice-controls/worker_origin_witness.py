import json
from queue import Queue
from unittest.mock import patch
from ghost_backend.execution import frequency_sweep, options, selection
from ghost_backend.twod import solver
from ghost_backend.linalg.hierarchical import HierarchicalProbeStall
from test_certified_dense_retry import forecast

out=[]
for preselected in (False,True):
    prior=forecast(2)
    prior.update(admission_budget_gib=2.,reason='compressed worker admitted')
    payload=dict(solver='solve_monostatic_rcs_2d_certified',frequency=3.,frequencies=[3.,4.],
        arguments=dict(geometry_snapshot={},elevations_deg=[0.,90.]),options=dict(options.EFFICIENT_DEFAULTS),
        cpus=1,memory_gib=2.,precision='double',selection=prior if preselected else None, certified=True)
    events=[]
    def phase(**kwargs):
        events.append((options.current_options()['factorization'], options.allocated_memory_budget(), options.has_memory_booking()))
        raise HierarchicalProbeStall('synthetic finite probe stall')
    with patch('ghost_backend.twod.preparation.prepare_geometry',return_value=(None,None,{},1.)), \
        patch('ghost_backend.twod.adaptive_geometry.eligible_snapshot',return_value=(True,'')), \
        patch('ghost_backend.twod.adaptive_geometry.initial_coarsening',return_value=4.), \
        patch.object(frequency_sweep,'_PROGRESS',Queue()), patch.object(selection,'select_backend',return_value=prior), \
        patch.object(solver,'solve_monostatic_rcs_2d',side_effect=phase), patch.object(selection,'dense_retry_selection') as reprice:
        try: frequency_sweep._compute(payload)
        except HierarchicalProbeStall: pass
        else: raise AssertionError('unexpected publication')
        reprice.assert_not_called()
    assert events==[('compressed',2.,True)], events
    out.append(dict(preselected=preselected,events=events,dense_retry_calls=reprice.call_count))
print(json.dumps(out,indent=2))
