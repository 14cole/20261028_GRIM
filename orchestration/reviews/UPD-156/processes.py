"""The PO solver's looks in processes: what happens when a process dies, does not start, starts late, or the run is canceled.

    processes.py [PART ...]         with PYTHONPATH = the checkout and its tools/GHOST

Every case has to give the field that one thread gives, or end as asked, and leave neither a process nor a folder behind.
"""
import concurrent.futures.process as pools
import glob
import multiprocessing
import os
import random
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from unittest import mock

import numpy as np
import psutil

from failing_work import Failing
from GRIM_Backend.po.calculation import look_workers, mesh_estimate
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape

wrong = 0
FOLDER = tempfile.mkdtemp(prefix='upd156-')
tempfile.tempdir = FOLDER


def tell(right, text):
    global wrong
    wrong += not right
    print(('right ' if right else 'WRONG ') + text, flush=True)


def finned_tube(around=40, rings=30):
    """A rocket: a pointed tube with two fins, so that rays bounce."""
    turn = np.linspace(0., 2 * np.pi, around + 1)[:-1]
    z = np.concatenate([np.linspace(1., .7, 12), np.linspace(.69, 0., rings)])
    r = np.where(z > .7, .05 * np.sqrt(np.clip((1. - z) / .3, 0., 1.)), .05)
    ring = np.stack([r[:, None] * np.cos(turn), r[:, None] * np.sin(turn), np.repeat(z[:, None], around, axis=1)], axis=-1)
    faces = []
    for i in range(len(z) - 1):
        for j in range(around):
            a, b, c, d = ring[i, j], ring[i + 1, j], ring[i + 1, (j + 1) % around], ring[i, (j + 1) % around]
            faces += [(a, b, c), (a, c, d)]
    end = np.array([0., 0., 0.])
    faces += [(ring[-1, (j + 1) % around], ring[-1, j], end) for j in range(around)]
    for side in (1., -1.):
        a, b, c, d = np.array([[side * .05, 0., .2], [side * .05, 0., .02], [side * .15, 0., .02], [side * .15, 0., .12]])
        faces += [(a, b, c), (a, c, d), (a, c, b), (a, d, c)]
    faces = np.array(faces)
    area = np.linalg.norm(np.cross(faces[:, 1] - faces[:, 0], faces[:, 2] - faces[:, 0]), axis=1)
    return faces[area > 1e-9]


def looks(count):
    az, el = np.radians(np.linspace(0., 350., count)), np.radians(np.where(np.arange(count) % 2, 10., 0.))
    return np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], axis=1)


LOOKS, GHZ = looks(48), [6., 8.]
MANY = looks(480)
body = None
wanted = many = None


def run(workers=4, worth=0., slow=.04, at=LOOKS, **options):
    """The field, with every look a little slower in this process, so that the processes get their share."""
    compute, here = mesh_estimate._Looks.__call__, []

    def slowly(work, at, cancel_check):
        here.append(at)
        time.sleep(slow)
        return compute(work, at, cancel_check)

    with mock.patch.object(look_workers, 'WORTH_SECONDS', worth), mock.patch.object(mesh_estimate._Looks, '__call__', slowly):
        began = time.monotonic()
        try:
            field = body.fields(at, GHZ, workers=workers, **options)
            return field, len(here), time.monotonic() - began
        except BaseException as problem:
            return problem, len(here), time.monotonic() - began


def judge(name, found, parts_here=None, wanted=None):
    field, here, seconds = found
    wanted = globals()['wanted'] if wanted is None else wanted
    parts = len(range(0, len(wanted), mesh_estimate._LOOKS_PER_TASK))
    if isinstance(field, BaseException):
        text, right = f'{type(field).__name__}: {field}', False
    else:
        off = np.abs(field - wanted).max() / np.abs(wanted).max()
        text, right = f'{off:.1e} of the peak off', off < 1e-11
    if parts_here is not None and right:
        right = parts_here(here, parts)
    left = clean()
    tell(right and not left, f'{name}: {text}, {here} of {parts} parts in this process, {seconds:.1f} s{left}')


def clean():
    time.sleep(.1)
    children = [child for child in psutil.Process().children(recursive=True) if 'resource_tracker' not in ' '.join(child.cmdline())]
    folders = glob.glob(os.path.join(FOLDER, 'grim-po-*'))
    threads = [thread.name for thread in threading.enumerate() if thread.name.startswith('grim-po')]
    return ''.join(f', LEFT BEHIND: {what} {found}' for what, found in (('processes', children), ('folders', folders), ('threads', threads)) if found)


