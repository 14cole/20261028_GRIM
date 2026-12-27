"""UPD-143 removes the window "Combine datasets". Do the buttons of the Plotting tab give what that window gave?

    PYTHONPATH=orchestration/checks:CHECKOUT:CHECKOUT/tools/GHOST python same_sums.py CHECKOUT OUT

CHECKOUT is a version that still has the window. The same inputs are added twice: with the function behind the window's Build button,
and with Coherent + and Incoherent + of the Plotting tab, after Overlap or Align where the window matched the samples itself.
Lines begin with "same", "LOOK" (another result, or one of the two refuses) or "WRONG" (a step failed).
"""
import sys
import time
import traceback

import numpy as np

from probe_kit import Probe, leave

p = Probe('same-sums', paths=('tools/GHOST',), limit=280)
app = p.app()
from PySide6.QtCore import QItemSelectionModel, Qt
from GRIM_Backend.assembly import tree
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui.app import GrimCutWindow

UNITS = dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm')
UP, DOWN = 'grim_conic_spherical_vh_v1', 'earth V/H'
ALL = ('VV', 'HH', 'VH', 'HV')


def interpolate(dialog):
    dialog._radio_interp.setChecked(True)
    return 1


p.on_dialog['AlignDialog'] = interpolate
window = GrimCutWindow()
window._confirm_python_script_close = lambda *_: True
window.show()
bad = 0


def say(word, text):
    global bad
    bad += word == 'WRONG'
    print(word, text, flush=True)


def settle(seconds=.05):
    end = time.monotonic() + seconds
    while time.monotonic() < end or window._background_job_active():
        app.processEvents()
        time.sleep(.004)


def grid(seed, azimuths, channels=ALL, elevations=(0., 10.), frequencies=(9., 10.), basis=None, phase=True):
    """A smooth field that is the same function of the look, whatever samples are asked for."""
    rng = np.random.default_rng(seed)
    a = {channel: rng.normal(size=4) for channel in ALL}
    azimuths, elevations, frequencies = (np.asarray(x, float) for x in (azimuths, elevations, frequencies))
    turn = np.radians(azimuths)[:, None, None]
    fields = []
    for channel in channels:
        k = a[channel]
        value = ((2. + k[0] * np.sin(turn)) * (1. + .1 * k[1] * elevations[None, :, None] / 10.)
                 * np.exp(1j * (k[2] * np.cos(turn) + k[3] * frequencies[None, None, :])))
        if basis == UP and channel in ('VH', 'HV'):
            value = -value
        fields.append(value)
    field = np.stack(fields, axis=-1)
    extra = {} if basis is None else {'polarization_basis': basis}
    if phase:
        return RcsGrid(azimuths, elevations, frequencies, list(channels), rcs=field, units=dict(UNITS), extra=extra)
    return RcsGrid(azimuths, elevations, frequencies, list(channels), rcs=None, rcs_power=np.abs(field) ** 2,
                   rcs_phase=np.full(field.shape, np.nan), rcs_domain='power_phase', units=dict(UNITS), extra=extra)


def by_window(parts, axis_mode):
    """parts: a list of (name, grid or list of parts, 'field' or 'power')."""
    panel = window.assembly_workspace.assembly_tree_panel.tree
    modes = {'field': tree._MODE_COH, 'power': tree._MODE_INCOH}

    def fill(node, members):
        for name, what, mode in members:
            child = panel._make_node(name, tree._TYPE_BRANCH, node, edit=False) if isinstance(what, list) else panel._make_leaf(name, what)
            if isinstance(what, list):
                fill(child, what)
            else:
                node.addChild(child)
            tree._set_node_mode(child, modes[mode])
    root = panel._make_node('sum', tree._TYPE_ROOT, edit=False)
    panel.addTopLevelItem(root)
    fill(root, parts)
    result, _history = tree.build_assembly_grid(root, axis_mode=axis_mode, report=[])
    panel.takeTopLevelItem(panel.indexOfTopLevelItem(root))
    return result


def rows(*names):
    table = window.table
    listed = {table.item(row, 0).text(): row for row in range(table.rowCount())}
    table.clearSelection()
    for name in names:
        table.selectionModel().select(table.model().index(listed[name], 0), QItemSelectionModel.Select | QItemSelectionModel.Rows)
    settle()


def press(button, *names):
    """Press a button of the datasets for these rows. Gives the names of the rows that are new."""
    before = window.table.rowCount()
    rows(*names)
    getattr(window, button).click()
    settle(.1)
    return [window.table.item(row, 0).text() for row in range(before, window.table.rowCount())]


def by_buttons(steps, inputs):
    window.table.setRowCount(0)
    settle()
    for name, what in inputs.items():
        window._add_dataset_row(what, name, '', file_name='')
    known = dict(inputs)
    last = None
    for button, *names in steps:
        # A name that begins with * stands for the results of the step before.
        chosen = [name for each in names for name in (last if each == '*' else [each])]
        last = press(button, *chosen)
        if not last:
            raise ValueError(f'{button[4:]}: {window.status.currentMessage()}')
    row = window.table.rowCount() - 1
    return window.table.item(row, 0).data(Qt.UserRole)


