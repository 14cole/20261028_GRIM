"""UPD-122: a picture of every tab and page, all their texts, and how long the window and each tab take to open.

    PYTHONPATH=orchestration/checks python every_tab.py CHECKOUT OUT FOLDER

Run it for two checkouts and compare the folders with same_look.py. With GHOST_BACKEND_PATH set to an empty folder it shows
what GRIM says without GHOST.
"""
import json
import sys
import time
from pathlib import Path

from probe_kit import Probe, leave

folder = Path(sys.argv[3])
folder.mkdir(parents=True, exist_ok=True)
p = Probe('every_tab', paths=())
p.app()
began = time.perf_counter()
w = p.window()
seconds = {'window': time.perf_counter() - began}

from PySide6 import QtWidgets
from PySide6.QtWidgets import QTabWidget

texts, count = {}, 0


def words(widget):
    found = []
    for part in [widget, *widget.findChildren(QtWidgets.QWidget)]:
        for name in ('text', 'title', 'windowTitle', 'toolTip', 'placeholderText', 'statusTip', 'currentText'):
            get = getattr(part, name, None)
            if callable(get):
                try:
                    said = get()
                except TypeError:
                    continue
                if isinstance(said, str) and said.strip():
                    found.append(f'{type(part).__name__}.{name}: {p._mask(said)}')
    return found


def settle():
    end = time.time() + 1.
    while time.time() < end:
        p.app().processEvents()
        time.sleep(.01)


def visit(tabs, name, depth=0):
    """Every page of this set of tabs, and the sets of tabs inside it."""
    global count
    before = tabs.currentIndex()
    for k in range(tabs.count()):
        if not tabs.isTabVisible(k) or not tabs.isTabEnabled(k):
            continue
        title = f'{name}{tabs.tabText(k)}'
        began = time.perf_counter()
        tabs.setCurrentIndex(k)
        p.pump()
        seconds.setdefault(title, time.perf_counter() - began)
        settle()
        w.grab().save(str(folder / f'{count:02d} {title.replace("/", " - ")}.png'))
        count += 1
        texts[title] = words(tabs.widget(k))
        if depth < 3:
            for inner in tabs.widget(k).findChildren(QTabWidget):
                above = inner.parentWidget()
                while above is not None and not isinstance(above, QTabWidget):
                    above = above.parentWidget()
                if above is tabs and inner.isVisible():
                    visit(inner, f'{title}/', depth + 1)
    tabs.setCurrentIndex(before)
    p.pump()


w.resize(1400, 900)
outer = max(w.findChildren(QTabWidget), key=lambda t: t.width() * t.height())
visit(outer, '')
(folder / 'texts.json').write_text(json.dumps(texts, indent=1, ensure_ascii=False), encoding='utf-8')
(folder / 'seconds.json').write_text(json.dumps(seconds, indent=1), encoding='utf-8')
print(count, 'pictures,', sum(map(len, texts.values())), 'texts,', len(p.problems), 'problems,', p.dialogs)
for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'])
print({k: round(v, 2) for k, v in seconds.items() if '/' not in k})
leave(1 if p.problems else 0)
