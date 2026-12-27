"""UPD-144: is a text on the page of a part cut off, in windows of several widths (WIDTHS)? Works for versions with one check box, too.

    PYTHONPATH=orchestration/checks python narrow_page.py CHECKOUT OUT FILES PICTURES
"""
import os
import sys
from pathlib import Path

HERE_144 = Path(__file__).resolve().parent
sys.argv[5:] = ['none']
__file__ = str(HERE_144.parent / 'UPD-142' / 'eyes.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\n\nfor part in mine_:')[0], __file__, 'exec'), globals())
from PySide6.QtWidgets import QAbstractButton, QLabel

with p.step('narrow'):
    vehicle()
    for name in 'latch', 'joint':
        kind = named(name)[0]
        panel.show_part(*named(name))
        choice = panel.vehicle_feature_controls[kind]['mirror']
        getattr(choice, 'box', choice).click()
        settle()
        for width in map(int, os.environ.get('WIDTHS', '1076 1150 1250 1500 1920').split()):
            window.resize(width, 1000)
            settle()
            settle()
            inside = panel._part_scrolls[kind].widget()
            cut = []
            for label in inside.findChildren(QLabel):
                if label.isVisibleTo(inside) and label.text() and label.wordWrap():
                    need = label.heightForWidth(label.width())
                    if need > label.height():
                        cut.append(f'{label.text()[:70]!r} has {label.width()} x {label.height()} and needs a height of {need}')
            for each in inside.findChildren(QAbstractButton):
                if each.isVisibleTo(inside) and each.text() and each.sizeHint().width() > each.width():
                    cut.append(f'button {each.text()!r} has a width of {each.width()} and needs {each.sizeHint().width()}')
            print('CUT  ' if cut else 'whole', name, f'window {window.width()}, page {inside.width()}:', '; '.join(cut) or 'every text', flush=True)
            window.grab().save(str(pictures / f'{name} {width}.png'))
for problem in p.problems:
    say(False, f"{problem['where']}: {problem['error']}\n{problem.get('trace', '')}")
print(bad, 'WRONG', flush=True)
from probe_kit import leave
panel._recipe_dirty = False
leave(0)