def samples(result, power):
    values = np.asarray(result.power if power else result.rcs)
    turn = 360.
    return {(round(float(az) % turn, 5) % turn, round(float(el), 5), round(float(f), 5), str(channel)): values[i, j, k, m]
            for i, az in enumerate(result.azimuths) for j, el in enumerate(result.elevations)
            for k, f in enumerate(result.frequencies) for m, channel in enumerate(result.polarizations)}


def case(title, parts, axis_mode, steps, power=False):
    flat = {}

    def collect(members):
        for name, what, _mode in members:
            collect(what) if isinstance(what, list) else flat.__setitem__(name, what)
    collect(parts)
    found = []
    for make in (lambda: by_window(parts, axis_mode), lambda: by_buttons(steps, flat)):
        try:
            found.append(make())
        except (ValueError, TypeError) as error:
            found.append(f'{type(error).__name__}: {error}'[:230])
        except Exception:
            say('WRONG', f'{title}: {traceback.format_exc()[-700:]}')
            return
    texts = [each if isinstance(each, str) else None for each in found]
    if any(texts):
        say('same' if all(texts) else 'LOOK', f'{title}: the window: {texts[0] or "a result"} | Plotting: {texts[1] or "a result"}')
        return
    first, second = (samples(each, power) for each in found)
    shared = first.keys() & second.keys()
    scale = max(np.sqrt(np.mean([abs(v) ** 2 for v in first.values()])), 1e-30)
    worst = max((abs(first[key] - second[key]) for key in shared), default=np.inf) / scale
    equal = first.keys() == second.keys() and worst < 1e-5
    say('same' if equal else 'LOOK', f'{title}: {len(first)} samples in the window, {len(second)} in Plotting, {len(shared)} shared; '
        f'largest difference {worst:.1e} of the usual size')


full, signed, sector = np.arange(0., 360., 10.), np.arange(-180., 180., 10.), np.arange(-30., 31., 10.)
A, B, C = grid(1, full), grid(2, full), grid(3, full)
two = lambda mode, a=A, b=B: [('a', a, mode), ('b', b, mode)]
case('two fields', two('field'), 'strict', [('btn_coherent_add', 'a', 'b')])
case('two powers', two('power'), 'strict', [('btn_incoherent_add', 'a', 'b')], power=True)
case('three fields', two('field') + [('c', C, 'field')], 'strict', [('btn_coherent_add', 'a', 'b', 'c')])
case('three powers', two('power') + [('c', C, 'power')], 'strict', [('btn_incoherent_add', 'a', 'b', 'c')], power=True)
case('two fields and a power', two('field') + [('c', C, 'power')], 'strict',
     [('btn_coherent_add', 'a', 'b'), ('btn_incoherent_add', '*', 'c')], power=True)
case('a branch with two powers, and a field', [('branch', two('power'), 'power'), ('c', C, 'field')], 'strict',
     [('btn_incoherent_add', 'a', 'b'), ('btn_incoherent_add', '*', 'c')], power=True)
case('V stored in the other direction', two('field', grid(1, full, basis=DOWN), grid(2, full, basis=UP)), 'strict',
     [('btn_coherent_add', 'a', 'b')])
for name, mode, button in (('fields', 'field', 'btn_coherent_add'), ('powers', 'power', 'btn_incoherent_add')):
    power = mode == 'power'
    case(f'{name}, 0 to 360 and -180 to 180, Strict', two(mode, A, grid(2, signed)), 'strict', [(button, 'a', 'b')], power)
    case(f'{name}, 0 to 360 and -180 to 180, after Overlap', two(mode, A, grid(2, signed)), 'intersect',
         [('btn_overlap', 'a', 'b'), (button, '*')], power)
    case(f'{name}, a full turn and a sector, Intersect and Overlap', two(mode, A, grid(2, sector)), 'intersect',
         [('btn_overlap', 'a', 'b'), (button, '*')], power)
    case(f'{name}, other elevations and frequencies, Intersect and Overlap',
         two(mode, A, grid(2, full, elevations=(10., 20.), frequencies=(10., 11.))), 'intersect',
         [('btn_overlap', 'a', 'b'), (button, '*')], power)
    case(f'{name}, one file with VV and HH only', two(mode, A, grid(2, full, ('VV', 'HH'))), 'intersect', [(button, 'a', 'b')], power)
    case(f'{name}, one file with HV and one with VH', two(mode, grid(1, full, ('VV', 'HV')), grid(2, full, ('VV', 'VH'))), 'intersect',
         [(button, 'a', 'b')], power)
    case(f'{name} on other samples, Strict', two(mode, A, grid(2, full + 5.)), 'strict', [(button, 'a', 'b')], power)
fine = np.arange(0., 360., 5.)
case('powers on another step, Interpolate and Align', two('power', A, grid(2, fine)), 'interp',
     [('btn_align', 'a', 'b'), ('btn_incoherent_add', 'a', '*')], power=True)
case('powers on another step, the finer one is made coarse', two('power', grid(1, fine), B), 'interp',
     [('btn_align', 'a', 'b'), ('btn_incoherent_add', 'a', '*')], power=True)
case('a power without phase added as a field', two('field', A, grid(2, full, phase=False)), 'strict', [('btn_coherent_add', 'a', 'b')])
for problem in p.problems:
    say('WRONG', f'{problem["where"]}: {problem["error"]}')
print(bad, 'WRONG', flush=True)
leave(0)
