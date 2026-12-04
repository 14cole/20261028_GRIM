"""Record real admission outcomes and allocator boundaries without changing their return values."""
import hashlib
import inspect
import json
import runpy
import sys
import time
from pathlib import Path
from functools import wraps

import psutil
import numpy as np

root, geom, ghz, out, *rest = sys.argv[1:]
out = Path(out)
sys.path.insert(0, str(Path(root).resolve()/'tools/GHOST'))
from ghost_backend.twod import solver
from ghost_backend.twod.assembly import scatter
from ghost_backend.execution import options, memory_budget, dense_memory, selection, memory

proc = psutil.Process()
channel = {}

def emit(name, **fields):
    m = proc.memory_info()
    with out.with_suffix('.events.jsonl').open('a', encoding='utf-8') as f:
        print(json.dumps(dict(t=time.monotonic_ns(), name=name, channel=channel,
                              working_set=m.rss, private_commit=getattr(m, 'private', None), **fields), default=str), file=f)

original_channel = solver.solve_monostatic_rcs_2d_single_polarization
@wraps(original_channel)
def phase(*args, **kwargs):
    global channel
    bound = inspect.signature(original_channel).bind_partial(*args, **kwargs).arguments
    opts = options.current_options() or {}
    channel = dict(mode=opts.get('factorization'), p=opts.get('basis_order'),
                   hp=bound['geometry_snapshot'].get('_2d_hp_coarsening'), pol=bound['polarization'])
    emit('phase_enter')
    try:
        return original_channel(*args, **kwargs)
    except BaseException as exc:
        emit('phase_refusal', why=str(exc))
        raise
    finally:
        emit('phase_exit')
        channel={}
solver.solve_monostatic_rcs_2d_single_polarization = phase

def trace(module, name, context):
    if not hasattr(module, name):
        return
    old = getattr(module, name)
    @wraps(old)
    def call(*args, **kwargs):
        info = context(args, kwargs)
        if info is None:
            return old(*args, **kwargs)
        emit(name+'_enter', **info)
        try:
            value = old(*args, **kwargs)
        except BaseException as exc:
            emit(name+'_refusal', error=type(exc).__name__, why=str(exc), **info)
            raise
        if name=='_spool_headroom':
            info=dict(info,available_bytes=int(value))
        emit(name+'_pass', **info)
        return value
    setattr(module,name,call)

def allocation(args, kwargs):
    n = args[0]
    plan = dense_memory.current(n) or {}
    request = selection.current_request_selection() or {}
    return dict(n=n,count=args[1] if len(args)>1 else kwargs.get('count',1),
                context=request.get('selection_context'), granted=request.get('admission_budget_gib'),
                residual=plan.get('residual_storage'), reserved_target=plan.get('selection_target_bytes'))
for key in ('admit_regional_retry_matrices','admit_regional_matrices','admit_regional_dense_matrices'):
    trace(dense_memory,key,allocation)
trace(dense_memory,'admit_spool',lambda a,k:dict(n=len(a[0]),matrix_bytes=a[0].nbytes))
trace(memory,'release_free_heap',lambda a,k:{})
trace(dense_memory,'_spool_headroom',lambda a,k:dict(matrix_floor=a[0]))
trace(scatter,'_prepare_system',lambda a,k:dict(destination=bool(k.get('destination') is not None or len(a)>3 and a[3] is not None)))
trace(memory_budget.MemoryBudget,'require_additional',
      lambda a,k:dict(bytes=a[1],context=a[2]) if any(w in str(a[2]).lower() for w in ('regional','residual workspace')) else None)

emit('start')
sys.argv = [str(Path(__file__).with_name('cert.py')), root, geom, ghz, str(out), *rest]
try:
    runpy.run_path(sys.argv[0],run_name='__main__')
finally:
    try:
        libraries = [m.path for m in proc.memory_maps() if any(p in m.path.lower() for p in ('ghost_','openblas')) and Path(m.path).suffix.lower() in ('.so','.dll')]
    except psutil.Error:
        libraries=[]
    emit('end',native=libraries)
