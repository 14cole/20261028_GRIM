"""Read-only observation at the process-contact and planning boundaries."""
import json, os, time
from pathlib import Path
def event(**values):
    record=dict(monotonic=time.monotonic(), pid=os.getpid(), **values)
    with open(Path(os.environ['STUDY_OUT'])/'events.jsonl','a') as file:
        file.write(json.dumps(record,default=str)+'\n')
def measured_compute(payload):
    from ghost_backend.execution import frequency_sweep as sweep
    event(event='worker_start', frequency=payload['frequency'], cpus=payload['cpus'], ram_gib=payload['memory_gib'])
    try:
        result=sweep._compute(payload)
    except BaseException as exc:
        event(event='worker_error',frequency=payload['frequency'],error=repr(exc))
        raise
    event(event='worker_end',frequency=payload['frequency'])
    return result
