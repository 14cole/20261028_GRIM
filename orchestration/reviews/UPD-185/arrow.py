"""UPD-185 in the real window: does the text of a button end before the arrow of its menu, and do all plot buttons still fit?

    python arrow.py CHECKOUT OUT                 PICTURES=folder  QT_SCALE_FACTOR=1.25

Measured in the picture of every tool button with a menu, in all four themes: where the last letter ends, and where the arrow's field begins.
Then the window is made 1,024 to 1,928 pixels wide in steps of 8: every plot button has to be inside its panel, as wide as it asks for, and
beside the others.
"""
import os
import sys
import time
from pathlib import Path

from probe_kit import Probe, leave

p = Probe('arrow', paths=('tools/GHOST', 'tools/FREDDY'), limit=300)
import numpy as np
from PySide6.QtCore import QPoint, QRect
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QStyle, QStyleOptionToolButton, QToolButton

pictures = Path(os.environ['PICTURES']) if os.environ.get('PICTURES') else None
right = wrong = 0
started = time.time()


def say(good, text):
    global right, wrong
    right, wrong = right + bool(good), wrong + (not good)
    print(f'{"ok   " if good else "WRONG"} {text}', flush=True)


def pixels(widget):
    image = widget.grab().toImage().convertToFormat(QImage.Format.Format_RGB32)
    ratio = image.devicePixelRatio()
    return np.frombuffer(image.constBits(), np.uint8).reshape(image.height(), image.bytesPerLine() // 4, 4)[:, :image.width(), :3].astype(int), ratio


window = p.window()
window._confirm_python_script_close = lambda *_: True
window.resize(1500, 900)
p.pump()
for theme in ('Dark', 'Colorful', 'Neutral Dark', 'Windows Classic'):
    window._apply_application_palette(theme, persist=False)
    p.pump()
    for button in window.findChildren(QToolButton):
        if not button.isVisible() or button.menu() is None or not button.text() or button.popupMode() != QToolButton.ToolButtonPopupMode.MenuButtonPopup:
            continue
        option = QStyleOptionToolButton()
        button.initStyleOption(option)
        arrow = button.style().subControlRect(QStyle.ComplexControl.CC_ToolButton, option, QStyle.SubControl.SC_ToolButtonMenu, button)
        picture, ratio = pixels(button)
        inner = picture[int(6 * ratio):int((button.height() - 6) * ratio), int(6 * ratio):int(arrow.left() * ratio)]
        letters = np.flatnonzero((np.abs(inner - np.median(inner.reshape(-1, 3), axis=0)).sum(axis=2) > 90).any(axis=0))
        end = 6 + (letters.max() + 1) / ratio
        apart = arrow.left() - end
        text = f'{theme}: "{button.text()}" is {button.width()} px wide, its text ends at {end:.0f}, the arrow begins at {arrow.left()}: {apart:.0f} px apart'
        if button is window.btn_sector_stats:
            say(apart >= 6 and button.width() >= button.sizeHint().width() and button.fontMetrics().horizontalAdvance(button.text()) <= end, text)
            if pictures:
                pictures.mkdir(parents=True, exist_ok=True)
                button.parentWidget().grab().save(str(pictures / f'{theme.replace(" ", "_")}.png'))
        else:
            print('     ' + text, flush=True)

panel = window.btn_sector_stats.parentWidget()
for theme in ('Dark', 'Windows Classic'):
    window._apply_application_palette(theme, persist=False)
    rows, bad = {}, []
    for wide in range(1024, 1929, 8):
        window.resize(wide, 900)
        p.pump()
        buttons = [each for each in panel.findChildren(QToolButton) if each.isVisible()]
        places = [QRect(each.mapTo(panel, QPoint(0, 0)), each.size()) for each in buttons]
        for number, (button, place) in enumerate(zip(buttons, places)):
            if not panel.rect().contains(place) or place.width() < button.sizeHint().width() or any(place.intersects(other) for other in places[number + 1:]):
                bad.append((wide, button.text(), place.getRect(), button.sizeHint().width()))
        rows.setdefault(len({place.top() for place in places}), []).append(window.width())
    say(not bad and len(buttons) > 5, f'{theme}: {len(buttons)} plot buttons fit in windows {window.minimumWidth()} (least) to 1928 px wide; rows of buttons at widths: '
        + ', '.join(f'{count}: {min(widths)} to {max(widths)} px ({len(widths)})' for count, widths in sorted(rows.items())) + (f'; not right: {bad[:5]}' if bad else ''))
for each in p.problems:
    say(False, f"{each['where']}: {each['error'][:300]}")
print(f'=== {right} right, {wrong} wrong, {time.time() - started:.0f} s, {p.tree.name}, {p.app().primaryScreen().devicePixelRatio():g} times the size', flush=True)
leave(bool(wrong))
