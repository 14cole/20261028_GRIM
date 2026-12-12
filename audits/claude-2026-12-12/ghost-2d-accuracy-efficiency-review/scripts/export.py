import sys, os, json
from pathlib import Path
import numpy as np
root, outdir = sys.argv[1], Path(sys.argv[2]); outdir.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, root)
from ghost_backend.execution.options import execution_scope
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod.samples import compact_samples
from ghost_backend.twod.solver import solve_monostatic_rcs_2d, solve_bistatic_rcs_2d
from ghost_backend.io.grim import export_result_to_grim
geo = root + '/ghost_backend/geometry/geometries/material_examples/type4_pec_backed_coating.geo'
snap, d = load_geometry_snapshot(geo, {})
opts = dict(basis_order=1, mesh_strategy='global', factorization='dense', assembly_threads=1, blas_threads=1)
for compact in (False, True):
    tag = 'c' if compact else 'd'
    with execution_scope(opts, limit_blas=True):
        ctx = compact_samples() if compact else None
        if ctx: ctx.__enter__()
        mono = solve_monostatic_rcs_2d(snap, [1.0, 1.5], np.arange(0, 360, 10.).tolist(), material_base_dir=d, geometry_units='meters')
        bi = solve_bistatic_rcs_2d(snap, [1.0, 1.5], [0., 33.3333333, 90., -45.], np.arange(0, 360, 6.).tolist(), material_base_dir=d, geometry_units='meters')
        if ctx: ctx.__exit__(None, None, None)
    print(tag, 'mono', [Path(p).name for p in export_result_to_grim(mono, str(outdir/('mono_'+tag+'.grim')))])
    print(tag, 'bi', [Path(p).name for p in export_result_to_grim(bi, str(outdir/('bi_'+tag+'.grim')))])
