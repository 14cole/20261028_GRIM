"""A process of a PO run is ended from outside at a bad moment: the run must still finish.

    killed_again.py [asking] [starting] [started] [random=N] [often]        with PYTHONPATH = the checkout and its tools/GHOST; SEED

asking   the process ends while it asks whether to stop, so that whatever this takes is never given back
starting a process ends while another one is being started
started  a process ends when another one has just started, but Python's pool hasn't noted that one yet. The pool then ends the
         processes that it knows, and waits for the new one, which nobody ends
random   N runs, in each of which one process is killed at a random moment
often    how often, and for how long, a process asks

A run that takes too long counts as WRONG. Where each thread stands is printed then, and the script goes on.
"""
import concurrent.futures.process as pools
from multiprocessing.context import SpawnProcess
import faulthandler
import glob
import os
import random
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest import mock

import psutil

from asking_work import Asking
from GRIM_Backend.po.calculation import look_workers
from ghost_backend.bor import near_parallel     # noqa: F401  loaded before the time is taken

wrong = 0
FOLDER = tempfile.mkdtemp(prefix='upd156-')
tempfile.tempdir = FOLDER


def tell(right, text):
    global wrong
    wrong += not right
    print(('right ' if right else 'WRONG ') + text, flush=True)


def children():
    there = []
    for child in psutil.Process().children(recursive=True):
        try:
            if 'resource_tracker' not in ' '.join(child.cmdline()):
                there.append(child)
        except psutil.Error:
            pass    # it has just ended
    return there


def clean():
    """End what a stuck run left behind, and say what it was."""
    left = []
    for child in children():
        left.append(f'process {child.pid}')
        try:
            child.kill()
        except psutil.Error:
            pass
    left += [Path(folder).name for folder in glob.glob(os.path.join(FOLDER, 'grim-po-*'))]
    return left


def run(work, parts, limit, cancel_check=None, meanwhile=lambda: None):
    """(seconds, what each part gave, error) of a run in a thread of its own, or None if it is stuck."""
    found, problems = {}, []

    def go():
        try:
            # Processes from the start, and four of them also where little memory is free
            with mock.patch.object(look_workers, 'WORTH_SECONDS', 0.), mock.patch.object(look_workers, '_PROCESS_BYTES', 1):
                look_workers.share(work, range(parts), 4, found.__setitem__, cancel_check)
        except BaseException as problem:
            problems.append(problem)

    thread = threading.Thread(target=go, name='the run', daemon=True)
    began = time.monotonic()
    thread.start()
    meanwhile()
    thread.join(limit)
    if thread.is_alive():
        return None
    return time.monotonic() - began, found, problems


def judge(name, came, parts, stuck_after):
    if came is None:
        print(f'--- where each thread stands after {stuck_after:.0f} s', flush=True)
        faulthandler.dump_traceback(file=sys.stdout, all_threads=True)
        left = clean()
        tell(False, f'{name}: STUCK for {stuck_after:.0f} s; {len(left)} left behind')
        for folder in glob.glob(os.path.join(FOLDER, 'grim-po-*')):
            try:
                os.rename(folder, folder.replace('grim-po-', 'stuck-'))
            except OSError:
                pass
        return
    seconds, found, problems = came
    time.sleep(.05)
    left = clean()
    right = not problems and found == {part: Asking.value(part) for part in range(parts)} and not left
    if not right or name.startswith('a process ends'):
        tell(right, f'{name}: {len(found)} of {parts} parts, {problems}, {seconds:.1f} s, left behind {left}')
    return right


def part_asking():
    for number in (0, 1, 2):
        parts = 200
        judge(f'a process ends while it asks whether to stop, after {number} parts', run(Asking(.05, dies_after=number), parts, 25.), parts, 25.)
    # The same, and the run is canceled at the same time
    began = time.monotonic()
    came = run(Asking(.05, dies_after=1), 400, 25., cancel_check=lambda: time.monotonic() - began > 3.)
    if came is None:
        judge('canceled after a process ended while it asked', came, 400, 25.)
    else:
        left = clean()
        tell(len(came[2]) == 1 and isinstance(came[2][0], InterruptedError) and not left and came[0] < 6.,
             f'canceled after a process ended while it asked: {came[2]}, {came[0]:.1f} s, left behind {left}')


