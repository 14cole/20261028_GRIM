"""Assembly in the real window: is the right edge cut off, does "Show me" show the field, are all body azimuths counted?

    run.sh CHECKOUT assembly_panel.py [WIDTHxHEIGHT]
"""
import os
import sys
import time
import warnings
from pathlib import Path

for folder in ('.', 'tools/GHOST'):                      # the workflow for Windows starts this file with the checkout as argument
    if len(sys.argv) > 1 and (Path(sys.argv[1]) / folder / 'tools').is_dir():
        sys.path[:0] = [str(Path(sys.argv[1]).resolve()), str(Path(sys.argv[1]).resolve() / 'tools/GHOST')]
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
warnings.simplefilter('ignore')
import numpy as np
from PySide6.QtWidgets import QAbstractButton, QApplication, QWidget
from tests.test_assembly_features import BuildFiles, WING_GEO

size = next((a for a in sys.argv[1:] if 'x' in a and a.replace('x', '').isdigit()), '1280x673')
app = QApplication([])
app.setQuitOnLastWindowClosed(False)


class Files(BuildFiles):
    def runTest(self):
        pass


files = Files()
files.setUp()
os.environ['GRIM_ASSEMBLY_DRAFT_DIR'] = str(files.dir / 'drafts')
from GRIM_Backend.ui.app import GrimCutWindow


class Vehicle:
    def __init__(self, azimuths=np.arange(0., 360., 30.), wings=0, change=None, name='changed', wing='Wing'):
        self.window = GrimCutWindow()
        self.window.resize(*map(int, size.split('x')))
        self.window.show()
        self.panel = panel = self.window.feature_assembly_panel
        self.window.main_tabs.setCurrentWidget(self.window.assembly_workspace)
        self.results = self.window.assembly_workspace.response_comparison
        self.wait()
        body = files.body('body.grim', azimuths)
        if change:
            body = files.rewrite(body, f'{name}.grim', change)
        for picker, path in ((panel.base_picker, body), (panel.surface_picker, files.dir / 'box.stl')):
            picker.set_path(str(path))
            picker.editing_finished.emit()
            self.wait()
        for combo in (panel.surface_units, panel.coordinate_units):
            combo.setCurrentIndex(combo.findData('meters'))
            self.wait()
        for number in range(wings):
            (files.dir / 'wing.geo').write_text(WING_GEO)
            panel.add_wing([str(files.dir / 'wing.geo')], f'{wing} {number + 1}')
            page = panel.wing_page
            page.geometry_units.setCurrentIndex(page.geometry_units.findData('meters'))
            page.table.item(0, 1).setText('0.22, -0.02, 0')
            page.table.item(0, 2).setText('0.4, -0.05, 0')
            self.wait()
        panel.show_part('body')
        self.wait()

    def wait(self, limit=40):
        end, quiet = time.monotonic() + limit, 0
        while quiet < 25 and time.monotonic() < end:
            app.processEvents()
            busy = self.panel.job_is_running() or self.panel._geometry_preview_timer.isActive() or self.results._thread is not None
            quiet = 0 if busy else quiet + 1
            time.sleep(.004)


def seen(widget):
    part = widget.visibleRegion().boundingRect()
    return part.width() * part.height() / max(1, widget.width() * widget.height())


def edge(vehicle, what):
    panel, table = vehicle.panel, vehicle.panel.parts_table
    mark = table.visualItemRect(table.item(0, 4))
    shown = (mark & table.viewport().visibleRegion().boundingRect()).width() / mark.width()
    print(f'{size}, {what}: share that is visible of "Checks and options" {seen(panel.review_button):.0%}, '
          f'"Browse…" {seen(panel.base_picker.button):.0%}, "Remove" {seen(panel.remove_part_button):.0%}, the status mark {shown:.0%}')


vehicle = Vehicle()
edge(vehicle, 'body only')
vehicle.window.hide()
vehicle = Vehicle(wings=1, wing='Wing with a name that is much longer than the panel is wide, as some names are')
edge(vehicle, 'body and a wing with a long name')
for wings in (1, 3):
    vehicle.window.hide()
    vehicle = Vehicle(wings=wings)
    edge(vehicle, f'body and {wings} wing{"s"[:wings - 1]}')

panel = vehicle.panel
for name, label, widget in (('a frequency', 'Frequencies and angles', panel.study_fields['study_frequencies_ghz']),
                            ('an advanced setting', 'Advanced settings valid', panel.shadow_bias),
                            ('the mesh button', 'Reviewed solve ↔ mesh binding', panel.check_surface_binding_button),
                            ('the mesh file', 'Surface mesh', panel.surface_picker)):
    for section in panel.findChildren(QWidget):
        header = getattr(section, 'header', None)
        if isinstance(header, QAbstractButton) and hasattr(section, 'body') and header.isCheckable():
            header.setChecked(False)
    for area in [*panel._part_scrolls.values(), getattr(panel, 'parts_area', None)]:
        if area is not None:
            area.verticalScrollBar().setValue(0)
    panel.show_part('body')
    vehicle.wait()
    shares = []
    for _click in range(2):
        panel._go_to_requirement(label)
        vehicle.wait()
        shares.append(f'{seen(widget):.0%}')
    print(f'"Show me" for {name}: visible after the first click {shares[0]}, after the second {shares[1]}')

vehicle.window.hide()
for kind in (np.float64, np.float32):
    def change(data, flash=120.):
        shape = data['rcs_amp_real'].shape
        size = np.full(len(data['azimuths']), .01)
        size[np.asarray(data['azimuths'], float) == flash] = 1.
        size = size.reshape((-1,) + (1,) * (len(shape) - 1)) * np.ones(shape)
        data['rcs_amp_real'], data['rcs_amp_imag'] = size, 0 * size
        if 'rcs_power' in data:
            data['rcs_power'], data['rcs_phase'] = np.asarray(4 * np.pi * size ** 2, np.float32), np.zeros(shape, np.float32)
        data['azimuths'] = np.asarray(data['azimuths'], kind)
    vehicle = Vehicle(np.arange(0., 360.), change=change, name=kind.__name__)
    vehicle.panel.build_button.click()
    vehicle.wait()
    table = vehicle.results.table
    for row in range(table.rowCount()):
        if table.item(row, 0).text() == 'Body' or table.rowCount() == 1:
            print(f'body with azimuths in {kind.__name__}, flash at 120 deg:',
                  {table.horizontalHeaderItem(c).text(): table.item(row, c).text() for c in range(table.columnCount())},
                  '| azimuths:', [len(r['azimuths']) for r in vehicle.results._rows][row])
    if not table.rowCount():
        print(f'body with azimuths in {kind.__name__}: no result;', vehicle.panel.status_label.text() if hasattr(vehicle.panel, 'status_label') else '')
    vehicle.window.hide()
sys.stdout.flush()
os._exit(0)
