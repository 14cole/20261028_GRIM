"""UPD-079 and 080 in the real window: Overlap and Join with files that number the azimuth in two ways.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-079_to_081/buttons.py

The buttons of the Datasets tab are pressed; numbers are compared with the known fields, and what the status line says is looked at.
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


def field(azimuth, channel, extra=0., band=f):
    a = np.deg2rad(np.asarray(azimuth, float))[:, None]
    return LEVEL[channel] * ((2 + np.cos(a)) * np.exp(1j * np.sin(a) * (band - 9)) + extra * np.exp(1j * band) * np.sin(a))


def dataset(azimuth, channels, extra=0., band=f):
    rcs = np.stack([field(azimuth, c, extra, band) for c in channels], -1)[:, None]
    file = work / f'{len(list(work.glob("*.grim")))}.grim'              # through a file, as a user has them
    RcsGrid(azimuth, [0.], band, channels, rcs=rcs, units=UNITS, extra=dict(polarization_basis='earth V/H', time_convention='exp(+jwt)', phase_reference='origin')).save(str(file))
    return RcsGrid.load(str(file))


turn, half = np.arange(0., 360., 5.), np.arange(-180., 180., 5.)
sentri, po = ['VV', 'HV', 'VH', 'HH'], ['VV', 'HH', 'VH']
window = open_window(1500, 900)
names = ['SENTRi', 'PO', 'PO, 0 to 355', 'low band', 'high band', 'another body', 'sector']
for name, grid in zip(names, (dataset(turn, sentri, .1), dataset(half, po), dataset(turn, po), dataset(turn, po, band=f[:3]), dataset(half, po, band=f[2:]), dataset(half[:36], po, .01), dataset(np.arange(-30., 31., 5.), po))):
    add(window, grid, name)
settle(window)
at = {name: k for k, name in enumerate(names)}


def press(button, *rows):
    """The new datasets and the status line after this button, with these rows chosen."""
    before = window.table.rowCount()
    window.status.showMessage('')
    choose_rows(window, *rows)
    with mock.patch.object(JoinDialog, 'exec', return_value=QDialog.Accepted):
        getattr(window, button).click(); settle(window, .4)
    said, found = re.sub(r'\s+', ' ', window.status.currentMessage()), []
    for row in range(before, window.table.rowCount()):
        choose_rows(window, row)
        found.append((row, window._selected_datasets_ordered(use_selection_order=True, empty_message='')[0][1]))
    return found, said[:300]


def right(grid, wanted, azimuth, band=f):
    return (len(grid.azimuths) == len(azimuth) and len(grid.frequencies) == len(band) and np.allclose(grid.azimuths, azimuth) and np.allclose(grid.frequencies, band) and
            np.allclose(grid.rcs[:, 0], np.stack([wanted(azimuth, c) for c in grid.polarizations.tolist()], -1), atol=2e-6))


new, said = press('btn_overlap', at['SENTRi'], at['PO'])
say(len(new) == 2 and right(new[0][1], lambda a, c: field(a, c, .1), half) and right(new[1][1], field, half) and 'full turn apart were matched' in said,
    f'Overlap of a SENTRi file and a PO result: {[grid.shape for _row, grid in new]}; {said}')
if len(new) == 2:
    rest, said = press('btn_coherent_sub', new[0][0], new[1][0])
    say(len(rest) == 1 and right(rest[0][1], lambda a, c: field(a, c, .1) - field(a, c), half), f'their difference: {[grid.shape for _row, grid in rest]}; {said}')
new, said = press('btn_overlap', at['SENTRi'], at['sector'])
say(len(new) == 2 and right(new[0][1], lambda a, c: field(a, c, .1), np.arange(-30., 31., 5.)), f'Overlap with a sector across 0 degrees: {[(grid.azimuths[0], grid.azimuths[-1]) for _row, grid in new]}; {said}')
new, said = press('btn_join', at['PO'], at['PO, 0 to 355'])
say(len(new) == 1 and right(new[0][1], field, half) and 'were matched' in said, f'Join of one result in both numberings: {[grid.shape for _row, grid in new]}; {said}')
new, said = press('btn_join', at['low band'], at['high band'])
say(len(new) == 1 and right(new[0][1], field, half), f'Join of two bands in two numberings: {[grid.shape for _row, grid in new]}; {said}')
new, said = press('btn_join', at['PO, 0 to 355'], at['another body'])
say(len(new) == 1 and new[0][1].shape[0] == 108 and 'kept side by side, because the samples differ' in said, f'Join with other samples a turn apart: {[grid.shape for _row, grid in new]}; {said}')
new, said = press('btn_join', at['PO'], at['another body'])
say(not new and 'conflicting' in said, f'Join with other samples at the same numbers is refused as before: {said}')
window.close()
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
sys.stdout.flush(); os._exit(bool(wrong))
