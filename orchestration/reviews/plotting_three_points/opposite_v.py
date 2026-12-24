"""Two files hold the same field, but one stores V upwards and the other downwards. What do the actions of the Datasets tab do with VH?

GHOST, SENTRi and Assembly store V toward decreasing elevation ("earth V/H"), GRIM's conic conversion toward increasing elevation. VV and
HH are the same in both, VH and HV have the opposite sign. Assembly handles this when it adds fields: it changes the sign and says so.
Exits 1 when an action gives a wrong cross-pol, or a right one without a word about the changed sign. Run it with run.sh.
"""
import re
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path[1:1] = [str(HERE.parent / 'UPD-024_to_028'), str(HERE.parents[1] / 'checks')]
import probe_kit
from window import RcsGrid, UNITS, add, choose_rows, open_window, settle

from PySide6.QtWidgets import QDialog

import GRIM_Backend.ui.dataset_actions as actions
from GRIM_Backend.assembly.tree import _match_cross_pol_signs
from GRIM_Backend.datasets.coordinates import CONIC_VH_BASIS_CONVENTION

azimuth, channels, LEVEL = np.arange(-10, 11, 1.), ['VV', 'HH', 'VH'], np.array([1., .8, .3])


def stored(basis, sign, frequency):
    samples = np.ones((len(azimuth), 1, len(frequency), 3), complex) * LEVEL * np.array([1, 1, sign])
    return RcsGrid(azimuth, [0.], frequency, channels, rcs=samples, units=UNITS, extra=dict(
        polarization_basis=basis, time_convention='exp(+jwt)', phase_reference='origin'))


class Answers(QDialog):
    policy = 'error'

    def __init__(self, *_args, **_kwargs):
        super().__init__()

    def exec(self):
        return QDialog.Accepted

    def get_params(self):
        return dict(policy=self.policy, tol=1e-6)


actions.JoinDialog = Answers
low, high = np.linspace(9, 10, 5), np.linspace(10.25, 11.25, 5)
window = open_window()
add(window, stored('earth V/H', 1, low), 'body')
add(window, stored(CONIC_VH_BASIS_CONVENTION, -1, low), 'feature')
add(window, stored(CONIC_VH_BASIS_CONVENTION, -1, high), 'next band')
settle(window)
bad = 0
for label, button, rows, policy, right in (
        ('Coherent +', 'btn_coherent_add', (0, 1), None, .6), ('Coherent -', 'btn_coherent_sub', (0, 1), None, 0.),
        ('Coherent ÷', 'btn_coherent_div', (0, 1), None, 1.), ('Merge, coherent mean', 'btn_join', (0, 1), 'coherent-mean', .3),
        ('Join two bands', 'btn_join', (0, 2), 'error', .3)):
    Answers.policy, before = policy, window.table.rowCount()
    choose_rows(window, *rows)
    getattr(window, button).click()
    settle(window, 1.)
    said = window.status.currentMessage()
    if window.table.rowCount() == before:
        print(f'{label:21s}| no new dataset | "{said[:260]}"')
        continue
    result = window.table.item(window.table.rowCount() - 1, 0).data(0x0100)
    vh = result.rcs[0, 0, :, 2].real
    good = np.allclose(vh, right, atol=1e-6) or (label != 'Coherent ÷' and np.allclose(vh, -right, atol=1e-6))
    told = bool(re.search(r'VH|cross-pol|V direction|opposite', said, re.I))
    bad += not (good and told)
    print(f'{label:21s}| VH over frequency {np.round(vh, 2).tolist()}, right would be {right:g} everywhere: {"right" if good else "WRONG"} | '
          f'{"says so" if told else "says only"}: "{said[:150]}"')
matched, notes = _match_cross_pol_signs([stored('earth V/H', 1, low), stored(CONIC_VH_BASIS_CONVENTION, -1, low)], ['body', 'feature'])
print(f'Assembly, Field +    | VH over frequency {np.round(matched[0].coherent_add(matched[1]).rcs[0, 0, :, 2].real, 2).tolist()} | says so: {notes[0]!r}')
print('all right' if not bad else f'{bad} of 5 actions wrong or silent')
probe_kit.leave(1 if bad else 0)
