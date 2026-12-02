"""A spawn-picklable wrapper; the worker and all numerics are unchanged."""
import json
import os
from pathlib import Path
import time


def event(kind, **data):
    record = dict(t=time.monotonic(), pid=os.getpid(), kind=kind, **data)
    with (Path(os.environ['SCHEDULE_OUT']) / 'events.jsonl').open('a') as stream:
        stream.write(json.dumps(record) + '\n')


def solve_worker(payload):
    from ghost_backend.execution.frequency_sweep import _compute
    event('worker_start', frequency=payload['frequency'], cpus=payload['cpus'],
          ram=payload['memory_gib'], scratch=payload.get('temporary_disk_bytes', 0))
    result = _compute(payload)
    event('worker_end', frequency=payload['frequency'])
    return result
