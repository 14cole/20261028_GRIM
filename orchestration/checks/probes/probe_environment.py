"""Python and PySide6 together: a long session must not run out of references to None.

Python 3.11 counts references to None and stops the program at zero. Every Qt call that returns nothing has to
leave the count as it was. Python 3.12 and later no longer count them.
"""
from probe_kit import Probe

p = Probe('environment')

import sys

CALLS = 1500

with p.step('references to None'):
    p.app()
    import PySide6
    from PySide6 import QtCore, QtWidgets
    keep = [None] * 100_000             # spare references, so that the count cannot reach zero here
    label, spin, timer = QtWidgets.QLabel(), QtWidgets.QSpinBox(), QtCore.QTimer()
    lost = {}
    for name, call in (('QLabel.setText', lambda: label.setText('x')), ('QSpinBox.setValue', lambda: spin.setValue(1)),
                       ('QTimer.setInterval', lambda: timer.setInterval(5)), ('QLabel.text', label.text)):
        before = sys.getrefcount(None)
        for _ in range(CALLS):
            call()
        lost[name] = round((before - sys.getrefcount(None)) / CALLS, 2)
    del keep
    p.check('Qt calls that return nothing leave the count of None alone', max(lost.values()) < .1,
            f"Python {sys.version.split()[0]} with PySide6 {PySide6.__version__} loses per call: "
            + ', '.join(f'{name} {n:g}' for name, n in lost.items()))
p.finish()
