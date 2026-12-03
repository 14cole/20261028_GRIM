"""Observe the real TE-to-TM spool handoff on the shipped lossy dielectric square. No solver options are patched."""
import json
import sys
import weakref
from pathlib import Path
from unittest.mock import patch
import numpy as np
from ghost_backend.compressed.operator import StreamedOperator
from ghost_backend.compressed.polarization_cache import SpooledOperator
from ghost_backend.execution.options import EFFICIENT_DEFAULTS, cpu_allocation_scope, execution_scope
from ghost_backend.execution.memory_budget import current
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey, _process_rss_bytes
from ghost_backend.twod.assembly.native import far, near, table
import ghost_backend

def run():
    root=Path(next(iter(ghost_backend.__path__))).resolve()
    fixture='type3_bulk_dielectric.geo'
    snapshot, materials=load_geometry_snapshot(str(root/'geometry/geometries/material_examples'/fixture),{})
    tracked=[]
    reloads=[]
    finalize, load=StreamedOperator.finalize, SpooledOperator.load
    def counted_finalize(obj, oracle):
        out=finalize(obj,oracle)
        tracked.append((type(obj).__name__,weakref.ref(obj)))
        return out
    def counted_load(obj):
        state=current()
        entry=dict(spool_bytes=obj.spool_bytes,entered_with_rss=_process_rss_bytes(),already_loaded=obj.loaded,
                   alive_before=[kind for kind,ref in tracked if ref() is not None],
                   finalized_types=[kind for kind,ref in tracked],grant=state.stable() if state else None)
        reloads.append(entry)
        out=load(obj)
        entry.update(loaded_bytes=obj.loaded_bytes,completed=True)
        return out
    opts=dict(EFFICIENT_DEFAULTS,factorization='compressed',basis_order=1,assembly_threads=1,blas_threads=1,
              mesh_strategy='global',mesh_grading=False)
    with patch.object(StreamedOperator,'finalize',counted_finalize),patch.object(SpooledOperator,'load',counted_load),cpu_allocation_scope(1),execution_scope(opts,limit_blas=True):
        result=solve_monostatic_rcs_2d_survey(snapshot,[1.0],list(range(0,360,2)),geometry_units='meters',
                         material_base_dir=materials,solver_method='experimental_cpu')
    meta=result['metadata']
    fields={key:result['co_solved_samples'][key] for key in ('VV','HH')}
    assert all(len(rows)==180 and all(np.isfinite(complex(r['rcs_amp_real'],r['rcs_amp_imag'])) for r in rows) for rows in fields.values())
    return dict(fixture=fixture,frequency_GHz=1,angle_count=180,polarizations=['TE','TM'],reloads=reloads,
          panels=meta['panel_count'],system_dofs=meta['dense_largest_system'],gate=meta['quality_gate']['passed'],
          max_residual=meta['residual_norm_max'],native=all(f() is not None for f in (far.library,near._dll,table.library)))
if __name__=='__main__':
    record=run()
    print(json.dumps(record))
    Path(sys.argv[1]).write_text(json.dumps(record,indent=2)+'\n')
