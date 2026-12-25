"""UPD-084 in the real window: Join / Merge with each of the four policies, for files that number the azimuth in two ways.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-084/buttons.py

The button of the Datasets tab is pressed and the policy chosen in the dialog; numbers are compared with the known fields, and what the status line and the
history say is looked at. Then the result is drawn and saved, loaded again and compared.
"""
import os
import re
import sys
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtWidgets import QDialog, QMessageBox
from window import RcsGrid, UNITS, add, choose_rows, open_window, settle, work

from GRIM_Backend.ui.dataset_dialogs import JoinDialog

for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
wrong, f = 0, np.linspace(9., 11., 5)
LEVEL = dict(VV=1., HH=.8, VH=.3j, HV=.25j)


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def field(azimuth, channel, extra=0.):
    a = np.deg2rad(np.asarray(azimuth, float))[:, None]
    return LEVEL[channel] * ((2 + np.cos(a)) * np.exp(1j * np.sin(a) * (f - 9)) + extra * np.exp(1j * f) * (1.5 + np.sin(a)))


def dataset(azimuth, channels, extra=0.):
    rcs = np.stack([field(azimuth, c, extra) for c in channels], -1)[:, None]
    file = work / f'{len(list(work.glob("*.grim")))}.grim'              # through a file, as a user has them
    RcsGrid(azimuth, [0.], f, channels, rcs=rcs, units=UNITS, extra=dict(polarization_basis='earth V/H', time_convention='exp(+jwt)', phase_reference='origin')).save(str(file))
    return RcsGrid.load(str(file))


turn, half, closed = np.arange(0., 360., 5.), np.arange(-180., 180., 5.), np.arange(0., 361., 5.)
window = open_window(1500, 900)
names = ['A, 0 to 355', 'B, -180 to 175', 'C, 0 to 360']
for name, grid in zip(names, (dataset(turn, ['VV', 'HV', 'VH', 'HH'], .3), dataset(half, ['VV', 'HH', 'VH']), dataset(closed, ['VV', 'HH', 'VH'], .1))):
    add(window, grid, name)
settle(window)


def merge(policy, *rows):
    before = window.table.rowCount()
    window.status.showMessage('')
    choose_rows(window, *rows)

    def answer(dialog):
        dialog._policy.setCurrentIndex(dialog._policy.findData(policy))
        return QDialog.Accepted
    with mock.patch.object(JoinDialog, 'exec', answer):                 # a plain function, so that it gets the dialog
        window.btn_join.click(); settle(window, .4)
    said = re.sub(r'\s+', ' ', window.status.currentMessage())
    if window.table.rowCount() != before + 1:
        return None, said
    choose_rows(window, before)
    return window._selected_datasets_ordered(use_selection_order=True, empty_message='')[0][1], said


A, B, C = (lambda a, c: field(a, c, .3)), field, (lambda a, c: field(a, c, .1))
for policy, wanted in (('priority-first', A), ('priority-last', B), ('power-mean', lambda a, c: np.sqrt((abs(A(a, c)) ** 2 + abs(B(a, c)) ** 2) / 2)), ('coherent-mean', lambda a, c: (A(a, c) + B(a, c)) / 2)):
    grid, said = merge(policy, 0, 1)
    if grid is None:
        say(False, f'{policy}: no result; {said}'); continue
    az, rows = np.asarray(grid.azimuths), {c: k for k, c in enumerate(np.asarray(grid.polarizations).tolist())}
    good = len(az) == 72 and len(set(np.mod(np.round(az, 6), 360))) == 72
    for channel in ('VV', 'HH', 'VH', 'HV'):
        if channel not in rows:
            good = False; continue
        want = A(az, channel) if channel == 'HV' else wanted(az, channel)      # only A has HV
        own = np.sqrt(np.asarray(grid.rcs_power)[:, 0, :, rows[channel]]) if policy == 'power-mean' else np.asarray(grid.rcs)[:, 0, :, rows[channel]]
        good &= bool(np.allclose(own, abs(want) if policy == 'power-mean' else want, atol=3e-6))
    say(good and 'full turn' in said, f'{policy} of A and B: {grid.shape}, {az[0]:g} to {az[-1]:g}; {said[:420]}')
    if policy == 'power-mean':
        file = work / 'merged.grim'
        grid.save(str(file)); again = RcsGrid.load(str(file))
        say(np.array_equal(again.azimuths, grid.azimuths) and np.allclose(again.rcs_power, grid.rcs_power), 'saved and loaded: the same')
grid, said = merge('power-mean', 0, 2)
az = np.asarray(grid.azimuths); vv = np.asarray(grid.polarizations).tolist().index('VV')
own, want = np.asarray(grid.rcs_power)[:, 0, :, vv], (abs(A(az, 'VV')) ** 2 + abs(C(az, 'VV')) ** 2) / 2
say(len(az) == 73 and np.allclose(own, want, atol=1e-5) and np.allclose(own[0], own[-1], atol=1e-5), f'power-mean of A and C, closed: both ends are means of both files; {grid.shape}; {said[:260]}')
grid, said = merge('error', 0, 1)
say(grid is None and 'conflicting' in said, f'the default Join refuses other samples at the same numbers, as before: {said[:260]}')
window.close()
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
sys.stdout.flush(); os._exit(bool(wrong))
