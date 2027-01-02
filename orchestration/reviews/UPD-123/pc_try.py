"""UPD-123: what the check on a real PC does in the PO Solver and Plotting tabs, done in the window without a screen, with the files of `pc`. (rocket_window.py does it for Assembly.)

    PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python pc_try.py PC_FOLDER PICTURE_FOLDER [plots]
"""
import sys
import time
from pathlib import Path
from unittest import mock

HERE, files, pictures = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parents[1] / 'checks')]
import numpy as np
from PySide6.QtWidgets import QFileDialog
from GRIM_Backend.datasets.grid import RcsGrid
from window import app, button, choose_rows, open_window, pick, settle, work
from probe_kit import leave


def wait(seconds, until):
    end = time.monotonic() + seconds
    while time.monotonic() < end and not until():
        app.processEvents()
        time.sleep(.005)
    return until()


def shot(name):
    settle(window, .3)
    window.grab().save(str(pictures / f'{name}.png'))


window = open_window(1500, 900)
settle(window, .3)
# --- PO Solver: rocket.stl in inches, 1.5 GHz, azimuth 0 to 355 in steps of 5, elevation 0, "Solve the round body with GHOST"
if sys.argv[3:] != ['plots']:
    window.main_tabs.setCurrentWidget(window.po_solver)
    settle(window, .3)
    page = window.po_solver.workspace
    from po_method import with_boxes
    with_boxes(page)             # the "Method" list, since UPD-283
    with mock.patch.object(QFileDialog, 'getOpenFileName', return_value=(str(files / 'rocket.stl'), '')):
        page.mesh.button.click()
    page.units.setCurrentIndex(page.units.findData('inches'))
    print('mesh read:', wait(60, lambda: page._survey is not None and page._survey.round_body is not None), page.mesh_size.text())
    for entry, text in zip(page.axes.values(), ('1.5', (0., 355., 5.), '0')):
        if isinstance(text, tuple):
            entry.set_range(*text)
        else:
            entry.list.setText(text)
            entry.mode.setCurrentIndex(0)
    page.round_body.setChecked(True)
    settle(window, .3)
    shot('po_ready')
    began = time.monotonic()
    page.solve_button.click()
    print('done:', wait(300, lambda: page.runs.runs and page.runs.runs[-1].state not in ('Running', 'Waiting') and not page.job_is_running()), f'after {time.monotonic() - began:.0f} s,', page.error.text(), [run.state for run in page.runs.runs])
    shot('po_done')
    run = page.runs.runs[-1]
    built, expected = RcsGrid.load(str(run.path)), np.load(files / 'expected_po.npz')
    off = np.abs(np.asarray(built.rcs) - expected['field']).max() / np.abs(expected['field']).max()
    print('right' if off < 1e-5 else 'WRONG', f'the PO Solver tab gives the expected numbers, off by {off:.1e}')
# --- Plotting: the two almost equal runs in the I/Q views, and an ISAR image of three targets
window.main_tabs.setCurrentIndex(0)
window._handle_files_dropped([str(files / name) for name in ('run_0.grim', 'run_1.grim', 'targets.grim')])
wait(20, lambda: window.table.rowCount() >= 3 and not window._background_job_active())
settle(window, .5)
print('rows:', [window.table.item(row, 0).text() for row in range(window.table.rowCount())])
names = [window.table.item(row, 0).text() for row in range(window.table.rowCount())]
two = [row for row, name in enumerate(names) if name.startswith('run_')]
choose_rows(window, *two)
pick(window.list_pol, [0]), pick(window.list_elev, [0]), pick(window.list_az, [0]), window.list_freq.selectAll()
settle(window)
button(window, 'phase_analysis').click()
settle(window)
views = window.inline_analysis.phase_view
for name in [views.itemText(k) for k in range(views.count()) if views.itemText(k).startswith('I/Q')]:
    began = time.monotonic()
    views.setCurrentIndex(views.findText(name))
    settle(window, .1)
    window.plot_canvas.draw()
    print(f'{name}: {time.monotonic() - began:.1f} s')
shot('iq')
window._show_plot_workspace('isar')
settle(window)
choose_rows(window, next(row for row, name in enumerate(names) if name.startswith('targets')))
pick(window.list_pol, [0]), pick(window.list_elev, [0]), window.list_az.selectAll(), window.list_freq.selectAll()
settle(window)
controls = window._plot_controls_by_tab['isar']
print('ISAR buttons:', list(controls))
controls['isar_image'].click()
wait(30, lambda: not getattr(window, '_isar_busy', False) and not window._background_job_active() and bool(window._current_isar_image_meshes()))
settle(window, 1.)
shot('isar')
for mesh in window._current_isar_image_meshes():
    values = np.ma.filled(np.ma.asarray(getattr(mesh, 'native_values', mesh.get_array()), float), -np.inf)
    low_x, high_x, low_y, high_y = mesh.native_extent
    centers = lambda low, high, count: low + (np.arange(count) + .5) * (high - low) / count
    x, y = centers(low_x, high_x, values.shape[1]), centers(low_y, high_y, values.shape[0])
    print('axes:', mesh.axes.get_xlabel(), '|', mesh.axes.get_ylabel(), values.shape, len(x), len(y))
    left = values.reshape(len(y), len(x)).copy()
    for _ in range(3):
        row, column = np.unravel_index(np.argmax(left), left.shape)
        print(f'   spot at {x[column]:.2f}, {y[row]:.2f}: {left[row, column]:.1f} dB')
        left[np.ix_(np.abs(y - y[row]) < 4, np.abs(x - x[column]) < 4)] = -np.inf
sys.stdout.flush()
leave(0)
