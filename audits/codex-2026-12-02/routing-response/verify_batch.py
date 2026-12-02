"""Compare each backend's raw estimate with the scheduler's submitted estimate."""
import json
import sys
from pathlib import Path
from unittest.mock import patch

from ghost_backend.execution.options import (
    EFFICIENT_DEFAULTS, cpu_allocation_scope, execution_scope, validate_options,
)
from ghost_backend.hpc.scheduler import predict_2d_resources_many
from ghost_backend.linalg.hierarchical import factor_mode
from ghost_backend.twod import solver


def check_geometry(fixture, ghz):
    phases = []
    original = solver._estimate_memory_gb

    def capture(*args, **kwargs):
        peak = original(*args, **kwargs)
        memory = kwargs['dense_resources'].get('memory_estimate', {})
        phases.append(dict(mode=factor_mode(), model=memory.get('model'),
                           dofs=kwargs['system_dofs'], reported_gib=peak,
                           phase_peak_gib=(memory.get('peak_bytes') or 0) / 2**30,
                           storage=memory.get('residual_storage'), spool=memory.get('scratch_bytes')))
        return peak

    options = validate_options(dict(EFFICIENT_DEFAULTS, factorization='automatic',
                                    mesh_strategy='global', basis_order=1, mesh_grading=False))
    with cpu_allocation_scope(3), execution_scope(options), patch.object(solver, '_estimate_memory_gb', capture):
        result = predict_2d_resources_many(fixture, [ghz], ['TE', 'TM'], 'meters', 100_000,
                                           n_angles=180, solver_method='experimental_cpu')
    records = {
        pol: [dict(mode=mode, peak_gib=plan['peak_gb'],
                   reported_model=(plan.get('memory_estimate') or {}).get('model'))
              for mode, plan in detail['backend_candidates'].items()]
        for (_, pol), detail in result.items()
    }
    return dict(case=fixture.stem, seen=phases, end=records)


if __name__ == '__main__':
    root = Path(sys.argv[1])
    for filename, frequency in [('thin6000.geo', 9.), ('dense10000.geo', 2.)]:
        print(json.dumps(check_geometry(root / filename, frequency)))
