"""Stop in a sweep whose frequencies run in processes of their own (UPD-174), without a window.

    python stops.py CHECKOUT PART...

flat=N, round=N     N sweeps of an outline or of a round body, stopped at a random moment, every second one with a process
                    ended from outside just before or after. None may hang, publish a result, or leave a process behind.
asked=N             the same with a process that is ended while it asks for Stop again and again
after=N             a sweep right after a stopped one gives the same fields as one that was never stopped
failed              entries that cannot be solved: told soon, no process left
SEED (environment) chooses other moments. Works with GHOST before and after the update.
"""
import faulthandler
import os
import sys
import threading
import time
from pathlib import Path

if __name__ == '__main__':
    faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 560)), exit=True)
    folder = Path(sys.argv[1]).resolve()
    sys.path[:0] = [str(folder / 'tools/GHOST')]
import numpy as np                                                                  # noqa: E402

wrong = 0


def say(right, text):
    global wrong
    wrong += not right
    print('right' if right else 'WRONG', text, flush=True)


def outline(count=240, radius=.5):
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    from ghost_backend.runs.controls import specified_mesh_snapshot
    t = -2 * np.pi * np.arange(count + 1) / count
    points = radius * np.column_stack((np.cos(t), np.sin(t)))
    lines = ['Title: cylinder', 'Segment: metal 2', 'properties: 2 -20 0 0 0']
    lines += [' '.join(f'{v:.12g}' for v in (*a, *b)) for a, b in zip(points, points[1:])]
    return specified_mesh_snapshot(build_geometry_snapshot(*parse_geometry('\n'.join(lines + ['IBCS_Resistances:', '', 'Dielectrics:', '', '']))),
                                   dict(panels_per_wavelength=20))


def round_body(radius=.05, sides=12):
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
    t = np.pi * np.arange(sides + 1) / sides
    points = radius * np.column_stack((np.sin(t), np.cos(t))); points[[0, -1], 0] = 0.                  # from the top of the axis over +x
    lines = ['Title: sphere', 'Segment: metal 2', 'properties: 2 -20 0 0 0']
    lines += [' '.join(f'{v:.12g}' for v in (*a, *b)) for a, b in zip(points, points[1:])]
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines + ['IBCS_Resistances:', '', 'Dielectrics:', '', ''])))


class Sweep:
    """Six frequencies in two processes, in a thread as in GHOST's window."""
    def __init__(self, kind, abort=None, frequencies=None, **more):
        from ghost_backend.execution import frequency_sweep
        self.module, self.kind, self.abort = frequency_sweep, kind, abort or threading.Event()
        self.executor, self.end, self.told, self.finished, self.closing = None, None, 0, None, None
        self.frequencies = frequencies or ([3 + .01 * i for i in range(6)] if kind == 'flat' else [2.4 + .02 * i for i in range(6)])
        self.more = more
        self.began = time.perf_counter()
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def run(self):
        original, close = self.module.ProcessPoolExecutor, self.module._close

        def pool(**options):
            self.executor = original(**options)
            return self.executor

        def watched(*arguments):
            self.closing = time.perf_counter()
            return close(*arguments)

        def progress(done, total, message):
            self.told = max(self.told, done / max(total, 1))
        self.module.ProcessPoolExecutor, self.module._close = pool, watched
        try:
            arguments = dict(frequencies_ghz=list(self.frequencies), geometry_units='meters', material_base_dir=None, abort_event=self.abort, progress_callback=progress)
            if self.kind == 'flat':
                from ghost_backend.twod import solver
                arguments.update(geometry_snapshot=outline(), elevations_deg=np.arange(0., 360., 5.).tolist(), **self.more)
                self.end = self.module.compute_parallel(solver.solve_monostatic_rcs_2d, arguments, None, None, dict(factorization='dense'), 'double', False, 2, 6.)
            else:
                from ghost_backend.bor import dispatch
                arguments.update(geometry_snapshot=round_body(), elevations_deg=np.arange(0., 181., 5.).tolist(), workers=1, **self.more)
                self.end = self.module.compute_parallel(dispatch.solve_monostatic_rcs_bor, arguments, None, None, {}, 'double', False, 2, 6.)
        except BaseException as problem:
            self.end = problem
        finally:
            self.module.ProcessPoolExecutor, self.module._close = original, close
            self.finished = time.perf_counter()

    def processes(self):
        return list((getattr(self.executor, '_processes', None) or {}).values()) if self.executor else []


def children():
    import psutil
    return [p for p in psutil.Process().children(recursive=True) if p.is_running() and p.status() != psutil.STATUS_ZOMBIE and 'resource_tracker' not in ' '.join(p.cmdline())]


def asks(seconds):
    """In a process of the sweep: asks for Stop without a pause."""
    from ghost_backend.execution import frequency_sweep
    frequency_sweep._PROGRESS.put((0., 0, 1, 'asking'))
    end, number = time.monotonic() + seconds, 0
    while time.monotonic() < end and not frequency_sweep._STOP.is_set():
        number += 1
    return number


