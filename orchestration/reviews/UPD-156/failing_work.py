"""Work that goes wrong in a process and not in a thread, for processes.py."""
import multiprocessing
import time


class Failing:
    def __init__(self, kind):
        self.kind = kind

    def __call__(self, part, cancel_check):
        if multiprocessing.parent_process() is not None:
            raise self.kind(f'part {part} went wrong')
        time.sleep(.3)
        return part
