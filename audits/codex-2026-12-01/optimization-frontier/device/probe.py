"""Measure full-residual storage traffic in the public Dense solve; no GPU is emulated.

python probe.py CANDIDATE CLAUDE_AUDIT SIDES ANGLES disk|memory OUTPUT_DIR
Requires Claude audit at 80a4d9a, path audits/claude-2026-11-26/ghost-backend-audit
"""
import json
import os
from pathlib import Path
import runpy
import sys
import time

repo, audit, sides, angles, storage, target = sys.argv[1:]
os.environ['GRIM_ROOT'] = str(Path(repo).resolve())
for name in ('MKL_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ[name] = '1'
sys.path.insert(0, str(Path(repo,'tools/GHOST').resolve()))
sys.path.insert(0, str(Path(audit).resolve()))
import numpy as np
from ghost_backend.linalg.residual_spool import ResidualSpool
from ghost_backend.twod.assembly.native import near

out = Path(target).resolve()
out.mkdir(parents=True, exist_ok=True)
records = []
for method in ('__init__', '__matmul__', 'restore_into'):
    original = getattr(ResidualSpool, method)

    def timed(self, arg, *args, _method=method, _original=original, **kwargs):
        start = time.perf_counter()
        result = _original(self, arg, *args, **kwargs)
        records.append(dict(method=_method, matrix=list(self.shape), operand=list(arg.shape),
                            seconds=time.perf_counter() - start))
        return result

    setattr(ResidualSpool, method, timed)
os.environ['GHOST_AUDIT_OPTIONS'] = json.dumps(dict(dense_residual_storage=storage))
filename = f"n{sides}_a{angles}_{storage}"
sys.argv = ['timed_job.py',sides,'dense',angles,'1',str(out / (filename+'.npz')),'10']
runpy.run_path(str(Path(audit,'timed_job.py').resolve()),run_name='__main__')
(out/(filename+'_traffic.json')).write_text(json.dumps(dict(native=near.available(),events=records),indent=2)+'\n')