def some(here, parts):
    return here < parts


def every(here, parts):
    return here >= parts


def part_same():
    judge('one process per core', run(4), some)
    judge('two workers', run(2), some)
    judge('one worker', run(1), every)
    judge('too short for processes', run(4, worth=1e6), every)
    before = run(4)[0]
    tell(all(np.array_equal(run(4)[0], before) for _ in range(3)), 'four runs after each other give the same field bit for bit')
    tell(np.array_equal(before, wanted), 'processes give the field of one thread bit for bit')


def part_late():
    """Processes that need long until they are ready: the threads do nearly all."""
    began = look_workers._Processes.__init__

    def late(self, count, payload, found):
        began(self, count, payload, found)
        file = Path(self._folder.name) / 'body.bin'
        file.rename(file.with_suffix('.later'))
        threading.Timer(4., lambda: file.with_suffix('.later').exists() and file.with_suffix('.later').rename(file)).start()

    with mock.patch.object(look_workers._Processes, '__init__', late):
        judge('the body of the processes is missing at first', run(4))


def part_unstarted():
    """The n-th process cannot be started."""
    spawn = pools.ProcessPoolExecutor._spawn_process
    for nth in (1, 2, 3, 4):
        for kind in (OSError, MemoryError, PermissionError):
            count = []

            def failing(self):
                count.append(1)
                if len(count) >= nth:
                    raise kind('no more processes')
                spawn(self)

            with mock.patch.object(pools.ProcessPoolExecutor, '_spawn_process', failing):
                judge(f'process {nth} cannot start ({kind.__name__})', run(4))
    with mock.patch.object(look_workers.tempfile, 'TemporaryDirectory', side_effect=OSError('disk full')):
        judge('no room for the folder', run(4), every)
    with mock.patch.object(look_workers.pickle, 'dumps', side_effect=MemoryError()):
        judge('no memory for the copy of the body', run(4), every)
    with mock.patch.object(look_workers.psutil, 'virtual_memory', return_value=mock.Mock(available=400 * 1024 ** 2)):
        judge('little memory left', run(4), every)


def part_killed(times=12):
    """A process ends at any moment."""
    global many
    many = body.fields(MANY, GHZ, workers=4) if many is None else many
    chance = random.Random(3)
    for number in range(times):
        stop = threading.Event()
        ended = []

        def killer(wait=chance.uniform(.05, 1.8)):
            time.sleep(wait)
            while not stop.is_set() and not ended:
                children = [child for child in psutil.Process().children() if 'resource_tracker' not in ' '.join(child.cmdline())]
                if children:
                    try:
                        chance.choice(children).kill()
                        ended.append(1)
                    except psutil.Error:
                        pass
                time.sleep(.01)

        thread = threading.Thread(target=killer)
        thread.start()
        found = run(4, slow=.05, at=MANY)
        stop.set()
        thread.join()
        judge(f'a process killed ({len(ended)}), try {number + 1}', found, wanted=many)


def part_error():
    """A part fails in a process, and one in a thread."""
    for kind in (ValueError, MemoryError, OSError):
        kept, began = [], time.monotonic()
        try:
            with mock.patch.object(look_workers, 'WORTH_SECONDS', 0.):
                look_workers.share(Failing(kind), range(40), 4, lambda part, made: kept.append(part))
            text = 'NO ERROR'
        except BaseException as problem:
            text = f'{type(problem).__name__}: {problem}'
        left = clean()
        tell(text.startswith(kind.__name__) and not left, f'an error in a process: {text}, {time.monotonic() - began:.1f} s{left}')
    said = []

    def report(*done):
        said.append(done)
        if len(said) == 5:
            raise RuntimeError('the listener failed')

    field, here, seconds = run(4, report=report)
    left = clean()
    tell(isinstance(field, RuntimeError) and not left, f'an error in the listener: {type(field).__name__}: {field}, {seconds:.1f} s{left}')


def part_canceled(times=14):
    chance, longest = random.Random(5), 0.
    for number in range(times):
        at = time.monotonic() + chance.uniform(0., 1.8)
        field, here, seconds = run(4, slow=.05, at=MANY, cancel_check=lambda: time.monotonic() > at)
        after = time.monotonic() - at
        longest = max(longest, after)
        left = clean()
        if not isinstance(field, InterruptedError) or left or after > 2.:
            tell(False, f'canceled, try {number + 1}: {type(field).__name__}, {after:.2f} s later{left}')
    tell(longest < 2., f'canceled at {times} moments: ended at most {longest:.2f} s later, nothing left behind')