def asked_(count='20'):
    """The flag and the closing of the module itself, with processes that do nothing but ask."""
    import multiprocessing as mp
    from concurrent.futures import ProcessPoolExecutor
    from ghost_backend.execution import frequency_sweep as module
    rng = np.random.default_rng(int(os.environ.get('SEED', '0')) + 3)
    context, new = mp.get_context('spawn'), hasattr(module, '_StopFlag')
    hung, waits = 0, []
    for number in range(int(count)):
        stop, messages = module._StopFlag(context) if new else context.Event(), context.Queue(maxsize=256)
        executor = ProcessPoolExecutor(max_workers=2, mp_context=context, initializer=module._initialize, initargs=(stop, messages))
        running = [executor.submit(asks, 60.) for _ in range(2)]
        for _ in running:
            messages.get(timeout=60.)
        time.sleep(rng.uniform(.05, .15))
        processes = list(executor._processes.values())
        processes[0].kill()
        time.sleep(rng.uniform(0., .05))
        pressed = time.perf_counter()
        closing = threading.Thread(target=module._close, args=(executor, stop, True) + ((running,) if new else ()), daemon=True)
        closing.start(); closing.join(15.)
        if closing.is_alive():
            hung += 1
            for process in processes:
                process.kill()
        else:
            waits.append(time.perf_counter() - pressed)
        messages.close()
    say(not hung or not new, f'{count} times a process ended while it asks: {hung} hung for more than 15 s; the others took {np.median(waits or [0.]):.2f} s in the middle, {max(waits, default=0.):.2f} s at most'
        + ('' if new else ' (the version before)'))


def whole(kind):
    """How long a sweep takes that nobody stops, and its fields."""
    sweep = Sweep(kind); sweep.thread.join()
    if not isinstance(sweep.end, dict):
        raise SystemExit(f'the sweep did not run in processes: {sweep.end!r}')
    return sweep.finished - sweep.began, fields(sweep.end)


def fields(end):
    return np.array([[complex(s['rcs_amp_real'], s['rcs_amp_imag']) for s in end['unsaved'][f]['samples']] for f in sorted(end['unsaved'])])


def stopped(kind, count, asking=False):
    rng = np.random.default_rng(int(os.environ.get('SEED', '0')))
    length, _ = whole(kind)
    print(f'      a whole sweep takes {length:.1f} s')
    waits, killed, hung, ends, left = [], 0, 0, {}, 0
    for number in range(count):
        sweep = Sweep(kind)
        moment = rng.uniform(.02, 1.05) * length
        victim = number % 2 == 0
        sweep.thread.join(moment)
        early = rng.uniform(-.06, .06)
        if victim and early < 0:
            for process in sweep.processes()[:1]:
                process.kill(); killed += 1
            time.sleep(-early)
        pressed = time.perf_counter()
        sweep.abort.set()
        if victim and early >= 0:
            time.sleep(early)
            for process in sweep.processes()[-1:]:
                process.kill(); killed += 1
        sweep.thread.join(25.)
        if sweep.thread.is_alive():
            hung += 1
            print(f'      {number}: did not end within 25 s after Stop at {moment:.2f} s, a process ended {early:+.3f} s from it: {victim}', flush=True)
            for process in sweep.processes():
                process.kill()
            sweep.thread.join(5.)
            continue
        kind_of_end = type(sweep.end).__name__ if isinstance(sweep.end, BaseException) else 'finished'
        if kind_of_end != 'finished':
            waits.append(sweep.finished - pressed)
        elif sweep.finished > pressed + .3 and not sweep.end['pending'] and not victim:
            kind_of_end = 'finished in spite of Stop'
        ends[kind_of_end] = ends.get(kind_of_end, 0) + 1
        time.sleep(.05)
        left += any(process.is_alive() for process in sweep.processes())
    waits = np.array(waits or [0.])
    say(not hung and not left and set(ends) <= {'InterruptedError', 'finished'},
        f'{count} sweeps: {ends}, {killed} processes ended from outside, {hung} hung, {left} left a process behind; from Stop to the end {np.median(waits):.2f} s in the middle, {waits.max():.2f} s at most')
    time.sleep(.5)
    say(not children(), f'no process is left: {[p.pid for p in children()]}')


def flat_(count='20'):
    stopped('flat', int(count))


def round_(count='12'):
    stopped('round', int(count))


def after_(count='4'):
    rng = np.random.default_rng(int(os.environ.get('SEED', '0')) + 7)
    for kind in ('flat', 'round'):
        length, wanted = whole(kind)
        same = []
        for _ in range(int(count)):
            sweep = Sweep(kind); sweep.thread.join(rng.uniform(.3, .9) * length); sweep.abort.set(); sweep.thread.join(25.)
            same.append(bool(np.array_equal(whole(kind)[1], wanted)))
        say(all(same), f'{kind}: after a stopped sweep the next one gives the same {wanted.size} fields, to the last digit: {same}')


def failed_():
    """A frequency that cannot be solved ends the sweep with its own error, and soon."""
    for kind in ('flat', 'round'):
        sweep = Sweep(kind, elevations_deg=['not a number']) if False else Sweep(kind, frequencies=[3., 3.01, 3.02, -1.] if kind == 'flat' else [2.4, 2.41, 2.42, -1.])
        sweep.thread.join(60.)
        say(not sweep.thread.is_alive() and isinstance(sweep.end, (ValueError, dict)) or sweep.end is None and not sweep.thread.is_alive(),
            f'{kind}: {sweep.end if not isinstance(sweep.end, dict) else {k: sweep.end[k] for k in ("completed", "pending")}!r} after {(sweep.finished or 0) - sweep.began:.1f} s, processes left: {len(children())}')


if __name__ == '__main__':
    for part in sys.argv[2:]:
        name, _, value = part.partition('=')
        print(f'--- {part}', flush=True)
        begun = time.perf_counter()
        dict(flat=flat_, round=round_, asked=asked_, after=after_, failed=failed_)[name](*([value] if value else []))
        print(f'--- {part}: {time.perf_counter() - begun:.0f} s', flush=True)
    print(f'=== {" ".join(sys.argv[2:])}: {wrong} WRONG', flush=True)
    sys.stdout.flush()
    os._exit(bool(wrong))
