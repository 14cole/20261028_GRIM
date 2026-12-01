"""Time one fresh production solver invocation on the shared fixed-reference pentagon."""
import argparse
import hashlib
import json
import resource
import sys
import time
from pathlib import Path

start = time.perf_counter()
parser = argparse.ArgumentParser()
parser.add_argument('root', type=Path)
parser.add_argument('out', type=Path)
parser.add_argument('--tones', type=int, default=13)
args = parser.parse_args()
sys.path.insert(0, str(args.root.resolve()/'tools/GHOST'))
import numpy as np
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.execution.options import cpu_allocation_scope, efficient_defaults
from ghost_backend.twod import solver, geometry

snapshot = build_geometry_snapshot(*parse_geometry(Path(__file__).with_name('pentagon.geo').read_text()))
frequencies = np.linspace(2.,15.,args.tones)
angles = np.arange(0.,360.,2.)
build = solver._build_panels
exponent = geometry._wedge_exponent
meshes = []
calls = 0
def record_build(*a, **kw):
    panels = build(*a, **kw)
    coordinates = np.array([[*p.p0,*p.p1] for p in panels], dtype='<f8')
    meshes.append((len(panels),hashlib.sha256(coordinates.tobytes()).hexdigest()))
    return panels
def record_exponent(*a, **kw):
    global calls
    calls += 1
    return exponent(*a, **kw)
solver._build_panels = record_build
geometry._wedge_exponent = record_exponent
options = dict(efficient_defaults(), factorization='dense', assembly_threads=1, blas_threads=1,
               basis_order=1, mesh_strategy='global', mesh_grading=True)
with cpu_allocation_scope(1):
    result = solver.solve_monostatic_rcs_2d(
        geometry_snapshot=snapshot, frequencies_ghz=frequencies.tolist(), elevations_deg=angles.tolist(),
        geometry_units='meters', mesh_reference_ghz=15., execution_options=options)
elapsed = time.perf_counter()-start
meta=result['metadata']
fields={k:np.asarray([complex(row['rcs_amp_real'],row['rcs_amp_imag']) for row in rows]) for k,rows in result['co_solved_samples'].items()}
residuals={k+'_residual':np.asarray([row['linear_residual'] for row in rows]) for k,rows in result['co_solved_samples'].items()}
np.savez_compressed(args.out.with_suffix('.npz'),frequencies=frequencies,angles=angles,**fields,**residuals)
record = dict(wall_seconds=elapsed, peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
              calls=calls, meshes=meshes, information=meta.get('information',[]),warnings=meta.get('warnings',[]),
              quality=meta['quality_gate']['passed'],mesh_certified=meta.get('mesh_convergence_certified'))
args.out.with_suffix('.json').write_text(json.dumps(record,indent=2))
print(args.out,round(elapsed,3),calls)
