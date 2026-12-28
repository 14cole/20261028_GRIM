"""FREDDY's picture of the layers in all four themes, with few and with many sheets: layer_labels.py CHECKOUT OUT FILES

The picture goes to OUT/labels.png, or to the folder PICTURES.
"""
import os
import sys
from pathlib import Path

source = Path(__file__).resolve().parents[1] / 'UPD-178/in_window.py'
out = Path(os.environ.get('PICTURES') or sys.argv[2])
sys.argv[4:] = ['none']
exec(compile(source.read_text(encoding='utf-8').split("\nif 'layers' in wanted:")[0], str(source), 'exec'))
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QWidget

stacks = {'one': (constant(4 - .4j, .1), sheet(300.), constant(9 - 1.5j, .05)),
          'many': (sheet(500.), constant(4 - .4j, .02), sheet(300.), sheet(250.), constant(9 - 1.5j, .05), sheet(100.), constant(3 - .1j, .3), constant(3 - .1j, .001), sheet(77.)),
          'sheets alone': (sheet(500.), sheet(377.), sheet(1234.5))}
page('Impedance')
shots = []
for theme in ('Dark', 'Colorful', 'Neutral Dark', 'Windows Classic'):
    window._apply_application_palette(theme, persist=False)
    for layers in stacks.values():
        stack(*layers)
        p.pump()
        preview = next(widget for widget in gui.findChildren(QWidget) if type(widget).__name__ == 'LayerPreview' and widget.isVisible())
        picture_ = preview.grab().toImage()
        picture_.setDevicePixelRatio(1)
        shots.append(QPixmap.fromImage(picture_))
wide, high = max(shot.width() for shot in shots) + 6, max(shot.height() for shot in shots) + 6
sheet_ = QPixmap(4 * wide, len(stacks) * high)
sheet_.fill(Qt.white)
painter = QPainter(sheet_)
for number, shot in enumerate(shots):
    painter.drawPixmap(number // len(stacks) * wide, number % len(stacks) * high, shot)
painter.end()
out.mkdir(parents=True, exist_ok=True)
say(sheet_.save(str(out / 'labels.png')) and not told(), f'the layers in four themes: {sheet_.width()} x {sheet_.height()}')
leave(0)
