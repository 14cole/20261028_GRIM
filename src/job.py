"""Audit the worker's real LU copy checks without changing the decision."""
import os,time,json,resource
from pathlib import Path
from unittest.mock import patch
def worker(payload):
    from ghost_backend.execution.frequency_sweep import _compute
    from ghost_backend.linalg import residual_spool as sp
    from ghost_backend.execution import dense_memory as dm
    from ghost_backend.execution.options import option
    from ghost_backend.compressed.worker_pool import retained_bytes
    from ghost_backend.twod.solver import _process_rss_bytes,_solve_memory_limit_gb
    start=time.perf_counter()
    f=payload['frequency'];p=Path(os.environ['TRACE'])/(str(f)+'.json')
    current=sp.copy_fits
    info=dict(f=f,start=start,pid=os.getpid(),grant=payload['memory_gib'],cpus=payload['cpus'],initial=_process_rss_bytes(),copies=[],scratch=[])
    def copy(size,extra_bytes=0):
        ok=current(size,extra_bytes)
        initial_ok=ok
        released=0
        if not ok and os.getenv('HEAP_PROBE')=='1':
            # glibc only. Return unused pages to the OS, then repeat the production capacity check.
            import ctypes
            before=_process_rss_bytes()
            ctypes.CDLL(None).malloc_trim(0)
            released=before-_process_rss_bytes()
            ok=current(size,extra_bytes)
        rss=_process_rss_bytes()
        retained=retained_bytes()
        use=max(size,rss)+retained
        need=size+max(sp.COPY_MARGIN_BYTES,size//8)+int(extra_bytes)+sp._PENDING_WORKSPACE_BYTES
        limit=_solve_memory_limit_gb(use/1024**3)*1024**3
        info['copies'].append(dict(rss=rss,initial_ok=initial_ok,released=released,size=size,live=use,workspace=extra_bytes,need=need,limit=limit,
                                  margin=limit-use-need,ok=ok,storage=option('dense_residual_storage','auto')))
        return ok
    original=dm.scratch_available
    def scratch(*a,**kw):
        r=original(*a,**kw)
        if not r[0]:info['scratch'].append('backing' if 'RAM-backed' in r[1] else 'unavailable')
        else:info['scratch'].append('admitted')
        return r
    try:
        if str(f)==os.getenv('INJECT') and not p.exists():raise MemoryError('injected memory refusal')
        with patch.object(sp,'copy_fits',copy),patch.object(dm,'scratch_available',scratch):
            result=_compute(payload)
        info['ok']=True
        return result
    finally:
        info.update(end=time.perf_counter(),hwm=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
        p.write_text(json.dumps(info))
