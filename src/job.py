"""Process instrumentation for GHOST run_fresh. The child executes the normal worker."""
import os,time,json,resource
from pathlib import Path
def worker(payload):
    from ghost_backend.execution.frequency_sweep import _compute
    start=time.perf_counter()
    f=payload['frequency'];p=Path(os.environ['TRACE'])/(str(f)+'.json')
    info=dict(f=f,start=start,pid=os.getpid(),grant=payload['memory_gib'],cpus=payload['cpus'])
    try:
        if str(f)==os.getenv('INJECT') and not p.exists():raise MemoryError("one injected worker memory refusal")
        result=_compute(payload)
        info['ok']=True
        return result
    finally:
        info.update(end=time.perf_counter(),hwm=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
        p.write_text(json.dumps(info))