def part_starting():
    """The n-th process ends while the next one is being started. That takes longer on Windows than on Linux."""
    spawn = pools.ProcessPoolExecutor._spawn_process
    for ends, during in ((1, 2), (1, 3), (2, 3), (1, 4), (3, 4)):
        started = []

        def slowly(self):
            started.append(1)
            if len(started) == during:
                there = sorted(children(), key=lambda child: child.create_time())
                there[ends - 1].kill()
                time.sleep(.4)
            spawn(self)

        with mock.patch.object(pools.ProcessPoolExecutor, '_spawn_process', slowly):
            parts = 200
            judge(f'a process ends (number {ends}) while number {during} is being started', run(Asking(.05), parts, 25.), parts, 25.)


def part_started():
    start, spawn = SpawnProcess.start, pools.ProcessPoolExecutor._spawn_process
    for ends, after in ((1, 2), (2, 3), (1, 4)):
        processes, at, noticed = [], [], []

        def noted(self):
            at[:] = [self]
            spawn(self)

        def then(self):
            start(self)
            processes.append(self)
            if len(processes) == after:
                processes[ends - 1].kill()
                until = time.monotonic() + 10.
                while not at[0]._broken and time.monotonic() < until:
                    time.sleep(.01)
                noticed.append(bool(at[0]._broken))
                time.sleep(.2)      # the pool has ended the others by then

        with mock.patch.object(pools.ProcessPoolExecutor, '_spawn_process', noted), mock.patch.object(SpawnProcess, 'start', then):
            parts = 1000 if os.name == 'nt' else 200        # On Windows the threads would have done 200 before the last process has started.
            came = run(Asking(.05), parts, 40.)
        judge(f'a process ends (number {ends}) when number {after} has just started', came, parts, 40.)
        if noticed != [True]:
            tell(False, f'      this did not happen, so nothing was tested: {len(processes)} processes started, noticed {noticed}')


def part_random(times=100):
    seed = int(os.environ.get('SEED', '1'))
    chance, rights, longest, killed = random.Random(seed), 0, 0., []
    for number in range(times):
        wait, parts = chance.uniform(.0, 3.5 if os.name == 'nt' else 2.), 500

        def kill():
            time.sleep(wait)
            until = time.monotonic() + 3.
            while time.monotonic() < until:
                there = children()
                if there:
                    try:
                        chance.choice(there).kill()
                        killed.append(number)
                        return
                    except psutil.Error:
                        pass
                time.sleep(.005)

        came = run(Asking(.04), parts, 40., meanwhile=kill)
        rights += bool(judge(f'seed {seed}, try {number}, killed after {wait:.2f} s', came, parts, 40.))
        longest = max(longest, 0. if came is None else came[0])
    tell(rights == times, f'{rights} of {times} runs ended right, in {len(killed)} of them a process was killed; the longest took {longest:.1f} s')


def part_often():
    """How long a process is busy with asking, in the real calculation."""
    import numpy as np
    import multiprocessing
    from processes import finned_tube, looks
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    body, at = MeshBody(MeshShape(finned_tube())), looks(48)
    event = multiprocessing.get_context('spawn').Event()
    count, spent = [0], [0.]

    def asks():
        began = time.perf_counter()
        event.is_set()
        spent[0] += time.perf_counter() - began
        count[0] += 1
        return False

    began = time.perf_counter()
    body.fields(at, [6., 8.], workers=1, cancel_check=asks)
    seconds = time.perf_counter() - began
    print(f'      a process asks {count[0] / seconds:.0f} times a second, {100 * spent[0] / seconds:.2f} percent of its time; {np.__version__}', flush=True)


if __name__ == '__main__':
    print('Python', sys.version.split()[0], sys.platform, os.cpu_count(), 'processors', flush=True)
    for name in sys.argv[1:] or ['often', 'asking', 'starting', 'random']:
        began = time.monotonic()
        name, _, number = name.partition('=')
        globals()['part_' + name](*([int(number)] if number else []))
        print(f'   {name}: {time.monotonic() - began:.0f} s', flush=True)
    print(f'{wrong} WRONG', flush=True)
    sys.stdout.flush()
    os._exit(0)
