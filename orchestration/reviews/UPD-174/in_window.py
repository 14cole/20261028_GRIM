"""UPD-174 in GRIM's window: Cancel on GHOST's Solver page while the frequencies run in processes of their own.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-174/in_window.py [PART ...]        SEED=…

cancel=N   N runs, of an outline and of a round body in turn, canceled at a random moment, every third one with a process
           ended from outside at the same time: the page is free again soon, says how far it came, and leaves no process
whole      after them the same runs to the end: the fields are those of a run that was made before the first Cancel
lost       the folder of the run is gone in the middle of it: told once, the page is free again, the next run works
close      GRIM is closed during such a run
"""
import os
import sys
from pathlib import Path

mine_174 = sys.argv[1:] or ['cancel=6', 'whole', 'lost', 'close']
sys.argv[1:] = ['none']
__file__ = str(Path(__file__).resolve().parents[1] / 'UPD-166' / 'pages.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nstart()\nALL = ')[0], __file__, 'exec'), globals())
import shutil                                                                       # noqa: E402

import psutil                                                                       # noqa: E402

rng_174 = np.random.default_rng(int(os.environ.get('SEED', '1')))
KINDS = {'outline': dict(solver='2d', frequencies='3 3.01 3.02 3.03 3.04 3.05', azimuths=' '.join(map(str, range(0, 360, 5)))),
         'round body': dict(solver='bor', frequencies='2.4 2.42 2.44 2.46 2.48 2.5', azimuths='0', elevations=' '.join(map(str, range(-90, 91, 5))))}


def processes_174():
    """The processes that GRIM has started and that are at work."""
    out = []
    for each in psutil.Process().children(recursive=True):
        try:
            if each.status() != psutil.STATUS_ZOMBIE and 'resource_tracker' not in ' '.join(each.cmdline()):
                out.append(each)
        except psutil.Error:
            pass
    return out


def opened_174(kind):
    if kind == 'outline':
        path = geo('outline', ring(radius=.5, sides=240))
    else:
        path = geo('round', half_ring(radius=.1, sides=12))
    editor.open_file(str(path)); pause(.1)


def begin_174(kind, output):
    opened_174(kind)
    enter(output=output, **KINDS[kind])
    told.clear()
    page.btn_run.click()
    return time.perf_counter()


def free_174(seconds=60):
    """Until the page can start another run, and the longest moment in which the window did not answer."""
    begun = last = time.perf_counter(); longest = 0.
    while time.perf_counter() - begun < seconds:
        app.processEvents(); now = time.perf_counter(); longest = max(longest, now - last); last = now
        if not page.job_is_running() and page.btn_run.isEnabled():
            break
        time.sleep(.003)
    return time.perf_counter() - begun, longest, not page.job_is_running() and page.btn_run.isEnabled()


def fields_174(path):
    grid = RcsGrid.load(str(path))
    return np.asarray(grid.rcs)


kept_174 = {}


def whole_174(place='first'):
    for kind in KINDS:
        output = work / f'{place}_{kind.replace(" ", "_")}.grim'
        begun = begin_174(kind, output)
        most = 0
        while page.job_is_running() and time.perf_counter() - begun < 200:
            pause(.1); most = max(most, len(processes_174()))
        idle(60); quiet()
        files_ = sorted(output.parent.glob(output.stem + '*.grim'))
        result = [fields_174(path) for path in files_]
        took = time.perf_counter() - begun
        if place == 'first':
            kept_174[kind] = result, took
            say(files_ and most >= 2, f'{kind}: {took:.1f} s with up to {most} processes, {[path.name for path in files_]}, {page.lbl_status.text()[:90]!r}')
        else:
            old = kept_174[kind][0]
            say(len(result) == len(old) and all(np.array_equal(a, b, equal_nan=True) for a, b in zip(result, old)),
                f'{kind}: after the canceled runs the same {sum(a.size for a in old)} values, to the last digit; {took:.1f} s, told {told}')


