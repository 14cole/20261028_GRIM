"""A build after the same output name was confirmed again. An older fault, in main before UPD-171, too.

    PYTHONPATH=orchestration/checks python same_name.py CHECKOUT OUT FILES

FILES is a folder that UPD-123/rocket_files.py has written. same_name.diff is a trial of a correction.

1. Build. 2. Press Enter in the field of the output name, or choose the same file with Browse, or type another name and the first one again.
3. Build, and answer "Replace the saved result?" with Yes. The result has to be written anew at the first click.
"""
import os
import sys
from pathlib import Path

sys.argv[4:] = ['none']
HERE_NAME = Path(__file__).resolve().parent
__file__ = str(HERE_NAME.parent / 'UPD-170' / 'held_files.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nALL_170 = ')[0], __file__, 'exec'), globals())
from PySide6.QtWidgets import QLineEdit, QPushButton                                # noqa: E402

place = example_vehicle()
field = panel.output_picker.findChildren(QLineEdit)[0]
browse_button = next(each for each in panel.output_picker.findChildren(QPushButton) if each.isVisibleTo(panel.output_picker))


def named(path):
    panel.output_picker.set_path(str(path)); panel._output_path_changed(); settle()


def built():
    boxes.clear()
    panel.build_button.click(); wait_160()
    return line_170(), [str(each)[:60] for each in [repr(boxes)]]


for how in ('Enter', 'Browse', 'another name and back'):
    out = place / f'by {how}.grim'
    named(out)
    first = built()
    say(out.is_file(), f'{how}: the first build says {first[0]}')
    if how == 'Enter':
        field.setFocus(); QTest.keyClick(field, Qt.Key.Key_Return); settle()
    elif how == 'Browse':
        p.files.append(str(out)); browse_button.click(); settle()
    else:
        named(place / 'never built.grim'); named(out)
    for number in range(2):
        before = out.stat().st_mtime_ns
        second = built()
        say(out.stat().st_mtime_ns != before, f'      {("the next build", "and one more")[number]}: {second[0]}, asked {second[1]}')
    panel._recipe_dirty = False
for problem in p.problems:
    print('PROBLEM', problem.get('where'), str(problem.get('error'))[:300])
print(f'=== {wrong} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
panel._recipe_dirty = False
leave(int(bool(wrong)))
