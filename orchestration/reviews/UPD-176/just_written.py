"""UPD-176: GRIM reads a response in the very moment in which another program writes it, and the file is whole right afterward.

    PYTHONPATH=orchestration/checks python just_written.py CHECKOUT OUT FILES [PART ...]        AT_MOST=…

FILES is a folder that UPD-123/rocket_files.py has written.

The files are not touched. Opening the n-th time as a zip file fails once, as it does with a file that is not complete yet:
"File is not a zip file". n goes on until nothing opens the file that often.

returns    the file saved again, and GRIM left and used again
builds     the same with a click on Build vehicle, without leaving GRIM
gaps       both with the files of a gap around a round body
results    the built files, and the files that the vehicle was built from, while the Results page is used
No error may leave the page's own code, and after one more return to the window all is right.
"""
import os
import sys
from pathlib import Path

mine_180 = sys.argv[4:] or ['returns', 'builds', 'gaps', 'results']
sys.argv[4:] = ['none']
__file__ = str(Path(__file__).resolve().parent / 'damaged_in_window.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nfor part_177 in mine_177:')[0], __file__, 'exec'), globals())
import zipfile as zipfile_180                                                                                             # noqa: E402

Real_180, plan_180 = zipfile_180.ZipFile, dict(name=None, at=0, seen=0, failed=False)


class Once_180(Real_180):
    """Fails at one opening of the file with this name."""

    def __init__(self, file, mode='r', *more, **given):
        name = Path(str(getattr(file, 'name', file))).name
        if mode == 'r' and name == plan_180['name']:
            plan_180['seen'] += 1
            if plan_180['seen'] == plan_180['at']:
                plan_180['failed'] = True
                raise zipfile_180.BadZipFile('File is not a zip file')
        super().__init__(file, mode, *more, **given)


zipfile_180.ZipFile = Once_180


def newer_180(path):
    """The same content, saved again."""
    now_ = path.stat().st_mtime_ns
    os.utime(path, ns=(now_ + 1_000_000, now_ + 1_000_000))


def fail_at(name, at):
    plan_180.update(name=name, at=at, seen=0, failed=False)


def each_reading_180(place, first, names, building):
    for name in names:
        path, at, counts, told_ = place / name, 0, dict(right=0, error=0, stays=0), set()
        while at < 60:
            at += 1
            boxes.clear(); del p.problems[:]
            newer_180(path); fail_at(name, at)
            if building:
                escaped = tried('at the build', lambda: (push_170(panel.build_button) if panel.build_button.isEnabled() else None, settle(), wait_160()))[1]
            else:
                escaped = tried('at the return', lambda: (activate(), settle(), wait_160()))[1]
            failed = plan_180['failed']
            escaped += [f"{each['error']}" + ' <- '.join(['', *[line.strip()[:110] for line in str(each.get('trace', '')).splitlines() if 'File "' in line and 'GRIM_Backend' in line][-3:]]) for each in p.problems]
            del p.problems[:]
            line_, found = line_170(), raw_177(repr(boxes))
            fail_at(None, 0)
            _, more = tried('at the next return', lambda: (activate(), settle(), wait_160()))
            after = line_170()
            ready = ready_175()
            if not ready:                                        # does it need more than a return?
                newer_180(path); activate(); settle(); wait_160(); after = (*after, 'after another saving', *line_170())
            if not failed:
                break
            counts['error' if escaped or found else 'stays' if not ready else 'right'] += 1
            told_.add((line_[0][:90], line_[1][:110], *[each[:330] for each in escaped], *[f'raw words: {each[:120]}' for each in found], *(() if ready else (f'not ready after a return: {after}',))))
        say(not counts['error'] and not counts['stays'], f'{name}, {"built" if building else "left and used again"}: {sum(counts.values())} readings failed once each: {counts}')
        for each in sorted(told_, key=str):
            print('        ', each)
        del p.problems[:]; panel._recipe_dirty = False
    got, line_ = result_170(place)
    say(same_170(got, first), f'the build afterward is right: {line_}')


def returns_():
    place, first = saved_175('just written')
    each_reading_180(place, first, ('rocket.grim', 'latch.grim', 'joint.grim', 'inlet.grim'), False)


def builds_():
    place, first = saved_175('just written while building')
    panel.output_picker.set_path(str(place / 'again.grim')); panel._output_path_changed(); settle()
    each_reading_180(place, first, ('rocket.grim', 'latch.grim', 'joint.grim', 'inlet.grim'), True)


def around_180():
    """The vehicle of gaps_ in damaged_in_window.py, saved and built once."""
    kept, found = each_kind_177, {}
    globals()['each_kind_177'] = lambda place, first, keys: found.update(place=place, first=first, keys=keys)
    try:
        kept_180()
    finally:
        globals()['each_kind_177'] = kept
    return found['place'], found['first'], tuple(found['keys'])


kept_180 = gaps_


def gaps_():
    place, first, names = around_180()
    each_reading_180(place, first, names, False)
    panel.output_picker.set_path(str(place / 'again.grim')); panel._output_path_changed(); settle()
    each_reading_180(place, first, names, True)


def results_():
    place, first = saved_175('results just written')
    results = space.response_comparison
    out = place / 'whole.grim'
    panel.output_picker.set_path(str(out)); panel._output_path_changed(); settle()
    push_170(panel.build_button)

    def done_():
        p.pump(lambda: results._thread is None and results._pending is None, 60, 'the Results page'); settle()

    done_(); turn = 0
    for name in ('whole.grim', 'whole_parts.grim', 'rocket.grim', 'latch.grim'):
        path, at, counts, told_ = place / name, 0, dict(right=0, raw=0), set()
        kept = path.stat().st_mtime_ns
        while at < 60:
            at += 1; turn += 1
            del p.problems[:]
            results._known.clear(); fail_at(name, at)
            lists = [each for each in (results.frequency, results.elevation, results.polarization) if each.count() > 1]
            list_ = lists[turn % len(lists)]; list_.setCurrentIndex((list_.currentIndex() + 1) % list_.count())
            done_()
            if not plan_180['failed']:
                break
            found = raw_177(results.status.text()) + [each['error'] for each in p.problems]
            counts['raw' if found else 'right'] += 1
            told_.add((results.status.text()[:200], *found))
        fail_at(None, 0); del p.problems[:]
        say(not counts['raw'], f'Results, {name}: {counts}')
        for each in sorted(told_, key=str):
            print('        ', each)
    panel._recipe_dirty = False


for part_180 in mine_180:
    print('==', part_180, flush=True)
    globals()[part_180 + '_']()
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(int(bool(wrong)))
