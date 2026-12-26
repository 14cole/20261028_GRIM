"""Can the arrows of number boxes be seen in every theme? They are drawn by the system, except in Windows Classic, so the answer can differ between systems.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-099/box_arrows.py

Takes the first number boxes that each tab shows. For each theme: the contrast between an arrow and what is around it, and a crop as base64 for a look.
"""
import base64
import faulthandler
import os
import sys
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 90)), exit=True)          # says where it hangs
sys.path.insert(1, str(Path(__file__).resolve().parent.parent / 'UPD-024_to_028'))
import numpy as np
from PySide6.QtCore import QBuffer, QByteArray, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QAbstractSpinBox, QStyle, QStyleOptionSpinBox
from window import app, open_window, settle

window = open_window(1400, 860); settle(window, .3)
print('style of the system:', app.style().name(), '|', app.style().metaObject().className())
themes = [a for m in window.menuBar().actions() for s in m.menu().actions() if s.menu() for a in s.menu().actions()]
found = []
for tab in range(window.main_tabs.count()):
    window.main_tabs.setCurrentIndex(tab); settle(window, .3)
    some = [box for box in window.main_tabs.currentWidget().findChildren(QAbstractSpinBox) if box.isVisible() and box.isEnabled() and box.buttonSymbols() != QAbstractSpinBox.ButtonSymbols.NoButtons and box.width() > 30]
    print(f'{window.main_tabs.tabText(tab)}: {len(some)} number boxes with arrows in sight'); found += [(tab, box) for box in some[:1]]
light = lambda rgb: np.dot(np.where(np.asarray(rgb) <= .03928, np.asarray(rgb) / 12.92, ((np.asarray(rgb) + .055) / 1.055) ** 2.4), [.2126, .7152, .0722])
def pixels(image):
    image = image.convertToFormat(QImage.Format.Format_RGB888); return np.frombuffer(image.constBits(), np.uint8).reshape(image.height(), image.bytesPerLine())[:, :3 * image.width()].reshape(image.height(), image.width(), 3) / 255.
crops = []
for theme in themes:
    theme.trigger(); settle(window, .3)
    for tab, box in found:
        window.main_tabs.setCurrentIndex(tab); settle(window, .2)
        option = QStyleOptionSpinBox(); box.initStyleOption(option); picture = box.grab().toImage(); scale = picture.width() / box.width(); said = []
        for part in (QStyle.SubControl.SC_SpinBoxUp, QStyle.SubControl.SC_SpinBoxDown):
            where = box.style().subControlRect(QStyle.ComplexControl.CC_SpinBox, option, part, box); x, y, w, h = [int(round(v * scale)) for v in (where.x(), where.y(), where.width(), where.height())]
            inner = pixels(picture)[y + max(1, h // 5):y + h - max(1, h // 5), x + max(1, w // 5):x + w - max(1, w // 5)].reshape(-1, 3); ground = np.median(inner, axis=0); levels = np.array([light(p) for p in inner]) + .05
            said.append(float(np.max(np.maximum(levels, light(ground) + .05) / np.minimum(levels, light(ground) + .05))) if len(inner) else 0.)
        print(f"{'right' if min(said) >= 3 else 'WRONG'} {theme.text():16} {window.main_tabs.tabText(tab):10} contrast of the arrows {said[0]:.1f} (up) and {said[1]:.1f} (down)"); crops.append((theme.text(), picture.copy(max(0, picture.width() - int(70 * scale)), 0, int(70 * scale), picture.height())))
sheet = QImage(max(c.width() for _n, c in crops) * 4, sum(c.height() * 4 + 6 for _n, c in crops), QImage.Format.Format_RGB888); sheet.fill(Qt.GlobalColor.magenta); painter, y = QPainter(sheet), 0
for _name, crop in crops:
    crop.setDevicePixelRatio(1); painter.drawImage(0, y, crop.scaled(crop.width() * 4, crop.height() * 4)); y += crop.height() * 4 + 6
painter.end(); data = QByteArray(); buffer = QBuffer(data); buffer.open(QBuffer.OpenModeFlag.WriteOnly); sheet.save(buffer, 'PNG'); text = base64.b64encode(bytes(data)).decode()
print('PICTURE', len(text)); print('\n'.join('B64 ' + text[i:i + 200] for i in range(0, len(text), 200))); print('END'); sys.stdout.flush(); os._exit(0)
