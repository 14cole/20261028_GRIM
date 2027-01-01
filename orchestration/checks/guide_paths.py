"""Are the buttons of the guides where the guides say? guide_paths.py CHECKOUT   (needs PySide6; about 30 s)

Opens GRIM's window with every tab and looks up each **A → B** of the guides: B must be a text of the window, and A the
title of a menu, a page or a group around it, or a button beside it. Dialogs that open later are not looked at, so what
it lists wants a look by eye.
"""
import os
import pathlib
import re
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
root = pathlib.Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root), str(root / "GRIM_Backend" / "tests")]
os.chdir(root)
from PySide6.QtWidgets import QAbstractButton, QComboBox, QDockWidget, QGroupBox, QLabel, QMenu, QTabWidget, QWidget  # noqa: E402

from GRIM_Backend.tests import test_plot_window as W  # noqa: E402

plain = lambda text: re.sub(r"[\s&]+", " ", re.sub(r"[….:\s]+$", "", re.sub(r"&(?=\w)", "", text.replace("&&", "&")).strip(" ▾▸▼►"))).strip().lower()  # noqa: E731


def texts(widget):
    if isinstance(widget, (QAbstractButton, QLabel)):
        return [widget.text()]
    if isinstance(widget, QGroupBox):
        return [widget.title()]
    if isinstance(widget, QTabWidget):
        return [widget.tabText(n) for n in range(widget.count())]
    if isinstance(widget, QComboBox):
        return [widget.itemText(n) for n in range(widget.count())]
    if isinstance(widget, QMenu):
        return [widget.title(), *(action.text() for action in widget.actions())]
    if isinstance(widget, QDockWidget):
        return [widget.windowTitle()]
    return []


class One(W.WindowTestCase):
    def runTest(self):
        pass


One.setUpClass()
one = One()
one.setUp()
window = one.window
for n in range(window.main_tabs.count()):
    window.main_tabs.setCurrentIndex(n)
    one.settle()
known = {}
for widget in window.findChildren(QWidget):
    for text in texts(widget):
        known.setdefault(plain(text), []).append(widget)
print(f"{len(known)} texts in the window")
guides = sorted({*root.glob("GRIM_Backend/docs/*.md"), *root.glob("GRIM_Backend/**/README.md"), *root.glob("tools/*/*.md")})
count = 0
for guide in guides:
    text = guide.read_text(encoding="utf-8").replace("\r\n", "\n")
    text = re.sub(r"^```.*?^```|`[^`\n]*`", lambda code: re.sub(r"[^\n`]", "·", code[0]), text, flags=re.S | re.M)
    for hit in re.finditer(r"\*\*(.+?)\*\*", text, re.S):
        path = re.sub(r"\s+", " ", hit[1])
        parts = [plain(part) for part in re.split(r"\s(?:→|>|›)\s", path)]
        if len(parts) < 2 or plain(path) in known or len(path) > 120:
            continue
        count += 1
        last, problem = known.get(parts[-1]), ""
        if not last:
            problem = "the window doesn't have the last name"
        else:
            for part in parts[:-1]:
                around = set()
                for widget in last:
                    while widget is not None and widget is not window:
                        around.add(widget)
                        widget = widget.parentWidget()
                if not any(each in around or each.parentWidget() in around for each in known.get(part, [])):
                    problem = f"'{part}' is not around it"
        if problem:
            print(f"   {guide.relative_to(root)}:{text.count(chr(10), 0, hit.start()) + 1}: {path}: {problem}")
print(f"=== {count} paths looked up", flush=True)
os._exit(0)
