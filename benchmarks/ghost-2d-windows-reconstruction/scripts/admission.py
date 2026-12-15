"""Untimed native admission diagnostics. No memory limit or probe is bypassed.

Wrap only the two Python lookup sites in the measured process and forward the
same calls, return values and exceptions. Times include Python overhead and
can include scheduling delay.
"""

import atexit
import builtins
import os
import sys
import threading
from array import array
from collections import defaultdict
from pathlib import Path
from time import perf_counter_ns

import numpy as np
from common import write


def instrument(obs):
    from ghost_backend.execution import memory_budget as budget
    from ghost_backend.twod import solver

    assert sys.platform == "win32" and obs.mode == "stock"
    assert "open" not in solver.__dict__
    original_open = builtins.open
    original_check = budget.MemoryBudget.require_construction
    owned = budget._LOCK._is_owned
    state = threading.local()
    timers = defaultdict(lambda: array("Q"))
    labels = {
        "/sys/fs/cgroup/memory.max": "cgroup_v2_limit",
        "/sys/fs/cgroup/memory/memory.limit_in_bytes": "cgroup_v1_limit",
        "/sys/fs/cgroup/memory.current": "cgroup_v2_usage",
        "/sys/fs/cgroup/memory/memory.usage_in_bytes": "cgroup_v1_usage",
    }
    drives = {
        tag: Path(os.path.abspath(path)).drive.lower() == obs.out.drive.lower()
        for path, tag in labels.items()
    }

    def opening(file, *args, **kw):
        # Other opens, including normal input files, pass through untouched.
        tag = labels.get(file) if isinstance(file, str) else None
        if not tag:
            return original_open(file, *args, **kw)
        construction = getattr(state, "inside", False)
        lock = owned()
        status = "opened"
        t = perf_counter_ns()
        try:
            return original_open(file, *args, **kw)
        except FileNotFoundError:
            status = "missing"
            raise
        except OSError:
            status = "other_os_error"
            raise
        finally:
            stop = perf_counter_ns()
            timers[(tag, status, lock, construction)].append(stop - t)

    def checking(self, *args, **kw):
        prev = getattr(state, "inside", False)
        state.inside = True
        lock = owned()
        t = perf_counter_ns()
        try:
            result = original_check(self, *args, **kw)
        finally:
            stop = perf_counter_ns()
            state.inside = prev
        status = "live" if result["live_check"] else "reused"
        timers[("require_construction", status, lock, True)].append(stop - t)
        return result

    def finish():
        del solver.open
        budget.MemoryBudget.require_construction = original_check
        rows = []
        for (tag, status, lock, construction), times in sorted(timers.items()):
            ns = np.frombuffer(times, dtype=np.uint64)
            rows.append(
                dict(
                    operation=tag,
                    result=status,
                    lock_owned=lock,
                    inside_construction=construction,
                    same_drive_as_output=drives.get(tag),
                    calls=len(ns),
                    sum_s=float(ns.sum()) * 1e-9,
                    median_us=float(np.median(ns)) * 1e-3,
                    p95_us=float(np.percentile(ns, 95)) * 1e-3,
                    p99_us=float(np.percentile(ns, 99)) * 1e-3,
                    max_ms=float(ns.max()) * 1e-6,
                    over_1ms=int((ns > 1_000_000).sum()),
                    over_20ms=int((ns > 20_000_000).sum()),
                    over_250ms=int((ns > 250_000_000).sum()),
                )
            )
        write(obs.out / "admission.json", rows)

    solver.open = opening
    budget.MemoryBudget.require_construction = checking
    atexit.register(finish)
