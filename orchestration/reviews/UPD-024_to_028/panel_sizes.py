"""Assembly's panel: what keeps a button or a field from being fully visible? Every size on the way, before and after a tried fix.

    run.sh CHECKOUT panel_sizes.py        (on Windows also with real windows instead of offscreen ones)
"""
import os
import subprocess
import sys
import unittest
from pathlib import Path

tree = Path(os.environ.get('TREE') or sys.argv[1]).resolve()
if 'PANEL_CHILD' not in os.environ:
    for platform in ('offscreen', 'windows') if os.name == 'nt' else ('offscreen',):
        for fix in ('', 'fix'):
            print(f'===== {platform}, {"with the tried fix" if fix else "as submitted"}', flush=True)
            subprocess.run([sys.executable, '-W', 'ignore', __file__, str(tree)], timeout=200,
                           env=dict(os.environ, PANEL_CHILD='1', PANEL_FIX=fix, QT_QPA_PLATFORM=platform))
    sys.exit()

sys.path[:0] = [str(tree), str(tree / 'tools/GHOST'), str(tree / 'tools/GHOST/tests')]
import test_assembly_grim as T
from PySide6.QtCore import QCoreApplication, QEvent, QPoint, QRect
from PySide6.QtGui import QFontInfo
from PySide6.QtWidgets import QAbstractButton, QApplication, QScrollArea, QWidget


def reveal(self, widget):
    """The tried fix: open the sections, let the layout finish, then bring the whole control into view."""
    areas, parent = [], widget.parentWidget()
    while parent:
        header = getattr(parent, 'header', None)
        if isinstance(header, QAbstractButton) and hasattr(parent, 'body'):
            header.setChecked(True)
        if isinstance(parent, QScrollArea):
            areas.append(parent)
        parent = parent.parentWidget()
    QCoreApplication.sendPostedEvents(None, QEvent.LayoutRequest.value)
    for area in areas:
        place = QRect(widget.mapTo(area.widget(), QPoint()), widget.size())
        area.ensureVisible(place.center().x(), place.center().y(), place.width() // 2 + 8, place.height() // 2 + 8)


def seen(widget):
    part = widget.visibleRegion().boundingRect()
    return f'{part.width()} x {part.height()} of {widget.width()} x {widget.height()}'


class Look(T.PanelGuidance):
    def runTest(self):
        panel, font = self.panel, QFontInfo(QApplication.font())
        print(f'font {font.family()} {font.pointSizeF():g} pt, screen {QApplication.primaryScreen().size().toTuple()}')
        if os.environ['PANEL_FIX']:
            panel.add_part_hint.setMinimumWidth(1)
            type(panel)._reveal = reveal
        self.workspace.show()
        self.workspace.resize(1100, 700)
        self.body_and_mesh()
        area = panel.parts_area
        for name in ('', 'Left outer wing of the second configuration, with a rather long name ' * 2):
            if name:
                self.add_wing(name)
            print(f'{len(self.parts())} part(s): panel {panel.width()}, viewport {area.viewport().width()}, content {area.widget().width()}, '
                  f'its layout needs {area.widget().layout().minimumSize().width()}')
            for what in ('add_part_button', 'add_part_hint', 'review_button', 'remove_part_button'):
                widget = getattr(panel, what)
                place = widget.mapTo(area.widget(), QPoint()).x()
                print(f'   {what:18s} from {place} to {place + widget.width()}, visible {seen(widget)}, least width {widget.minimumSizeHint().width()}')
        for height in (700, 1):
            self.workspace.resize(1100, height)
            self.wait()
            for label, field in (('Frequencies and angles', panel.study_fields['study_frequencies_ghz']),
                                 ('Advanced settings valid', panel.shadow_bias), ('Surface mesh', panel.surface_picker.edit)):
                for section in panel.findChildren(QWidget):
                    if isinstance(getattr(section, 'header', None), QAbstractButton) and hasattr(section, 'body'):
                        section.header.setChecked(False)
                for part in (area, *panel._part_scrolls.values()):
                    part.verticalScrollBar().setValue(0)
                panel.show_part('body')
                self.wait()
                panel._go_to_requirement(label)
                self.wait()
                print(f'   window {self.workspace.height()} high, "Show me" for {label}: visible {seen(field)}')
                parent = field.parentWidget()
                while parent and os.environ['PANEL_FIX'] == '':
                    if isinstance(parent, QScrollArea):
                        port = parent.viewport()
                        top = field.mapTo(port, QPoint())
                        print(f'      in a viewport of {port.width()} x {port.height()}, content {parent.widget().width()} x {parent.widget().height()}: '
                              f'x {top.x()} to {top.x() + field.width()}, y {top.y()} to {top.y() + field.height()}')
                    parent = parent.parentWidget()


result = unittest.TextTestRunner(verbosity=0, stream=open(os.devnull, 'w')).run(unittest.TestSuite([Look()]))
for _, text in result.errors + result.failures:
    print(text[-900:])
sys.stdout.flush()
os._exit(0)
