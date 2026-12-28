"""Share the looks of an estimate among the processors.

Python runs one thread at a time in most of this work, so threads alone gain little. A run
that is long enough to be worth it therefore gets processes of its own. The threads begin at
once, and go on until the first process is ready.
"""
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from concurrent.futures.process import BrokenProcessPool
import multiprocessing
import pickle
from pathlib import Path
import queue
import tempfile
import threading
import time

import psutil

# Seconds of work left for the threads that make processes worth their start.
WORTH_SECONDS = 5.0
# What a process needs for itself; what it holds of the body comes on top.
_PROCESS_BYTES = 300 * 1024 ** 2
_CHECK_SECONDS = 0.1

_work = None    # in a process: what computes a part


def stop_if(cancel_check):
    if cancel_check is not None and cancel_check():
        raise InterruptedError("Mesh estimate canceled; existing file kept.")


def _begin(file, stop):
    """Get a new process ready."""
    global _work
    from ghost_backend.bor.near_parallel import _watch_parent
    _watch_parent()
    work = pickle.loads(Path(file).read_bytes())
    _work = lambda part: work(part, lambda: stop.value)


def _compute(part):
    return _work(part)


class _Processes:
    """Processes that put (part, what they made of it, error, True) in ``found``."""

    def __init__(self, count, payload, found):
        self.parts, self.room, self._found = set(), 2 * count, found
        self._folder = tempfile.TemporaryDirectory(prefix="grim-po-", ignore_cleanup_errors=True)
        file = Path(self._folder.name) / "body.bin"
        file.write_bytes(payload)
        spawn = multiprocessing.get_context("spawn")
        # Not an Event: a process that is ended while it asks one would keep its lock for good.
        self._stop = spawn.RawValue("b", 0)
        self._pool = ProcessPoolExecutor(count, spawn, _begin, (str(file), self._stop))

    def give(self, part):
        from ghost_backend.compressed.tile_processes import _without_main_module
        from ghost_backend.execution.runtime import single_thread_worker_environment

        def done(future):
            error = BrokenProcessPool() if future.cancelled() else future.exception()
            self._found.put((part, None if error else future.result(), error, True))

        self.parts.add(part)
        # A new process needs neither GRIM's windows nor the script that asked for this.
        with _without_main_module(), single_thread_worker_environment():
            future = self._pool.submit(_compute, part)
        future.add_done_callback(done)

    def close(self):
        self._stop.value = 1
        if self._pool._broken:
            # Python has ended the processes that it knew. It would wait for good for another one
            # that was just being started.
            for process in list(self._pool._processes.values()):
                process.terminate()
        self._pool.shutdown(wait=True, cancel_futures=True)
        self._folder.cleanup()


def _started(work, workers, parts, found):
    """The processes that there is work and memory for, or None."""
    from ghost_backend.execution.options import process_pool_width

    try:
        payload = pickle.dumps(work, pickle.HIGHEST_PROTOCOL)
        memory = psutil.virtual_memory().available // 2 // (_PROCESS_BYTES + 3 * len(payload))
        count = min(process_pool_width(workers), parts, memory)
        return _Processes(int(count), payload, found) if count > 1 else None
    except Exception:       # the threads do it alone
        return None


def share(work, parts, workers, keep, cancel_check=None):
    """Call ``keep(part, work(part, cancel_check))`` in this thread for every part, in any order.

    ``work`` goes to the processes pickled, and so do ``parts``, which must be hashable.
    """
    waiting, found = deque(parts), queue.SimpleQueue()
    total, over, ready = len(waiting), threading.Event(), threading.Event()
    threads, processes = [], None

    def stopped():
        return over.is_set() or (cancel_check is not None and cancel_check())

    def here():
        while not (over.is_set() or ready.is_set()):
            try:
                part = waiting.popleft()
            except IndexError:
                return
            made = error = None
            try:
                made = work(part, stopped)
            except BaseException as problem:
                error = problem
            found.put((part, made, error, False))

    def begin():
        """As many threads as there are workers, or parts."""
        threads[:] = [thread for thread in threads if thread.is_alive()]
        for _ in range(min(max(1, workers), len(waiting)) - len(threads)):
            threads.append(threading.Thread(target=here, name="grim-po", daemon=True))
            threads[-1].start()

    begun, done = time.monotonic(), 0
    may_start = workers > 1 and not multiprocessing.current_process().daemon
    begin()
    try:
        while done < total:
            stop_if(cancel_check)
            spent = time.monotonic() - begun
            if may_start and waiting and (
                    spent * max(1.0, len(waiting) / (done + len(threads))) > WORTH_SECONDS):
                may_start, processes = False, _started(work, workers, len(waiting), found)
            while processes is not None and len(processes.parts) < processes.room:
                try:
                    part = waiting.popleft()
                except IndexError:
                    break
                try:
                    processes.give(part)
                except Exception as problem:
                    found.put((part, None, BrokenProcessPool(str(problem)), True))
                    break
            try:
                part, made, error, by_process = found.get(timeout=_CHECK_SECONDS)
            except queue.Empty:
                if processes is None:
                    begin()
                continue
            if isinstance(error, BrokenProcessPool) or (
                    by_process and processes is None and isinstance(error, InterruptedError)):
                # A process could not start, or was ended from outside, and the others were told
                # to stop: the threads do the rest.
                if processes is not None:
                    processes.close()
                    processes = None
                    ready.clear()
                waiting.append(part)
                begin()
                continue
            if error is not None:
                stop_if(cancel_check)
                raise error
            if by_process and processes is not None:
                ready.set()
                processes.parts.discard(part)
            done += 1
            keep(part, made)
    finally:
        over.set()
        if processes is not None:
            processes.close()
        for thread in threads:
            thread.join()
