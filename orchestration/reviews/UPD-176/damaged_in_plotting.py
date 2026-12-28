"""Damaged response files that are opened in the Plotting tab, each together with a good one.

    PYTHONPATH=orchestration/checks python damaged_in_plotting.py CHECKOUT OUT FILE.grim [KIND ...]

The good one has to be there afterward, GRIM has to be ready again, and the damaged one has to be named. The kinds of damage
are those of damaged_in_window.py.
"""
import sys
import time
from pathlib import Path

import probe_kit

HERE = Path(__file__).resolve().parent
text = (HERE / 'damaged_in_window.py').read_text(encoding='utf-8')
start = text.index('\ndef in_directory('); end = text.index('\ndef tried(')
rest = text[text.index('\nKINDS = {'):text.index('\ndef raw_177(')]
import io as io_177                                                         # noqa: E402
import random as random_177                                                 # noqa: E402
import struct                                                               # noqa: E402
import zipfile as zipfile_177                                               # noqa: E402
exec(compile(text[start:end] + '\n' + rest, 'kinds', 'exec'), globals())

RAW = ('[Errno', '[WinError', 'pickle', 'magic number', 'CRC', 'Error -', 'zip file version', 'compression method', 'not a zip file', 'codec', 'ZipInfo', 'encrypt', 'runcated', 'No data left')
given, wanted = Path(sys.argv[3]), sys.argv[4:]
p = probe_kit.Probe('plotting')
window = p.window()
wrong = 0
boxes = []


def shown():
    """The texts that the user can see after the files were opened: the status bar, and message boxes."""
    return [window.status.currentMessage(), *(str(each) for each in p.dialogs[mark:])]


print('checkout', sys.argv[1])
for how, change in KINDS.items():
    if wanted and not any(each in how for each in wanted):
        continue
    folder = p.work / f'files {len(boxes)}'; folder.mkdir(); boxes.append(how)
    good, bad = folder / f'good {len(boxes)}.grim', folder / f'bad {len(boxes)}.grim'
    good.write_bytes(given.read_bytes()); bad.write_bytes(change(given.read_bytes()))
    for order in ('the damaged one first', 'alone'):
        mark, faults, rows = len(p.dialogs), len(p.problems), window.table.rowCount()
        window.status.clearMessage()
        escaped = ''
        try:
            window._handle_files_dropped([str(bad), *([str(good)] if order != 'alone' else [])])
        except Exception as exc:
            escaped = f'{type(exc).__name__}: {str(exc)[:120]}'
        end = time.time() + 30
        while window._background_job_active() and time.time() < end:
            p.pump()
        p.pump()
        idle = not window._background_job_active()
        names = [window.table.item(row, 0).text() for row in range(rows, window.table.rowCount())]
        told = shown()
        said = ' '.join(told)
        faulty = []
        if not idle:
            faulty.append('GRIM is still busy after 30 s')
        if order != 'alone' and good.stem not in names:
            faulty.append('the good file is not there')
        if bad.stem in names:
            faulty.append('the damaged file is in the list')
        if bad.name not in said and bad.stem not in said and bad.stem not in names:
            faulty.append('the damaged file is not named')
        if escaped or len(p.problems) > faults:
            faulty.append(f'errors {escaped} {[each["error"][:150] for each in p.problems[faults:]]}')
        raw = sorted({word for word in RAW if word in said})
        wrong += bool(faulty)
        print('WRONG' if faulty else 'right', f'{how}, {order}: new rows {names}; {[" ".join(each.split())[:330] for each in told if each]}' + (f'; raw words {raw}' if raw else '') + (f'; {faulty}' if faulty else ''), flush=True)
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
probe_kit.leave(int(bool(wrong)))
