"""Exercise the public fresh runner with a declared numerical stall at a mesh step.

The fixture retains a small result between frequencies to measure the lower second
grant, without a full numerical run. The native Windows and Linux jobs supply the
field and solver evidence. Run with the product root as the sole argument.
"""
import json
import sys
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch

root = Path(sys.argv[1])
sys.path.insert(0, str(root / 'tools/GHOST'))
from ghost_backend.execution import options, selection
from ghost_backend.execution.fresh_sweep import run_fresh
from ghost_backend.linalg.hierarchical import HierarchicalProbeStall
from ghost_backend.twod import adaptivity, solver

def evaluate(outer_limit):
    records = []
    rss_grant = 2.0
    profile = dict(options.EFFICIENT_DEFAULTS, ram_budget_gib=rss_grant)
    def plan(arguments, active, certified):
        grant = options.allocated_memory_budget()
        degree = active['basis_order']
        return dict(requested='adaptive', automatic_policy=True, selected='compressed',
            retry_order=[], dense_peak_gib=1., admission_budget_gib=grant,
            angle_batch_size=8, candidates={'compressed': dict(cost=1., peak_gb=.3),
            'dense': dict(cost=2., peak_gb=1.)}, meshes=[dict(unknowns=2000,
            polarization=pol, backend_memory_plans={'dense':{'residual_storage':'memory'}}) for pol in ('TE','TM')])
    def job(**kwargs):
        f = kwargs['frequencies_ghz'][0]
        record = dict(frequency=f, grant=options.allocated_memory_budget(), attempts=[])
        records.append(record)
        def low(**unused):
            active = options.current_options()
            record['attempts'].append((active['basis_order'], active['factorization']))
            if active['factorization']=='compressed':
                raise HierarchicalProbeStall('declared test stall')
            return {'metadata':{'panel_count':20, 'linear_node_count':80}}
        with options.execution_scope(dict(profile,factorization='compressed')), options._AUTOMATIC_REQUEST.override(True):
            result = adaptivity._run_certified(low, {}, kwargs, None, None, initial_coarsening=4.)
        record['receipts'] = [s.get('dense_retry') for s in result['metadata']['adaptive_mesh']['steps']]
        return dict(metadata={}, sample_payload=b'a' * (2**20), samples=[], co_solved_samples=dict(VV=[], HH=[]))
    with ExitStack() as st:
        st.enter_context(options.execution_scope(profile, memory_budget_gib=outer_limit))
        st.enter_context(patch.object(selection,'select_backend',side_effect=plan))
        st.enter_context(patch('ghost_backend.twod.preparation.prepare_geometry',return_value=(None,None,{},1.)))
        st.enter_context(patch('ghost_backend.twod.adaptive_geometry.eligible_snapshot',return_value=(True,'')))
        st.enter_context(patch.object(solver,'_finish_certified_2d_pair',side_effect=lambda base,fine,policy:fine))
        st.enter_context(patch.object(solver,'_merge_frequency_results',side_effect=lambda items,freqs:next(iter(items))))
        try:
            run_fresh(job,dict(frequencies_ghz=[3.,3.1],elevations_deg=[0.,180.]),profile,'double',True,frequency_workers=1)
            result='published'
        except HierarchicalProbeStall:
            result='refused'
    return dict(outer_limit=outer_limit,outcome=result,records=records)

cases = [evaluate(None),evaluate(1.5)]
print(json.dumps(cases,indent=2))
