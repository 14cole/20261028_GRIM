"""Damaged results that are opened in the PO Solver tab ("Open result…").

    PYTHONPATH=orchestration/checks python damaged_in_po.py CHECKOUT OUT RESULT.grim

RESULT.grim is a file that the PO solver wrote. Each damaged one has to be refused with its name, and no error may leave the page.
"""
import sys
from pathlib import Path

import probe_kit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'UPD-073'))
text = (HERE / 'damaged_in_window.py').read_text(encoding='utf-8')
import io as io_177                                                         # noqa: E402
import random as random_177                                                 # noqa: E402
import struct                                                               # noqa: E402
import zipfile as zipfile_177                                               # noqa: E402
exec(compile(text[text.index('\ndef in_directory('):text.index('\ndef tried(')] + '\n' + text[text.index('\nKINDS = {'):text.index('\ndef raw_177(')], 'kinds', 'exec'), globals())
given = Path(sys.argv[3])
p = probe_kit.Probe('po')
window = p.window()
tabs = window.main_tabs
tabs.setCurrentIndex([tabs.tabText(at) for at in range(tabs.count())].index('PO Solver')); p.pump()
page = window.po_solver.workspace
import hand                                                                 # noqa: E402
wrong = 0
for number, (how, change) in enumerate({'nothing changed': lambda c: c, **KINDS}.items()):
    path = p.work / f'result {number}.grim'
    path.write_bytes(change(given.read_bytes()))
    faults, before = len(p.problems), len(page.runs.runs)
    page.error.setText(''); escaped = ''
    try:
        hand.open_results(page, path)
    except Exception as exc:
        escaped = f'{type(exc).__name__}: {str(exc)[:150]}'
    p.pump()
    told, added = page.error.text(), len(page.runs.runs) - before
    new = [each['error'][:150] for each in p.problems[faults:]]
    right = not escaped and not new and (added == 1 if number == 0 else added == 0 and path.name in told)
    wrong += not right
    print('right' if right else 'WRONG', f'{how}: added {added}, {told[:230]!r}' + (f'; ERRORS {escaped} {new}' if escaped or new else ''), flush=True)
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
probe_kit.leave(int(bool(wrong)))
