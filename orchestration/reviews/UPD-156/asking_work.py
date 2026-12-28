"""Work for look_workers.share that asks often whether to stop, as the real one does (for killed_again.py)."""
import multiprocessing
import os
import time


class Asking:
    """Takes ``seconds`` for a part. In a process, it can end the process after some parts, while it asks."""

    done = 0

    def __init__(self, seconds, dies_after=None):
        self.seconds, self.dies_after = seconds, dies_after

    @staticmethod
    def value(part):
        return part * 3 + 1

    def __call__(self, part, cancel_check):
        if multiprocessing.parent_process() is not None and self.dies_after is not None:
            if Asking.done >= self.dies_after:
                event = getattr(cancel_check, '__self__', None)
                if hasattr(event, '_cond'):         # an Event of multiprocessing: it takes a lock to ask it
                    event._cond.acquire()
                os._exit(9)
            Asking.done += 1
        until = time.monotonic() + self.seconds
        while time.monotonic() < until:
            if cancel_check():
                raise InterruptedError('asked to stop')
            sum(range(200))
        return self.value(part)