def cancel_174(count='6'):
    if not kept_174:
        whole_174()
    waits, longest, ends = {kind: [] for kind in KINDS}, 0., {}
    for number in range(int(count)):
        kind = list(KINDS)[number % 2]
        output = work / f'canceled_{number}.grim'
        begin_174(kind, output)
        moment = rng_174.uniform(.02, 1.) * kept_174[kind][1]
        pause(moment, lambda: not page.job_is_running())
        victim = number % 3 == 2 and processes_174()
        early = rng_174.uniform(-.05, .05)
        if victim and early < 0:
            victim[0].kill(); time.sleep(-early)
        if not page.btn_cancel.isEnabled():
            ends['finished before'] = ends.get('finished before', 0) + 1
            free_174(); quiet()
            continue
        page.btn_cancel.click()
        if victim and early >= 0:
            time.sleep(early)
            try:
                victim[-1].kill()
            except psutil.Error:
                pass
        took, still, free = free_174()
        waits[kind].append(took); longest = max(longest, still)
        status = page.lbl_status.text()
        ends[status.split(' after')[0].split(':')[0][:40]] = ends.get(status.split(' after')[0].split(':')[0][:40], 0) + 1
        pause(.3)
        left = processes_174()
        good = free and not left and not output.exists() and not told and ('ancel' in status)
        if not good:
            say(False, f'{number}, {kind}, canceled after {moment:.2f} s, a process ended {early:+.3f} s from it: {bool(victim)}: free {free}, status {status!r}, processes left {len(left)}, a file {output.exists()}, told {told}')
    text = '; '.join(f'{kind} {np.median(each):.2f} s in the middle, {max(each):.2f} s at most' for kind, each in waits.items() if each)
    say(longest < 1., f'{count} runs canceled: {ends}; from Cancel until the page is free: {text}; the window stood still for {longest:.2f} s at most')


def lost_174():
    if not kept_174:
        whole_174()
    for kind, blocked in ((kind, blocked) for blocked in (False, True) for kind in KINDS):
        output = work / f'{"blocked" if blocked else "lost"}_{kind.replace(" ", "_")}' / 'lost.grim'
        output.parent.mkdir()
        begun = begin_174(kind, output)
        pause(60, lambda: page._completed_frequency_count >= 1 or not page.job_is_running())
        runs = output.parent / 'Run_Recovery'
        shutil.rmtree(runs, ignore_errors=True)
        if blocked:                         # and it cannot be made again
            try:
                runs.write_text('no folder')
            except OSError as problem:
                print('      not blocked:', problem)
        gone = time.perf_counter()
        took, still, free = free_174(120)
        pause(.3)
        left = processes_174()
        quiet()
        result = [fields_174(path) for path in sorted(output.parent.glob('lost*.grim'))]
        old = kept_174[kind][0]
        same = len(result) == len(old) and all(np.array_equal(a, b, equal_nan=True) for a, b in zip(result, old))
        say(free and not left and still < 1. and (len(told) == 1 and not result or not told and same), f'{kind}: the folder of the run is gone{", and cannot be made again," if blocked else ""} after {gone - begun:.1f} s: '
            f'free {took:.1f} s later, {page.lbl_status.text()[:200]!r}, the right values saved: {same}; told {[(k, t[:200]) for k, t in told]}, processes left {len(left)}')
    again = work / 'afterward.grim'
    begin_174('outline', again); idle(100); quiet()
    result = [fields_174(path) for path in sorted(work.glob('afterward*.grim'))]
    old = kept_174['outline'][0]
    say(len(result) == len(old) and all(np.array_equal(a, b, equal_nan=True) for a, b in zip(result, old)), f'the next run works, with the same values: {page.lbl_status.text()[:90]!r}')


def close_174():
    if not kept_174:
        whole_174()
    begin_174('outline', work / 'closed.grim')
    pause(30, lambda: len(processes_174()) >= 2)
    pause(1.)
    told.clear(); editor._set_dirty(False)
    begun = time.perf_counter()
    first = window.close()                  # refused, as before: a run has to be canceled first
    page.btn_cancel.click()
    took, still, free = free_174(60)
    pause(.3)
    second = window.close() if window.isVisible() else True
    pause(.5)
    say(not processes_174() and not window.isVisible(), f'closed during a run: the first close {first}, told {[(k, t[:120]) for k, t in told]}, free {took:.2f} s later, the second {second}; processes left {len(processes_174())}')


start()
for part_174 in mine_174:
    name_174, _, count_174 = part_174.partition('=')
    began = time.perf_counter()
    try:
        dict(cancel=cancel_174, whole=lambda: whole_174('second'), lost=lost_174, close=close_174)[name_174](*([count_174] if count_174 else []))
    except Exception:
        say(False, f'{part_174}: ' + traceback.format_exc()[-1500:])
        idle(20); quiet(20)
    print(f'--- {part_174}: {time.perf_counter() - began:.0f} s', flush=True)
print(f'=== {" ".join(mine_174)}: {wrong} WRONG', flush=True)
editor._set_dirty(False)
window.close(); pause(.2)
sys.path.append(str(HERE.parents[1] / 'checks'))
from probe_kit import leave                                                         # noqa: E402
leave(int(bool(wrong)))
