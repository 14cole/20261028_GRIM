"""UPD-075 and 076 in the real window: a SENTRi file and a PO Solver result of the same body, with other channels and azimuths numbered another way.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-075_to_077/window_actions.py

The buttons of the Datasets tab are pressed; numbers are compared with the known fields, and what the status line and History say is looked at.
"""
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028')]
import numpy as np
from PySide6.QtWidgets import QDialog, QMessageBox
from window import RcsGrid, UNITS, add, choose_rows, open_window, settle, work

import GRIM_Backend.ui.dataset_actions as actions
from GRIM_Backend.datasets.constants import CONIC_VH_BASIS_CONVENTION as UP

for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes))
wrong, f = 0, np.linspace(9., 11., 5)
LEVEL = dict(VV=1., HH=.8, VH=.3j, HV=.25j)


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def field(azimuth, channel, part):
    """A body whose response is a smooth function of the direction; part 1 is a small change of it."""
    a = np.deg2rad(np.asarray(azimuth, float))[:, None]
    return LEVEL[channel] * ((2 + np.cos(a)) * np.exp(1j * np.sin(a) * (f - 9)) if part == 0 else .1 * np.exp(1j * (a - a + f)) * np.sin(a))


def dataset(azimuth, channels, parts, basis='earth V/H'):
    turn = {'VH': -1, 'HV': -1} if basis == UP else {}
    rcs = np.stack([turn.get(c, 1) * sum(field(azimuth, c, part) for part in parts) for c in channels], -1)[:, None]
    return RcsGrid(azimuth, [0.], f, channels, rcs=rcs, units=UNITS, extra=dict(polarization_basis=basis, time_convention='exp(+jwt)', phase_reference='origin'))


class Align(QDialog):
    mode = 'intersect'

    def __init__(self, *_args, **_kwargs):
        super().__init__()

    def exec(self):
        return QDialog.Accepted

    def get_mode(self):
        return self.mode


actions.AlignDialog = Align
turn, half = np.arange(0., 360., 5.), np.arange(-180., 180., 5.)
sentri, po = ['VV', 'HV', 'VH', 'HH'], ['VV', 'HH', 'VH']
window = open_window(1500, 900)
names = ['SENTRi', 'PO', 'PO at the same angles', 'conic', 'only HV', 'half a step', 'sector']
for name, grid in zip(names, (dataset(turn, sentri, (0, 1)), dataset(half, po, (0,)), dataset(turn, po, (0,)), dataset(turn, ['HH', 'VH'], (0,), UP), dataset(turn, ['HV'], (0,)),
                              dataset(half + 2.5, po, (0,)), dataset(np.arange(-30., 31., 5.), po, (0,)))):
    add(window, grid, name)
settle(window)
at = {name: k for k, name in enumerate(names)}


def press(button, *rows):
    """Press this button with these rows chosen, first one first; the new dataset if there is one, and the status line."""
    before = window.table.rowCount()
    window.status.showMessage('')
    choose_rows(window, *rows)
    getattr(window, button).click(); settle(window, .3)
    said, new = window.status.currentMessage(), window.table.rowCount() - 1 if window.table.rowCount() > before else None
    if new is None:
        return None, None, said
    choose_rows(window, new)                # may write a word of its own
    return new, window._selected_datasets_ordered(use_selection_order=True, empty_message='')[0][1], said


def right(grid, wanted, azimuth, channels):
    return (grid is not None and grid.polarizations.tolist() == channels and np.allclose(grid.azimuths, azimuth) and
            np.allclose(grid.rcs[:, 0], np.stack([wanted(azimuth, c) for c in channels], -1), atol=2e-6))


status = lambda text: re.sub(r'\s+', ' ', text)[:330]
# 1. The way there was before: refused, and now with a reason that helps.
new, grid, said = press('btn_coherent_sub', at['SENTRi'], at['PO'])
say(new is None and 'azimuth' in said.lower(), f'SENTRi - PO without Align: {status(said)}')
# 2. Align, then subtract.
new, grid, said = press('btn_align', at['SENTRi'], at['PO'])
say(right(grid, lambda a, c: field(a, c, 0), turn, ['VV', 'VH', 'HH']) and 'full turn' in said, f'Align PO to SENTRi, intersect: {None if grid is None else len(grid.azimuths)} of 72 looks: {status(said)}')
aligned = new
new, grid, said = press('btn_coherent_sub', at['SENTRi'], aligned)
say(right(grid, lambda a, c: field(a, c, 1), turn, ['VV', 'VH', 'HH']) and 'HV' in said, f'SENTRi - PO [Aligned]: {status(said)}')
file = work / 'difference.grim'; grid.save(str(file)); again = RcsGrid.load(str(file))
say(right(again, lambda a, c: field(a, c, 1), turn, ['VV', 'VH', 'HH']), 'the difference saved and loaded')
# 3. The other way round, and the other actions.
new, grid, said = press('btn_align', at['PO'], at['SENTRi'])
say(right(grid, lambda a, c: field(a, c, 0) + field(a, c, 1), half, po) and 'channels' in said, f'Align SENTRi to PO: {status(said)}')
for button, name, wanted in (('btn_coherent_add', 'Coherent +', lambda a, c: 2 * field(a, c, 0) + field(a, c, 1)), ('btn_coherent_div', 'Coherent /', lambda a, c: 1 + field(a, c, 1) / field(a, c, 0))):
    new, grid, said = press(button, at['SENTRi'], at['PO at the same angles'])
    say(right(grid, wanted, turn, ['VV', 'VH', 'HH']) and 'HV' in said, f'{name}: {status(said)}')
new, grid, said = press('btn_coherent_add', at['SENTRi'], at['conic'])
say(right(grid, lambda a, c: 2 * field(a, c, 0) + field(a, c, 1), turn, ['VH', 'HH']) and 'VV' in said and 'sign' in said, f'Coherent + with a file that stores V upwards: {status(said)}')
for button, name in (('btn_incoherent_add', 'Incoherent +'), ('btn_incoherent_sub', 'Incoherent -')):
    if not hasattr(window, button):
        continue
    new, grid, said = press(button, at['SENTRi'], at['PO at the same angles'])
    if grid is None:
        say('smaller' in said or 'negative' in said, f'{name}: {status(said)}'); continue
    power = lambda a, c: abs(field(a, c, 0) + field(a, c, 1)) ** 2 + (1 if name.endswith('+') else -1) * abs(field(a, c, 0)) ** 2
    ok = grid.polarizations.tolist() == ['VV', 'VH', 'HH'] and np.allclose(grid.power[:, 0], np.stack([power(turn, c) for c in grid.polarizations], -1), atol=1e-5)
    say(ok and 'HV' in said, f'{name}: {status(said)}')
# 4. Nothing in common.
new, grid, said = press('btn_coherent_add', at['PO at the same angles'], at['only HV'])
say(new is None and 'common' in said.lower(), f'no common channel: {status(said)}')
# 5. Interpolate, also between the last and the first look.
Align.mode = 'interp'
new, grid, said = press('btn_align', at['half a step'], at['PO'])
mean = lambda a, c: (field(np.asarray(a) - 2.5, c, 0) + field(np.asarray(a) + 2.5, c, 0)) / 2
say(right(grid, mean, half + 2.5, po), f'Interpolate half a step, across the seam: {status(said)}')
new, grid, said = press('btn_align', at['SENTRi'], at['sector'])
say(new is None and 'extrapolation' in said, f'Interpolate a sector to a full turn: {status(said)}')
window.close()
print('ALL RIGHT' if not wrong else f'{wrong} WRONG')
sys.stdout.flush(); os._exit(bool(wrong))