def part_together():
    """Two runs at the same time, as from two windows."""
    found = [None, None]

    def one(number):
        found[number] = body.fields(LOOKS, GHZ, workers=2)

    with mock.patch.object(look_workers, 'WORTH_SECONDS', 0.):
        threads = [threading.Thread(target=one, args=(number,)) for number in (0, 1)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
    left = clean()
    main = sys.modules['__main__']
    tell(all(field is not None and np.abs(field - wanted).max() < 1e-11 * np.abs(wanted).max() for field in found) and not left
         and getattr(main, '__file__', None) is not None, f'two runs at the same time, and the main module is as before{left}')


SCRIPT = """
import os, sys, time
import numpy as np
print('begun', flush=True)
from GRIM_Backend.po.calculation import look_workers, mesh_estimate
from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
look_workers.WORTH_SECONDS = 0.
compute = mesh_estimate._Looks.__call__
here = []
def slowly(work, at, cancel_check):
    here.append(at); time.sleep(float(os.environ['SLOW']))
    return compute(work, at, cancel_check)
mesh_estimate._Looks.__call__ = slowly
data = np.load(os.environ['BODY'])
field = MeshBody(MeshShape(data['mesh'])).fields(data['looks'], data['ghz'].tolist(), workers=4)
print('field', float(np.abs(field - data['wanted']).max() / np.abs(data['wanted']).max()), len(here), flush=True)
"""


def part_scripts():
    """From a script without a guard, from the command line, and from standard input. The script must run only once."""
    folder = Path(tempfile.mkdtemp())
    np.savez(folder / 'body.npz', mesh=finned_tube(), looks=LOOKS, ghz=GHZ, wanted=wanted)
    (folder / 'plain.py').write_text(SCRIPT)
    environment = dict(os.environ, BODY=str(folder / 'body.npz'), SLOW='.05', TEMP=FOLDER, TMP=FOLDER, TMPDIR=FOLDER)
    for name, command, given in (('a script without a guard', [str(folder / 'plain.py')], None), ('python -c', ['-c', SCRIPT], None), ('standard input', ['-'], SCRIPT)):
        said = subprocess.run([sys.executable, '-W', 'ignore', *command], input=given, capture_output=True, text=True, env=environment, timeout=100)
        line = next((x for x in said.stdout.splitlines() if x.startswith('field')), 'field nan 0')
        off, here = line.split()[1:]
        left = clean()
        tell(said.stdout.count('begun') == 1 and float(off) < 1e-11 and int(here) < 12 and not left,
             f'{name}: begun {said.stdout.count("begun")} time, {off} off, {here} of 12 parts in the script itself{left} {said.stderr[-300:]}')
    # The script is killed in the middle: its processes end, too.
    process = subprocess.Popen([sys.executable, '-W', 'ignore', str(folder / 'plain.py')], env=dict(environment, SLOW='2'), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    watched, children, until = psutil.Process(process.pid), [], time.monotonic() + 20.
    while len(children) < 3 and time.monotonic() < until:
        time.sleep(.05)
        children = watched.children(recursive=True)
    time.sleep(.6)
    children = watched.children(recursive=True)
    process.kill()
    process.wait()
    _, alive = psutil.wait_procs(children, timeout=5.)
    tell(len(children) >= 2 and not alive, f'a script that is killed: its {len(children)} processes ended, {len(alive)} still there')
    for left in glob.glob(os.path.join(FOLDER, 'grim-po-*')):
        for file in Path(left).iterdir():
            file.unlink()
        Path(left).rmdir()


if __name__ == '__main__':
    print('Python', sys.version.split()[0], 'NumPy', np.__version__, sys.platform, os.cpu_count(), 'processors')
    body = MeshBody(MeshShape(finned_tube()))
    wanted = body.fields(LOOKS, GHZ, workers=1)
    asked = sys.argv[1:] or ['same', 'unstarted', 'killed', 'error', 'canceled', 'together', 'scripts']
    for name in asked:
        began = time.monotonic()
        name, _, number = name.partition('=')
        globals()['part_' + name](*([int(number)] if number else []))
        print(f'   {name}: {time.monotonic() - began:.0f} s', flush=True)
    print(f'{wrong} WRONG', flush=True)
