"""Replay a recorded native Automatic job without observation hooks and compare the public fields."""
import argparse
import json
from pathlib import Path
import resource
import sys
import time
import numpy as np

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('checkout',type=Path);p.add_argument('record_dir',type=Path);a=p.parse_args()
sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'))
from ghost_backend.execution.options import automatic_run,cpu_allocation_scope
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
d=a.record_dir; r=json.loads((d/'record.json').read_text())
angles=np.arange(0,360,2); start=time.monotonic();snap=build_geometry_snapshot(*parse_geometry((d/'input.geo').read_text()))
profile=automatic_run('monostatic'); f=r.get('frequency_ghz',4.2 if r['shape']=='kite' else 2.5)
with cpu_allocation_scope(1):
    res=solve_monostatic_rcs_2d_certified(geometry_snapshot=snap,frequencies_ghz=[f],elevations_deg=angles.tolist(),geometry_units='meters',execution_options=dict(profile['execution_options'],blas_threads=1,assembly_threads=1),solver_method=profile['solver_method'],mesh_convergence_policy=r['policy'])
out={'angles':angles}
for ch,p in [('VV','TE'),('HH','TM')]:
    out[p]=np.array([complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in res['co_solved_samples'][ch]])
np.savez_compressed(d/'plain.npz',**out)
with np.load(d/'published.npz') as z:
    ident=all(np.array_equal(out[p],z[p]) for p in ['TE','TM'])
m=res['metadata']; g=m['mesh_convergence']
log=dict(certified=m['mesh_convergence_certified'],identical_fields=ident,panels=m['panel_count'],order=m['polynomial_degree'],elapsed_seconds=time.monotonic()-start,process_peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,complex_max_normalized=g['complex_max_normalized'],estimated_published_complex_max_normalized=g.get('estimated_published_complex_max_normalized'),quality_passed=m['quality_gate']['passed'])
(d/'plain.json').write_text(json.dumps(log,indent=2)+'\n')
print(log)
assert ident and log['certified'] and log['quality_passed']
