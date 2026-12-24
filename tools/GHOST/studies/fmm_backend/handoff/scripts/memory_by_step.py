"""Highest resident memory of a Compressed solve, by the GHOST function running at the time.

    python memory_by_step.py STUDY_FOLDER kite 16     # STUDY_FOLDER may be inside an RC1 checkout

Samples the process every 20 ms, so it slows the solve a little. One angle.
"""
from pathlib import Path
import sys
import threading
import time

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
import pipeline

main, page, done, seen = threading.main_thread().ident, 4096, threading.Event(), {}
DETAIL = ('nested.py', 'hmatrix.py', 'hmatrix_build.py', 'hmatrix_factor.py', 'inverse.py')


def resident():
    with open('/proc/self/statm') as f:
        return int(f.read().split()[1])*page/2**20


def watch():
    while not done.wait(.02):
        frame, names = sys._current_frames().get(main), []
        while frame:
            if Path(frame.f_code.co_filename).name in DETAIL:
                names.append(Path(frame.f_code.co_filename).stem+'.'+frame.f_code.co_name)
            frame = frame.f_back
        names = [n for n in names if n.split('.')[1] not in ('_run', 'checkpoint', '<lambda>', 'map')]
        # The outermost two solver functions identify the step.
        key = ' > '.join(dict.fromkeys(names[::-1][-2:] if len(names) > 1 else names)) or 'elsewhere'
        now, size = time.perf_counter(), resident()
        first, last, top, count = seen.get(key, (now, now, 0., 0))
        seen[key] = first, now, max(top, size), count+1


start, base = time.perf_counter(), resident()
threading.Thread(target=watch, daemon=True).start()
report = pipeline.run(sys.argv[2], float(sys.argv[3]), 'compressed', 1)[0]
done.set()
print('{} {} GHz, {} unknowns: peak +{:.0f} MiB, operators {} MiB'.format(sys.argv[2], sys.argv[3], report['unknowns'],
      report['added_mib'], [round(v) for v in report['operator_mib']]))
for key, (first, last, top, count) in sorted(seen.items(), key=lambda v: v[1][0]):
    if count > 10:
        print('  {:6.1f} to {:6.1f} s  +{:5.0f} MiB  {:5.1f} s  {}'.format(first-start, last-start, top-base, .02*count, key))
