"""Python tab, headless scripting, command line, examples and diagnostics.

The probe works in the real window while the Python tab records. The recorded
script then runs in a separate process against the same checkout and must
reproduce every dataset and every plot of the window, sample by sample. The
second half calls the library, the command line and the examples without a
window. Truth comes from point scatterers whose field is known exactly.
"""
from probe_kit import Probe, point_targets

p = Probe('scripting')

import contextlib
import inspect
import io
import json
import os
import pathlib
import re
import struct
import subprocess
import sys

import numpy as np

from GRIM_Backend.datasets.grid import RcsGrid

C = 299792458.0
UNITS = {'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'GHz'}
AZ, EL, F = np.arange(-30, 31., 2), np.array([0., 5.]), np.linspace(8, 12, 11)


# --- describing datasets and figures (also used by the replay process) --------
def samples(grid):
    """Coordinates and stored samples of a dataset."""
    return {'azimuths': np.asarray(grid.azimuths, float), 'elevations': np.asarray(grid.elevations, float),
            'frequencies': np.asarray(grid.frequencies, float), 'power': np.array(grid.rcs_power),
            'phase': np.array(grid.rcs_phase)}


def wording(grid):
    return f"{' '.join(map(str, grid.polarizations))} {sorted((grid.units or {}).items())}"


def drawn(figure):
    """Every image and curve of a figure in drawing order with its colours, without the colour bars."""
    from matplotlib.colors import to_rgb
    meshes = {ax: [*ax.images, *(c for c in ax.collections if hasattr(c, 'get_coordinates'))]
              for ax in figure.axes}
    bars = {mesh.colorbar.ax for group in meshes.values() for mesh in group if mesh.colorbar}
    arrays, images, curves, cursors = {}, 0, 0, 0
    for ax in figure.axes:
        if ax in bars:
            continue
        for mesh in meshes[ax]:
            if hasattr(mesh, 'get_coordinates'):
                values, corners = mesh.get_array(), mesh.get_coordinates()
                x, y = corners[0, :, 0], corners[:, 0, 1]
            else:       # ISAR images keep their full grid beside a screen-sized preview
                values = getattr(mesh, 'native_values', mesh.get_array())
                left, right, low, high = getattr(mesh, 'native_extent', mesh.get_extent())
                x, y = np.linspace(left, right, values.shape[1] + 1), np.linspace(low, high, values.shape[0] + 1)
            arrays[f'image {images}'] = np.ma.filled(np.ma.asarray(values, float), np.nan)
            arrays[f'image {images} x'], arrays[f'image {images} y'] = np.asarray(x, float), np.asarray(y, float)
            arrays[f'image {images} colour limits'] = np.array(mesh.get_clim(), float)
            arrays[f'image {images} colours'] = np.array(mesh.get_cmap()([0., .25, .5, .75, 1.]))
            images += 1
        for line in ax.get_lines():
            kind = f'cursor {cursors}' if meshes[ax] else f'curve {curves}'
            cursors, curves = cursors + bool(meshes[ax]), curves + (not meshes[ax])
            arrays[f'{kind} x'] = np.asarray(line.get_xdata(), float)
            arrays[f'{kind} y'] = np.asarray(line.get_ydata(), float)
            if line.get_label() != '_CDF threshold':    # follows the theme of the window
                arrays[f'{kind} colour'] = np.array(to_rgb(line.get_color()))
    return arrays


def legend(figure):
    """Titles, axis labels and curve names of a figure."""
    lines = []
    for ax in figure.axes:
        lines.append(' | '.join(part for part in (ax.get_title(), ax.get_xlabel(), ax.get_ylabel()) if part))
        lines += [f'  {line.get_label()}' for line in ax.get_lines() if not line.get_label().startswith('_')]
    return '\n'.join(line for line in lines if line)


def differing(first, second):
    """Names of the arrays that differ by more than rounding (1e-9 of the largest value)."""
    wrong = []
    for key in sorted(set(first) | set(second)):
        a, b = first.get(key), second.get(key)
        if a is None or b is None or a.shape != b.shape or not np.array_equal(np.isfinite(a), np.isfinite(b)):
            wrong.append(key)
            continue
        if key == 'phase':                          # -pi and +pi are the same phase
            a, b = np.exp(1j * a), np.exp(1j * b)
        known = np.isfinite(a)
        if known.any() and np.max(np.abs(a - b)[known]) > 1e-9 * np.max(np.abs(a[known])):
            wrong.append(key)
    return wrong


REPLAY = '\n\n'.join(['import runpy, sys', 'import numpy as np', *map(inspect.getsource, (samples, drawn, legend)), '''
arrays = {}
for name, item in runpy.run_path(sys.argv[1], run_name='__main__').items():
    if name.startswith('dataset_') and hasattr(item, 'rcs_power'):
        arrays.update({f'{name}|{key}': value for key, value in samples(item).items()})
    if name.startswith('plot_') and hasattr(item, 'axes'):
        arrays.update({f'{name}|{key}': value for key, value in drawn(item).items()})
        arrays[f'{name}|wording'] = np.array(legend(item))
np.savez(sys.argv[2], **arrays)
'''])


# --- input files --------------------------------------------------------------
def field(az, el=EL, f=F, pols=('VV', 'HH')):
    return point_targets(az, el, f, pols)


def grid(az, el, f, values, pols=('VV', 'HH')):
    return RcsGrid(az, el, f, list(pols), rcs=values, units=UNITS)


def point(where, az, el, f_ghz):
    """Exact field of one unit scatterer at a position in metres, shaped (az, el, f)."""
    a, e = np.meshgrid(np.radians(az), np.radians(el), indexing='ij')
    path = np.cos(e) * np.cos(a) * where[0] + np.cos(e) * np.sin(a) * where[1] + np.sin(e) * where[2]
    return np.exp(4j * np.pi * path[..., None] * np.asarray(f_ghz) * 1e9 / C)


def sentri_table():
    """A SENTRi export: polar theta from the top, all four channels in dBsm and degrees."""
    lines = ['freq_MHz,theta_deg,phi_deg,rcs_tt_dBsm,efield_phase_tt_deg,rcs_pt_dBsm,efield_phase_pt_deg,'
             'rcs_tp_dBsm,efield_phase_tp_deg,rcs_pp_dBsm,efield_phase_pp_deg']
    for f, theta, phi, row in sentri_rows():
        cells = [f'{part:.9f}' for sample in row for part in (20 * np.log10(abs(sample)), np.degrees(np.angle(sample)))]
        lines.append(','.join([f'{f * 1e3:.6f}', f'{theta:g}', f'{phi:g}', *cells]))
    return '\n'.join(lines) + '\n'


THETA, PHI, SENTRI_F = np.array([60., 75., 90., 105.]), np.arange(0, 90., 15), F[:2]


def sentri_rows():
    """(frequency, theta, phi, VV HV VH HH) of the same point targets."""
    exact = field(PHI, 90 - THETA, SENTRI_F, ('VV', 'HV', 'VH', 'HH'))
    return [(f, theta, phi, exact[i, j, k]) for k, f in enumerate(SENTRI_F)
            for j, theta in enumerate(THETA) for i, phi in enumerate(PHI)]


TAIL, TURN, HALF, FINE = np.arange(20, 51., 2), np.arange(0, 361., 10), np.arange(0, 181., 15), np.arange(-31, 32.)
SWEEP_AZ, SWEEP_F = np.arange(-8, 8.1, .5), np.linspace(8, 12, 41)
TILT, SPIN, LOW_F = np.array([-10., 0., 10.]), np.arange(-180, 180., 5), np.array([1., 1.5])
WIDE_AZ, WIDE_F, VHF = np.arange(-60, 61.), np.linspace(8, 12, 21), np.array([150., 300., 450.])
CAL_RANGE = .3                                      # metres the calibration target sits beyond the reference plane
RAW = "Ümit's run #1"                               # a file name that a script has to quote and encode


def wedge_field(spot):
    """A point on a turntable: pitched by the tilt about y, then turned by the azimuth about z."""
    turn, tilt = np.meshgrid(np.radians(SPIN), np.radians(TILT), indexing='ij')
    # Direction to the radar (world +x) seen from the tilted body.
    look = [np.cos(turn) * np.cos(tilt), -np.sin(turn), np.cos(turn) * np.sin(tilt)]
    path = sum(axis * position for axis, position in zip(look, spot))
    like = np.exp(4j * np.pi * path[..., None] * LOW_F * 1e9 / C)
    return np.stack([like, like, 0 * like, 0 * like], -1)


SINGLE = 'fine', 'two points', RAW, 'measured'      # stored in single precision, like most measurements


def write_inputs():
    """Small files that stand for a day's measurements."""
    cal = np.exp(-4j * np.pi * F * 1e9 * CAL_RANGE / C)[None, None, :, None] * np.ones((1, 1, 1, 2))
    drift = (1.7 - .4j) * (1 + .05 * F)[None, None, :, None] * np.array([1, 1.2j])
    pair = field(np.arange(0, 361., 15), EL[:1], F[:3])
    two_points = point((0, 0, 0), SWEEP_AZ, EL[:1], SWEEP_F) + .5 * point((-.45, 0, 0), SWEEP_AZ, EL[:1], SWEEP_F)
    grids = {
        'wing': grid(AZ, EL, F, field(AZ)),
        'body': grid(AZ, EL, F, .6 * field(AZ + 4) * np.exp(.5j)),
        'tail': grid(TAIL, EL, F, field(TAIL)),
        'fine': grid(FINE, EL, F, field(FINE)),
        'ring': grid(TURN, EL[:1], F[:3], field(TURN, EL[:1], F[:3])),
        'over the top': grid(HALF, [-10., 10.], F[:3], np.concatenate([pair[:13], pair[12:]], axis=1)),
        'wedge': grid(SPIN, TILT, LOW_F, wedge_field((.02, .015, .01)), ('VV', 'HH', 'HV', 'VH')),
        'two points': grid(SWEEP_AZ, EL[:1], SWEEP_F, two_points[..., None], ('VV',)),
        'wide sweep': grid(WIDE_AZ, EL[:1], WIDE_F, point((.1, .15, 0), WIDE_AZ, EL[:1], WIDE_F)[..., None], ('VV',)),
        RAW: grid(AZ, EL, F, field(AZ) * drift),
        'measured': grid([0.], [0.], F, cal * drift * .8),
        'exact': grid([0.], [0.], F, .8 * np.ones((1, 1, F.size, 2), complex)),
    }
    for name, item in grids.items():
        if name in SINGLE:
            item = grid(item.azimuths, item.elevations, item.frequencies, item.rcs.astype(np.complex64), item.polarizations)
        item.save(str(p.work / f'{name}.grim'))
    (p.work / 'sentri.csv').write_text(sentri_table())
    # An old table that does not say its frequencies are MHz. The suite takes them for GHz and asks.
    (p.work / 'vhf.csv').write_text('azimuth,elevation,frequency,polarization,magnitude_dbsm,phase_deg\n' + ''.join(
        f'{az},0,{f},VV,{20 * np.log10(abs(value)):.9f},{np.degrees(np.angle(value)):.9f}\n'
        for az, row in zip(AZ, field(AZ, [0.], VHF / 1e3, ('VV',))[:, 0, :, 0]) for f, value in zip(VHF, row)))
    return [f'{name}.grim' for name in grids] + ['sentri.csv']


# --- driving the window -------------------------------------------------------
def set_widget(widget, value):
    """Set a combo box by its data or text, a check box, or a number."""
    if hasattr(widget, 'setCurrentIndex'):
        index = max(widget.findData(value), widget.findText(str(value)))
        if index < 0:
            raise LookupError(f'{value} is not offered')
        widget.setCurrentIndex(index)
    elif hasattr(widget, 'setChecked'):
        widget.setChecked(value)
    else:
        widget.setValue(value)


def fill(**settings):
    """Answer a dialog: set these widgets, then press the button that accepts."""
    from PySide6.QtWidgets import QDialogButtonBox

    def answer(dialog):
        for name, value in settings.items():
            set_widget(getattr(dialog, name), value)
        box = dialog.findChild(QDialogButtonBox)
        next(button for button in box.buttons() if box.buttonRole(button) == QDialogButtonBox.AcceptRole).click()
        return dialog.result()
    return answer


class Bench:
    """The window, with datasets addressed by a label of the probe."""

    def __init__(self):
        from GRIM_Backend.ui.dataset_actions import DATASET_ID_ROLE
        self.window, self.role = p.window(), DATASET_ID_ROLE
        self.table, self.ids, self.plots, self.steps = self.window.table, {}, {}, {}
        # Each recordable operation announces the recipe steps it consists of. Keep a copy of them.
        recorder = self.window.python_recorder
        announce = recorder.action_listener

        def listen(outputs, sources, steps, label):
            self.steps.update({output.dataset_id: (sources, steps) for output in outputs})
            announce(outputs, sources, steps, label)
        recorder.action_listener = listen

    def idle(self):
        w = self.window
        return not (w._background_job_active() or getattr(w, '_isar_busy', False)
                    or getattr(w, '_ordinary_plot_pending', False))

    def click(self, button):
        """Press a button once it is enabled (some are refreshed by a timer) and wait for its work."""
        p.pump(button.isEnabled, 10, f'the button "{button.text()}" to be enabled')
        button.click()
        p.pump(self.idle, what=button.text())

    def row(self, label):
        for row in range(self.table.rowCount()):
            if self.table.item(row, 0).data(self.role) == self.ids[label]:
                return row
        raise LookupError(f'{label} is not in the dataset table')

    def dataset(self, label):
        from PySide6.QtCore import Qt
        return self.table.item(self.row(label), 0).data(Qt.UserRole)

    def name(self, label):
        return self.table.item(self.row(label), 0).text()

    def adopt(self, labels, first):
        for row, label in enumerate(labels, first):
            self.ids[label] = self.table.item(row, 0).data(self.role)

    def load(self, names, start=None):
        """Drop files on the window, or start another way of loading, and name the new rows."""
        before = self.table.rowCount()
        if start:
            start()
        else:
            self.window._handle_files_dropped([str(p.work / name) for name in names])
        p.pump(lambda: self.table.rowCount() == before + len(names) and self.idle(), what='loading')
        self.adopt([name.rsplit('.', 1)[0] for name in names], before)

    def select(self, *labels):
        """Click the rows in this order, with Ctrl held after the first."""
        from PySide6.QtCore import Qt
        from PySide6.QtTest import QTest
        self.table.clearSelection()
        for index, label in enumerate(labels):
            item = self.table.item(self.row(label), 0)
            self.table.scrollToItem(item)
            QTest.mouseClick(self.table.viewport(), Qt.LeftButton, Qt.ControlModifier if index else Qt.NoModifier,
                             self.table.visualItemRect(item).center())
        p.pump()
        if self.window._dataset_selection_order != [self.row(label) for label in labels]:
            raise RuntimeError(f'clicking {labels} selected rows {self.window._dataset_selection_order}')

    def choose(self, pol=None, az=None, el=None, f=None):
        """Select coordinate values in the parameter lists; polarization filters the others."""
        w = self.window
        for values, view in ((pol, w.list_pol), (az, w.list_az), (el, w.list_elev), (f, w.list_freq)):
            if values is None:
                continue
            shown = list(view.coordinate_values())
            wanted = [values] if np.ndim(values) == 0 else list(values)
            view.select_rows([row for row, value in enumerate(shown) if any(
                value == want if isinstance(want, str) else abs(float(value) - want) < 1e-6 for want in wanted)],
                clear=True)
            p.pump()
            if len(view.selected_values()) != len(wanted):
                raise LookupError(f'{wanted} are not all in the list {shown}')

    def draw(self, label, mode, *labels, page='plotting', choose=None):
        """Plot datasets with the toolbar button and keep what the window shows."""
        w = self.window
        w._activate_plot_tab(page)
        if labels:
            self.select(*labels)
        self.choose(**(choose or {}))
        control = w._plot_controls_by_tab[page].get(mode)
        if control is not None:
            self.click(control)
        else:       # drawn from a menu or another page
            getattr(w, f'_plot_{mode}')()
            w._on_explicit_plot_clicked(mode)
            p.pump(self.idle, what=f'{mode} plot')
        return self.keep(label)

    def keep(self, label):
        """Record the figure on screen and the name it has in the recorded script, if any."""
        w = self.window
        shown = drawn(w.plot_figure)
        self.plots[label] = shown, w.python_recorder._current_plot_var
        for key, array in shown.items():
            step = 1 + max(array.shape) // 400 if array.ndim > 1 else 1
            p.value(f'plot/{label}/{key}', array[::step, ::step] if array.ndim > 1 else array)
        p.text(f'plot/{label}/wording', legend(w.plot_figure))
        p.text(f'plot/{label}/status', re.sub(r' in [\d.]+s', '', w.status.currentMessage()))
        return shown

    def set(self, page='plotting', **settings):
        """Change plot settings the way a user would: {widget: value}."""
        w = self.window
        w._activate_plot_tab(page)
        for name, value in settings.items():
            owner = next(place for place in (w, w.analysis_controls, w.image_analysis_controls, w.delta_map_controls)
                         if hasattr(place, name))
            set_widget(getattr(owner, name), value)
        p.pump(self.idle, what='plot settings')

    def press(self, role, on, page='plotting'):
        """Switch a toggle of the plot toolbar."""
        control = self.window._plot_controls_by_tab[page][role]
        if not control.isEnabled():
            raise RuntimeError(f'the {role} button is disabled')
        control.setChecked(on)
        p.pump(self.idle, what=role)

    def click_image(self, x, y):
        """Click a point of the first image on screen."""
        from matplotlib.backend_bases import MouseEvent
        w = self.window
        w.plot_canvas.draw()
        px, py = w.plot_figure.axes[0].transData.transform((x, y))
        w.plot_canvas.callbacks.process('button_press_event', MouseEvent('button_press_event', w.plot_canvas, px, py, 1))
        p.pump(self.idle)

    def operate(self, results, button, *labels, choose=None, dialog=None, inputs=()):
        """Select datasets, press an operation button, and name what it creates."""
        results = [results] if isinstance(results, str) else list(results)
        self.select(*labels)
        self.choose(**(choose or {}))
        p.on_dialog.update(dialog or {})
        p.inputs.extend(inputs)
        before = self.table.rowCount()
        self.click(getattr(self.window, button))
        said = self.window.status.currentMessage()
        if self.table.rowCount() != before + len(results):
            raise RuntimeError(f'{button} created {self.table.rowCount() - before} dataset(s). {said}')
        self.adopt(results, before)
        for label in results:
            for key, array in samples(self.dataset(label)).items():
                p.value(f'dataset/{label}/{key}', array)
            p.text(f'dataset/{label}/polarizations and units', wording(self.dataset(label)))
        p.text(f'dataset/{results[0]}/status', said)
        return self.dataset(results[0])


def agree(label, actual, expected, tolerance=2e-6):
    """Check an array against its closed form, relative to the largest expected magnitude."""
    actual, expected = np.asarray(actual), np.asarray(expected)
    if actual.shape != expected.shape:
        return p.check(label, False, f'shape {actual.shape} instead of {expected.shape}')
    known = np.isfinite(expected)
    error = np.max(np.abs(actual - expected)[known]) / (np.max(np.abs(expected[known])) or 1)
    p.check(label, error < tolerance and np.array_equal(np.isfinite(actual), known), f'largest error {error:.1e}')


def is_field(made, expected, az=AZ, el=EL, f=F, name='', tolerance=2e-6):
    """Check a dataset's axes and complex samples."""
    for axis, values, exact in (('azimuth', made.azimuths, az), ('elevation', made.elevations, el),
                                ('frequency', made.frequencies, f)):
        agree(f'{name}: {axis} axis', values, exact, 1e-9)
    agree(f'{name}: complex field', np.sqrt(np.asarray(made.rcs_power, float)) * np.exp(1j * np.asarray(made.rcs_phase, float)),
          expected, tolerance)


def is_power(made, expected, name, tolerance=2e-6):
    """Check a dataset that keeps power only."""
    agree(f'{name}: linear power', made.rcs_power, expected, tolerance)
    p.check(f'{name}: phase is unknown', np.isnan(made.rcs_phase).all())


def refusal(call, *args, **named):
    """What a call that has to fail says."""
    try:
        call(*args, **named)
    except Exception as error:
        return f'{type(error).__name__}: {error}'
    return 'accepted'


def messages(group, answers):
    """Record messages one by one, so that a comparison shows each change."""
    for name, answer in answers.items():
        p.text(f'{group}/{name}', answer)


def outcome(call, *args):
    """(exit code or exception, standard output, last line of the error output) of a program's entry point."""
    output, errors = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
        try:
            code = call(*args)
        except SystemExit as leaving:
            code = leaving.code
        except Exception as error:
            code = f'raises {type(error).__name__}: {error}'
    return code, output.getvalue(), errors.getvalue().strip().rsplit('\n', 1)[-1]


def program(file, *args, **environment):
    """Run a file of the checkout or the work folder as its own process."""
    run = subprocess.run([sys.executable, str(file), *map(str, args)], cwd=p.work, capture_output=True, text=True,
                         timeout=120, env={**os.environ, **environment})
    return run.returncode, run.stdout, run.stderr


with p.step('open window'):
    names = write_inputs()
    bench = Bench()
    bench.load(names)
    for name in ('wing', 'sentri'):
        for key, array in samples(bench.dataset(name)).items():
            p.value(f'loaded/{name}/{key}', array)
    p.text('loaded/status', bench.window.status.currentMessage())
    p.on_dialog['FrequencyUnitDialog'] = fill(unit_box='MHz')
    bench.load(['vhf.csv'])
    is_field(bench.dataset('vhf'), field(AZ, [0.], VHF / 1e3, ('VV',)), AZ, [0.], VHF, 'table in MHz')
    p.text('loaded/table without a frequency unit', [bench.window.status.currentMessage(), wording(bench.dataset('vhf'))])

    def some_azimuths(dialog):
        enabled, low, high = dialog.ranges['azimuth']
        enabled.setChecked(True)
        low.setText('-10')
        high.setText('10')
        dialog.polarizations.setText('HH')
        return fill()(dialog)

    p.on_dialog['NativeRegionDialog'] = some_azimuths
    p.files.append(p.work / 'wing.grim')
    bench.load(['region.grim'], start=bench.window._load_native_region)
    is_field(bench.dataset('region'), field(AZ, pols=('HH',))[10:21], AZ[10:21], name='loaded region')
    backend = p.tree / 'GRIM_Backend'
    needed_to_start = {pathlib.Path(module.__file__).relative_to(backend).as_posix() for name, module in sys.modules.items()
                       if name.startswith('GRIM_Backend.') and getattr(module, '__file__', None)}

wing, body = field(AZ), .6 * field(AZ + 4) * np.exp(.5j)

with p.step('arithmetic'):
    is_field(bench.operate('sum', 'btn_coherent_add', 'wing', 'body'), wing + body, name='sum')
    is_field(bench.operate('difference', 'btn_coherent_sub', 'wing', 'body'), wing - body, name='difference')
    is_field(bench.operate('ratio', 'btn_coherent_div', 'wing', 'body'), wing / body, name='ratio')
    powers = abs(wing) ** 2, abs(body) ** 2
    is_power(bench.operate('power sum', 'btn_incoherent_add', 'wing', 'body'), powers[0] + powers[1], 'power sum')
    is_power(bench.operate('power difference', 'btn_incoherent_sub', 'power sum', 'body'), powers[0], 'power difference')
    is_power(bench.operate('level difference', 'btn_dbdiff', 'wing', 'body'), powers[0] / powers[1], 'level difference')

with p.step('sampling'):
    def crop_ranges(dialog):
        for axis, limits in {'azimuth': (-20, 20, 2), 'elevation': (0, 0, 1), 'frequency': (9, 11, 1)}.items():
            for widget, value in zip(dialog._range_controls[axis][1:], limits):
                widget.setValue(value)
        return fill(_rb_ranges=True)(dialog)

    made = bench.operate('cropped', 'btn_slice', 'wing', dialog={'CropDialog': crop_ranges})
    is_field(made, field(AZ[5:26:2], EL[:1], F[3:8]), AZ[5:26:2], EL[:1], F[3:8], 'cropped')
    made = bench.operate('picked', 'btn_slice', 'wing', choose=dict(pol='HH', az=[-10, 0, 10], el=5, f=[8.4, 12]),
                         dialog={'CropDialog': fill(_rb_selected=True)})
    is_field(made, field([-10, 0, 10], [5.], [8.4, 12], ('HH',)), [-10, 0, 10], [5.], [8.4, 12], 'picked')
    made = bench.operate('regridded', 'btn_interpolate', 'wing', dialog={'RegridDialog': fill(
        _axis='frequency', _spin_start=8, _spin_stop=12, _spin_step=.2)})
    between = np.empty((AZ.size, 2, 21, 2), complex)
    between[:, :, ::2], between[:, :, 1::2] = wing, (wing[:, :, 1:] + wing[:, :, :-1]) / 2
    is_field(made, between, f=np.linspace(8, 12, 21), name='regridded')
    made = bench.operate('decimated', 'btn_decimate', 'wing', dialog={'DecimateDialog': fill(
        _axis='frequency', _factor=3, _mode='coherent', _partial='drop')})
    is_field(made, wing[:, :, :9].reshape(AZ.size, 2, 3, 3, 2).mean(3), f=F[1:9:3], name='decimated')
    made = bench.operate('aligned', 'btn_align', 'wing', 'fine', dialog={'AlignDialog': fill(_radio_interp=True)})
    is_field(made, wing, name='aligned')

with p.step('statistics'):
    made = bench.operate('mean over azimuth', 'btn_stats', 'wing', dialog={'StatisticsDialog': fill(
        combo_stat='mean', chk_az=True, chk_el=False, chk_freq=False, chk_broadcast=False)})
    is_power(made, powers[0].mean(0, keepdims=True), 'mean over azimuth')
    made = bench.operate('quartile per frequency', 'btn_stats', 'wing', dialog={'StatisticsDialog': fill(
        combo_stat='percentile', spin_pct=25, chk_interpolate=True, chk_az=True, chk_el=True, chk_freq=False,
        chk_broadcast=True)})
    is_power(made, np.broadcast_to(np.percentile(powers[0], 25, axis=(0, 1), keepdims=True), wing.shape),
             'quartile per frequency')

    def one_band(dialog):
        dialog.azimuth_bands.add_band(-20, 10)
        return fill(spin_pct=90, chk_interpolate=False)(dialog)

    made = bench.operate('band percentile', 'btn_percentile', 'wing', dialog={'PercentileDialog': one_band})
    inside = powers[0][5:21]
    is_power(made, np.broadcast_to(np.percentile(inside, 90, axis=0, method='inverted_cdf', keepdims=True),
                                   inside.shape), 'band percentile')
    made = bench.operate('medianized', 'btn_medianize', 'ring', dialog={'MedianizeDialog': fill(
        _spin_window=40, _spin_slide=20)})
    around = abs(field(np.arange(0, 360., 10), EL[:1], F[:3])) ** 2       # 0 and 360 are one direction
    is_power(made, np.array([np.median(around[np.arange(at - 2, at + 3) % 36], axis=0) for at in range(0, 36, 2)]),
             'medianized')

with p.step('combining'):
    made = bench.operate('joined', 'btn_join', 'wing', 'tail', dialog={'JoinDialog': fill(_policy='error')})
    is_field(made, field(np.arange(-30, 51., 2)), az=np.arange(-30, 51., 2), name='joined')
    made = bench.operate(['wing overlap', 'tail overlap'], 'btn_overlap', 'wing', 'tail')
    # The common polarizations come back in alphabetical order.
    is_field(made, field(TAIL[:6], pols=made.polarizations), az=TAIL[:6], name='overlap')

    louder = bench.operate('louder tail', 'btn_offset', 'tail', inputs=[3.])
    made = bench.operate('averaged overlap', 'btn_join', 'wing', 'louder tail', dialog={'JoinDialog': fill(_policy='power-mean')})
    gain, both = 10 ** .3, abs(field(np.arange(-30, 51., 2))) ** 2
    both[25:31] *= (1 + gain) / 2
    both[31:] *= gain
    agree('averaged overlap: linear power', made.rcs_power, both)
    p.check('averaged overlap: phase is unknown only where two sources were averaged',
            np.array_equal(np.isnan(made.rcs_phase).all(axis=(1, 2, 3)), (np.arange(41) >= 25) & (np.arange(41) < 31)))

with p.step('coordinates'):
    made = bench.operate('mirrored', 'btn_mirror', 'wing', inputs=[10.])
    is_field(made, wing[::-1], az=20 - AZ[::-1], name='mirrored')
    made = bench.operate('wrapped', 'btn_wrap', 'ring', dialog={'WrapDialog': fill(_wrap_phase=True, _rb_pm180=True)})
    is_field(made, field(np.arange(-180, 180., 10), EL[:1], F[:3]), np.arange(-180, 180., 10), EL[:1], F[:3], 'wrapped')
    made = bench.operate('shifted', 'btn_shift', 'wing', dialog={'ShiftDialog': fill(
        _spin_az=3.0004, _chk_phase=True, _spin_phase=25)})
    is_field(made, wing * np.exp(1j * np.radians(25)), az=AZ + 3.0004, name='shifted')
    made = bench.operate('rounded', 'btn_round', 'shifted', dialog={'RoundDialog': fill(_spin=2)})
    is_field(made, wing * np.exp(1j * np.radians(25)), az=AZ + 3, name='rounded')
    made = bench.operate('swapped', 'btn_swap_el_az', 'wing')
    is_field(made, wing.swapaxes(0, 1), az=EL, el=AZ, name='swapped')
    made = bench.operate('other units', 'btn_axis_units', 'wing', dialog={'AxisUnitsDialog': fill(
        _azimuth='rad', _elevation='rad', _frequency='MHz')})
    is_field(made, wing, np.radians(AZ), np.radians(EL), F * 1e3, 'other units')
    made = bench.operate('full circle', 'btn_el_to_az360', 'over the top')
    circle = np.arange(0, made.azimuths[-1] + 1, 15)
    is_field(made, field(circle, EL[:1], F[:3]), circle, made.elevations, F[:3], 'full circle')
    p.value('dataset/full circle/elevation', made.elevations)
    made = bench.operate('signed elevation', 'btn_sentri_elevation', 'sentri')
    is_field(made, field(PHI, np.sort(90 - THETA), SENTRI_F, made.polarizations), PHI, np.sort(90 - THETA), SENTRI_F,
             'signed elevation')
    made = bench.operate('conic', 'btn_wedge_to_conic', 'wedge', dialog={'WedgeConicDialog': fill(_chk_cross_zero=False)})
    p.value('dataset/conic/supported samples', np.isfinite(made.rcs_power).sum())
    direct = point((.02, .015, .01), made.azimuths, made.elevations, LOW_F)[..., None] * [1, 1, 0, 0]
    is_field(made, np.where(np.isfinite(made.rcs_power), direct, np.nan), made.azimuths, TILT, LOW_F, 'conic', .02)

    bench.operate('edited', 'btn_duplicate', 'wing')
    bench.select('edited')
    angles = bench.window.list_az.model()
    angles.setData(angles.index(0, 0), '33')        # what typing over the first azimuth does
    p.pump(bench.idle)
    is_field(bench.dataset('edited'), np.roll(wing, -1, axis=0), az=[*AZ[1:], 33], name='edited')
    angles.setData(angles.index(0, 0), '30')
    p.text('dataset/edited/refused', bench.window.status.currentMessage())

with p.step('levels and phase'):
    is_field(bench.operate('offset', 'btn_offset', 'wing', inputs=[-3.5]), wing * 10 ** (-3.5 / 20), name='offset')
    is_field(bench.operate('conjugate', 'btn_flip_phase', 'wing'), wing.conj(), name='conjugate')
    is_field(bench.operate('copy', 'btn_duplicate', 'wing'), wing, name='copy')
    made = bench.operate('width', 'btn_extrusion', 'wing', dialog={'ExtrusionConversionDialog': fill(
        _direction='dbke', _spin=24, _combo='in')})
    is_power(made, powers[0] * (C / (F * 1e9) / (2 * .6096 ** 2))[:, None], 'width') if np.isnan(
        made.rcs_phase).all() else is_field(made, wing * np.sqrt(C / (F * 1e9) / (2 * .6096 ** 2))[:, None], name='width')
    made = bench.operate('moved origin', 'btn_phase_center', 'wing', dialog={'PhaseCenterDialog': lambda dialog: (
        [spin.setValue(value) for spin, value in zip(dialog.spins, (60, 10, 0))], fill(combo_unit='cm')(dialog))[1]})
    is_field(made, wing * point((.6, .1, 0), AZ, EL, F).conj()[..., None], name='moved origin')

    def calibrate(dialog):
        for combo, name in ((dialog.combo_measured, 'measured'), (dialog.combo_exact, 'exact')):
            combo.setCurrentIndex(next(row for row in range(combo.count()) if combo.itemText(row).endswith(name)))
        return fill(spin_offset_in=CAL_RANGE / .0254, chk_broadcast=True)(dialog)

    made = bench.operate('calibrated', 'btn_range_cal', RAW, dialog={'RangeCalibrationDialog': calibrate})
    is_field(made, wing, name='calibrated', tolerance=1e-5)
    gate = dict(spin_start=-30, spin_stop=-5, chk_compensate=False)
    kept = bench.operate('gated', 'btn_time_gate', 'two points', dialog={'TimeGateDialog': fill(**gate)})
    rest = bench.operate('gated away', 'btn_time_gate', 'two points', dialog={'TimeGateDialog': fill(
        **gate, combo_mode='remove')})
    near = .5 * point((-.45, 0, 0), SWEEP_AZ, EL[:1], SWEEP_F)[..., None]
    p.value('dataset/gated/level error in the band centre dB',
            20 * np.log10(np.abs(np.sqrt(kept.rcs_power) * np.exp(1j * kept.rcs_phase) - near)[:, :, 10:31].max() / .5))
    whole = sum(np.sqrt(part.rcs_power) * np.exp(1j * part.rcs_phase) for part in (kept, rest))
    agree('gate: kept and removed parts add up to the original', whole,
          (point((0, 0, 0), SWEEP_AZ, EL[:1], SWEEP_F)[..., None] + near), 1e-5)

def decibels(values):
    return 20 * np.log10(np.abs(values))


with p.step('curves'):
    every = dict(az=AZ, el=0, f=10)
    shown = bench.draw('azimuth', 'azimuth_rect', 'body', 'wing', choose=dict(pol=['VV', 'HH'], **every))
    for index, exact in enumerate((body[..., 0], body[..., 1], wing[..., 0], wing[..., 1])):
        agree(f'azimuth plot: curve {index}', shown[f'curve {index} y'], decibels(exact[:, 0, 5]))
    bench.press('phase', True)
    shown = bench.draw('azimuth phase', 'azimuth_rect', 'wing', choose=dict(pol='VV', **every))
    agree('phase plot', shown['curve 0 y'], np.degrees(np.angle(wing[:, 0, 5, 0])))
    bench.press('phase', False)
    bench.set(combo_plot_scale='linear')
    shown = bench.draw('azimuth linear', 'azimuth_rect', 'wing', choose=dict(pol='VV', **every))
    agree('linear plot', shown['curve 0 y'], abs(wing[:, 0, 5, 0]) ** 2)
    bench.set(combo_plot_scale='dbsm')
    apart = AZ[abs(AZ) >= 10]
    shown = bench.draw('azimuth in two parts', 'azimuth_rect', 'wing', choose=dict(pol='VV', az=apart, el=0, f=10))
    p.check('two selected sectors are not joined by a line', np.isnan(shown['curve 0 y']).sum() == 1)
    shown = bench.draw('polar', 'azimuth_polar', 'ring', choose=dict(pol='VV', az=TURN, el=0, f=8))
    agree('polar plot: angle', shown['curve 0 x'], np.radians(TURN))
    agree('polar plot: level', shown['curve 0 y'], decibels(field(TURN, [0.], [8.])[:, 0, 0, 0]))

with p.step('sweeps'):
    shown = bench.draw('frequency median', 'frequency', 'wing', choose=dict(pol='VV', az=AZ, el=0, f=F))
    agree('median over azimuth', shown['curve 0 y'], 10 * np.log10(np.median(powers[0][:, 0, :, 0], axis=0)))
    bench.set(combo_sweep_aggregation='percentile', spin_sweep_percentile=80, chk_sweep_interpolate=True)
    shown = bench.draw('frequency percentile', 'frequency', 'wing')
    agree('80th percentile over azimuth', shown['curve 0 y'],
          10 * np.log10(np.percentile(powers[0][:, 0, :, 0], 80, axis=0)))
    bench.set(combo_sweep_aggregation='individual')
    shown = bench.draw('frequency single cuts', 'frequency', 'wing', 'body', choose=dict(pol='HH', az=[-10, 20], el=5, f=F))
    agree('single cut', shown['curve 1 y'], decibels(wing[25, 1, :, 1]))
    shown = bench.draw('elevation', 'elevation_sweep', 'swapped', choose=dict(pol='VV', az=5, el=AZ, f=[8, 12]))
    agree('elevation sweep', shown['curve 1 y'], decibels(wing[:, 1, -1, 0]))

with p.step('distributions'):
    def share(levels, weights, at, above):
        """Percentage of the weight at or above (or at or below) each level."""
        inside = [levels >= level - 1e-9 if above else levels <= level + 1e-9 for level in at]
        return np.array([100 * weights[mask].sum() / weights.sum() for mask in inside])

    shown = bench.draw('cdf', 'cdf', 'wing', 'body', choose=dict(pol='VV', az=AZ, el=0, f=F))
    levels = decibels(wing[:, 0, :, 0]).ravel()
    agree('CDF', shown['curve 0 y'][1:-1], share(levels, np.ones(levels.size), shown['curve 0 x'][1:-1], above=False), 1e-9)
    bench.set(combo_cdf='exceedance', combo_cdf_grouping='sector', spin_cdf_sector_width=20, combo_cdf_weighting='azimuth',
              chk_cdf_threshold=True, spin_cdf_threshold=-3)
    shown = bench.draw('exceedance', 'cdf', 'wing')
    # Azimuth weighting integrates over the sector, so its two edge directions count half.
    weights = np.repeat([.5, *np.ones(8), .5], F.size)
    agree('exceedance of the first sector', shown['curve 0 y'][1:-1],
          share(decibels(wing[:10, 0, :, 0]).ravel(), weights, shown['curve 0 x'][1:-1], above=True), 1e-9)

with p.step('images'):
    shown = bench.draw('delta map', 'delta_map', 'wing', 'body', choose=dict(pol='VV', az=AZ, el=0, f=F))
    agree('delta map', shown['image 0'], (decibels(wing[:, 0, :, 0]) - decibels(body[:, 0, :, 0])).T)
    shown = bench.draw('waterfall', 'waterfall', 'wing', choose=dict(pol='VV', az=AZ, el=0, f=F))
    agree('waterfall image', shown['image 0'], decibels(wing[:, 0, :, 0]).T)
    bench.click_image(10.2, 9.1)
    p.files.append(p.work / 'waterfall.png')
    bench.window._export_plot()                     # the script follows the moved cuts at export
    shown = bench.keep('waterfall with moved cuts')
    agree('waterfall cut along azimuth', shown['curve 0 y'], decibels(wing[:, 0, 3, 0]))
    agree('waterfall cut along frequency', shown['curve 1 x'], decibels(wing[20, 0, :, 0]))
    bench.set(combo_aggregation='mean_power', check_vertical=False)
    shown = bench.draw('waterfall mean', 'waterfall', 'wing', choose=dict(pol='HH', az=AZ, el=EL, f=F))
    agree('waterfall of the mean power', shown['image 0'], 10 * np.log10(powers[0][..., 1].mean(1)).T)

with p.step('radar images'):
    def peak(shown, near, reach=3, image='image 0'):
        """Position (cross range, down range) and level of the strongest pixel around a point."""
        x, y = ((edges[1:] + edges[:-1]) / 2 for edges in (shown[f'{image} x'], shown[f'{image} y']))
        part = np.where(np.hypot(x - near[0], (y - near[1])[:, None]) < reach, shown[image], -np.inf)
        row, column = np.unravel_index(np.argmax(part), part.shape)
        return x[column], y[row], part[row, column]

    def is_at(name, found, place, level, tolerance, distance=.15):
        p.value(f'plot/{name}', found)
        p.check(f'{name} is where the scatterer is', np.allclose(found[:2], place, atol=distance), f'{found[:2]}, not {place}')
        p.check(f'{name} has the right level', abs(found[2] - level) < tolerance, f'{found[2]:.2f} dB, not {level:.2f} dB')

    # The radar looks from azimuth 0, along +x: a point at negative x is farther away.
    shown = bench.draw('isar', 'isar_image', 'two points', page='isar', choose=dict(pol='VV', az=SWEEP_AZ, el=0, f=SWEEP_F))
    is_at('isar peak at the origin', peak(shown, (0, 0)), (0, 0), 0, .05)
    is_at('isar peak of the far point', peak(shown, (0, .45 / .0254)), (0, .45 / .0254), decibels(.5), .5)
    shown = bench.draw('composite', 'isar_composite', 'wide sweep', page='isar', choose=dict(pol='VV', az=WIDE_AZ, el=0, f=WIDE_F))
    is_at('composite peak', peak(shown, (-.15 / .0254, -.1 / .0254)), (-.15 / .0254, -.1 / .0254), 0, .1)

    bench.operate('quieter sweep', 'btn_offset', 'wide sweep', inputs=[-6.])
    bench.set('isar', combo_isar_recon='Accurate PFA (Cartesian)', combo_isar_units='m', combo_isar_window='Blackman',
              chk_isar_flip_x=True, combo_colormap='viridis', chk_colorbar_shared=False, spin_plot_zmin=-50, spin_plot_zmax=0)
    shown = bench.draw('two radar images', 'isar_image', 'wide sweep', 'quieter sweep', page='isar',
                       choose=dict(pol='VV', az=np.arange(-10, 11.), el=0, f=WIDE_F))
    for index, level in enumerate((0, -6)):         # cross range is flipped and in metres now
        is_at(f'peak of radar image {index}', peak(shown, (.15, -.1), .08, f'image {index}'), (.15, -.1), level, .5, .005)

with p.step('what is not recorded'):
    every = dict(pol='VV', az=AZ, el=0, f=10)
    bench.draw('comparison', 'compare', 'wing', 'body', choose=every)
    bench.draw('before hold', 'azimuth_rect', 'wing', choose=every)
    bench.press('hold', True)
    shown = bench.draw('held', 'azimuth_rect', 'body')
    for index, exact in enumerate((wing, body)):
        agree(f'held plot: curve {index}', shown[f'curve {index} y'], decibels(exact[:, 0, 5, 0]))
    p.files.append(p.work / 'held.png')
    bench.window._export_plot()
    bench.press('hold', False)
    p.check('a held plot is exported although the script cannot repeat it', (p.work / 'held.png').stat().st_size > 1000)

with p.step('action recipes'):
    actions, recipe_file = bench.window.action_recorder, p.work / 'levels.grim-actions.json'
    bench.select('wing')
    bench.click(bench.window.btn_record_actions)
    bench.click(actions.record)
    bench.operate('recorded offset', 'btn_offset', 'wing', inputs=[2.])
    bench.operate('recorded crop', 'btn_slice', 'recorded offset', dialog={'CropDialog': crop_ranges})
    bench.operate('recorded shift', 'btn_shift', 'recorded crop', dialog={'ShiftDialog': fill(_spin_az=5, _chk_el=True, _spin_el=1)})
    p.text('recipe/button while recording', bench.window.btn_record_actions.text())
    bench.click(bench.window.btn_record_actions)    # stops
    p.files.append(recipe_file)
    bench.click(actions.save)
    p.text('recipe/steps', [actions.steps.item(row).text() for row in range(actions.steps.count())])
    p.text('recipe/file', recipe_file.read_text(encoding='utf-8'))

    def run_recipe(results, *labels):
        """Run the recipe in the dialog on these datasets."""
        bench.select(*labels)
        before = bench.table.rowCount()
        bench.click(actions.run)
        bench.adopt(results, before)
        return f'{actions.message.text()} {actions.report.toPlainText()}'

    p.files.append(recipe_file)
    bench.click(actions.load)
    p.text('recipe/run on two datasets', run_recipe(['recipe on body', 'recipe on raw'], 'body', RAW))
    is_field(bench.dataset('recipe on body'), 10 ** .1 * body[5:26:2, :1, 3:8], AZ[5:26:2] + 5, EL[:1] + 1, F[3:8], 'recipe on body')
    p.text('recipe/run on other axis units', run_recipe([], 'other units'))
    bench.select('wing')
    bench.click(actions.record)
    bench.operate('unrecordable sum', 'btn_coherent_add', 'wing', 'body')
    p.text('recipe/combining while recording', actions.message.text())
    bench.click(actions.keep)
    (p.work / 'broken.json').write_text('{"format": "something else"}')
    p.files.append(p.work / 'broken.json')
    bench.click(actions.load)
    p.text('recipe/loading another file', actions.message.text())
    actions.hide()

with p.step('delta map after a waterfall'):
    # On main this raises a layout error in the window; what happens is recorded, not judged.
    bench.draw('waterfall again', 'waterfall', 'wing', 'body', choose=dict(pol='VV', az=AZ, el=0, f=F))
    known, before = len(p.problems), bench.window.python_recorder.script.count("mode='delta_map'")
    bench.click(bench.window._plot_controls_by_tab['plotting']['delta_map'])
    p.text('delta map after a waterfall/status', bench.window.status.currentMessage())
    p.text('delta map after a waterfall/errors', [problem['error'] for problem in p.problems[known:]])
    p.value('delta map after a waterfall/recorded', bench.window.python_recorder.script.count("mode='delta_map'") - before)
    del p.problems[known:]
    bench.click(bench.window._plot_controls_by_tab['plotting']['clear'])

with p.step('save datasets'):
    bench.select('sum')
    p.files.append(p.work / 'saved sum')
    bench.click(bench.window.btn_dataset_save)
    p.text('save/one file', re.sub(r': (compact|fast).*', '', bench.window.status.currentMessage()))
    (p.work / 'batch').mkdir()
    bench.select('offset', 'conic')
    p.files.append(p.work / 'batch')
    bench.click(bench.window.btn_dataset_save)
    saved = {'sum': p.work / 'saved sum.grim', 'offset': p.work / 'batch' / f'{bench.name("offset")}.grim',
             'conic': p.work / 'batch' / f'{bench.name("conic")}.grim'}
    for label, path in saved.items():
        p.check(f'saved {label} loads back unchanged',
                not differing(samples(RcsGrid.load(str(path))), samples(bench.dataset(label))))
        path.unlink()                               # the replay has to write it again
    (p.work / 'waterfall.png').unlink()

with p.step('Python tab'):
    from PySide6.QtWidgets import QApplication
    window, tabs = bench.window, bench.window.main_tabs

    def title():
        return tabs.tabText(tabs.indexOf(window.tab_python))

    script = window.python_recorder.script
    p.check('the tab shows the recorded script', window.python_script_view.toPlainText() == script)
    bench.click(window.btn_python_copy)
    p.check('Copy puts the script on the clipboard', QApplication.clipboard().text() == script)
    titles = [title()]
    p.files.append(p.work / 'workflow')
    bench.click(window.btn_python_save)
    titles.append(title())
    p.text('Python tab/titles before and after saving', titles)
    p.text('Python tab/status', window.status.currentMessage())
    p.check('Save As writes the script as shown', (p.work / 'workflow.py').read_text(encoding='utf-8') == script)
    # One text per recorded action. The memory limit depends on the machine.
    blocks, counts = re.sub(r"('memory_limit_bytes'): \d+", r'\1: N', script).split('\n\n# '), {}
    for number, block in enumerate(blocks):
        heading = block.split('\n', 1)[0] if number else 'beginning'
        counts[heading] = counts.get(heading, 0) + 1
        p.text(f'script/{heading} ({counts[heading]})', block)
    p.text('script/not recorded', [block for block in blocks if 'not recorded' in block])

with p.step('recipe steps'):
    """Each recordable operation, run as a one-step recipe read back from JSON, repeats what its button did."""
    from GRIM_Backend.scripting import action_recipe
    by_id, reached = {dataset_id: label for label, dataset_id in bench.ids.items()}, set()
    for output, (sources, steps) in bench.steps.items():
        if not steps or len(sources) != 1:
            continue
        # An edited coordinate changes its dataset in place; 'edited' was a copy of 'wing'.
        label = by_id[output]
        source = bench.dataset('wing' if label == 'edited' else by_id[sources[0].dataset_id])
        plain = [action_recipe.validate_step(action_recipe.plain(step)) for step in steps]
        recipe = action_recipe.ActionRecipe('one step', action_recipe.axis_units(source), plain)
        again = action_recipe.ActionRecipe.loads(recipe.dumps()).run(source)
        wrong = differing(samples(bench.dataset(label)), samples(again))
        p.check(f'recipe: {label} is the same', not wrong, f'differs in {wrong}')
        reached.update(step['name'] for step in plain)
    p.text('recipe/actions the window did not use', sorted({*action_recipe.FUNCTIONS, *action_recipe.METHODS} - reached))

    def by_hand(*steps, name='by hand', units=UNITS):
        return action_recipe.ActionRecipe(name, dict(units), [dict(kind=kind, name=action, args=args, kwargs=named)
                                                              for kind, action, args, named in steps])

    halfway = by_hand(('function', 'regrid_axis', ['frequency'], {'values': [8., 9.]})).run(bench.dataset('wing'))
    is_field(halfway, np.stack([wing[:, :, 0], (wing[:, :, 2] + wing[:, :, 3]) / 2], 2), f=[8, 9], name='recipe written by hand')
    offset = 'function', 'offset_db', [1.], {}

    def read_back(*steps, **named):
        """Write a recipe and read it again, which is where its rules are checked."""
        return refusal(action_recipe.ActionRecipe.loads, by_hand(*steps, **named).dumps())

    messages('recipe refused', {
        'unknown action': read_back(('function', 'eval', [], {})),
        'unknown parameter': read_back(('function', 'offset_db', [1.], {'speed': 2})),
        'too many samples': read_back(('function', 'regrid_resolved', ['azimuth'], dict(start=0, step=1, count=10 ** 9))),
        'no step': read_back(), 'no name': read_back(offset, name=' '), 'no units': read_back(offset, units={}),
        'other units': refusal(by_hand(offset).run, bench.dataset('other units')),
        'step that fails': refusal(by_hand(offset, ('function', 'crop_dataset', [], {'azimuth_range': [70., 80.]})).run,
                                   bench.dataset('wing'))})

with p.step('replay'):
    """The saved script runs without a window, in another folder and another process."""
    (p.work / 'replay.py').write_text(REPLAY)
    code, output, errors = program(p.work / 'replay.py', p.work / 'workflow.py', p.work / 'replay.npz')
    if code:
        raise RuntimeError(f'the recorded script failed: {errors[-1500:]}')
    p.text('replay/output', output)
    again = {}
    with np.load(p.work / 'replay.npz') as archive:
        for key in archive.files:
            again.setdefault(key.split('|')[0], {})[key.split('|')[1]] = archive[key]
    recorded = window.python_recorder._dataset_vars     # dataset id -> name in the script
    for label, dataset_id in bench.ids.items():
        wrong = differing(samples(bench.dataset(label)), again.get(recorded.get(dataset_id), {}))
        p.check(f'replay: dataset {label} is the same', not wrong, f'differs in {wrong}')
    for label, (arrays, name) in bench.plots.items():
        if name:
            replayed = again.get(name, {})
            p.text(f'replay/{label}/wording', replayed.pop('wording', 'not drawn'))
            wrong = differing(arrays, replayed)
            p.check(f'replay: plot {label} is the same', not wrong, f'{name} differs in {wrong}')
    p.text('script/plots that are not in it', [label for label, (_, name) in bench.plots.items() if not name])
    for label, path in saved.items():
        p.check(f'replay: saved {label} is written again',
                not differing(samples(RcsGrid.load(str(path))), samples(bench.dataset(label))))
    p.check('replay: the plot is exported again', (p.work / 'waterfall.png').stat().st_size > 1000)
    code, _, errors = program(p.work / 'workflow.py', GRIM_MODULE_DIR=str(p.work))
    p.text('replay/away from GRIM', f'exit {code}: {errors.strip().splitlines()[-1]}')

with p.step('closing and clearing'):
    from PySide6.QtWidgets import QMessageBox
    answers, warning, questions = QMessageBox.StandardButton, QMessageBox.warning, []

    def close_with(answer):
        """Whether the window may close when the user presses this button about the unsaved script."""
        QMessageBox.warning = staticmethod(lambda parent, heading, question, *rest: questions.append(f'{heading}: {question}') or answer)
        return window._confirm_python_script_close()

    bench.operate('one more', 'btn_duplicate', 'wing')
    titles = [title()]
    p.files.append(p.work / 'last')
    p.text('Python tab/may close', {name: close_with(getattr(answers, name)) for name in ('Cancel', 'Discard', 'Save')})
    p.check('closing: Save writes the script', (p.work / 'last.py').read_text(encoding='utf-8') == window.python_recorder.script)
    p.check('closing: a saved script asks no question', close_with(answers.Cancel) and len(questions) == 3)
    p.text('Python tab/question on closing', questions[0])
    QMessageBox.warning = warning

    p.answer_yes = False
    bench.click(window.btn_python_clear)
    p.check('Clear leaves the script after No', 'dataset_1 = ' in window.python_script_view.toPlainText())
    p.answer_yes = True
    bench.click(window.btn_python_clear)
    p.check('Clear empties the script after Yes', 'dataset_1 = ' not in window.python_script_view.toPlainText())
    p.text('Python tab/status after clearing', window.status.currentMessage())
    bench.operate('after clearing', 'btn_offset', 'wing', inputs=[1.])
    bench.operate('after clearing, unsaved input', 'btn_offset', 'ratio', inputs=[1.])
    p.text('Python tab/titles with a new action and after clearing', [*titles, title()])
    p.text('Python tab/script after clearing', window.python_recorder.script.split('    raise\n', 1)[-1])


# --- without a window ---------------------------------------------------------
def stored(name):
    return RcsGrid.load(str(p.work / f'{name}.grim'))


def table(name, header, rows):
    """Write a comma separated file and return its path."""
    (p.work / name).write_text('\n'.join([header, *(','.join(map(str, row)) for row in rows)]) + '\n')
    return str(p.work / name)


with p.step('loading'):
    from GRIM_Backend.scripting import api

    def cells(*units):
        """One row per sample of the wing: elevation, azimuth, GHz, polarization, dBsm, degrees."""
        for (i, j, k, m), value in np.ndenumerate(wing):
            yield EL[j], AZ[i], f'{F[k]:.6g}', ('VV', 'HH')[m], f'{decibels(value):.12g}', f'{np.degrees(np.angle(value)):.12g}', *units

    p.text('loading/supported extensions', {name: api.is_supported_path(f'x{name}') for name in (
        *sorted(api.SUPPORTED_EXTENSIONS), '.GRIM', '.xlsx', '')})
    flat = table('flat.csv', 'elevation,azimuth,frequency,polarization,magnitude,phase,elevation_unit,azimuth_unit,'
                 'frequency_unit,magnitude_unit,phase_unit', cells('deg', 'deg', 'GHz', 'dBsm', 'deg'))
    cst = table('cst.cst_data', 'Elevation(deg),Azimuth(deg),Frequency(GHz),Polarity,Magnitude(dBsm),Phase(deg)', cells())
    for name, made in (('flat CSV', api.load_flat_csv(flat)), ('flat CSV by extension', api.load_dataset(flat)),
                       ('CST table', api.read_CST(cst))):
        is_field(made, field(AZ, pols=made.polarizations), name=name)
    made = api.read_SENTRi(str(p.work / 'sentri.csv'))
    is_field(made, field(PHI, 90 - THETA, SENTRI_F, made.polarizations), PHI, THETA, SENTRI_F, 'SENTRi table')
    made = api.load_dataset(str(p.work / 'wing.grim'), storage='disk', selection={'azimuth': (-10, 10), 'frequency': (9, 10)})
    is_field(made, wing[10:21, :, 3:6], AZ[10:21], f=F[3:6], name='selection before loading')

    # The same samples in three files, one of them in a subfolder, beside a file that is no dataset.
    parts = p.work / 'parts'
    (parts / 'later').mkdir(parents=True)
    for name, rows in (('run 1', slice(0, 10)), ('run 2', slice(10, 20)), ('later/run 3', slice(20, 31))):
        grid(AZ[rows], EL, F, wing[rows]).save(str(parts / f'{name}.grim'))
    (parts / 'notes.txt').write_text('no numbers here')
    is_field(api.load_folder(str(parts), pattern='run*'), wing[:20], AZ[:20], name='folder')
    is_field(api.load_folder(str(parts), pattern='run*', recursive=True, storage='disk'), wing, name='folder tree')
    messages('loading refused', {
        'missing file': refusal(api.load_dataset, str(p.work / 'nothing.grim')),
        'selection from a table': refusal(api.load_dataset, flat, selection={'azimuth': (0, 1)}),
        'unknown storage': refusal(api.load_dataset, flat, storage='tape'),
        'not a dataset': refusal(api.load_dataset, table('notes.csv', 'a,b', [(1, 2)])),
        'small budget': refusal(api.load_dataset, str(p.work / 'wing.grim'), max_output_bytes=1000),
        'folder without a match': refusal(api.load_folder, str(parts), pattern='*.csv'),
        'folder with another file': refusal(api.load_folder, str(parts))})

with p.step('combining without a window'):
    first, second, louder = stored('wing'), stored('body'), grid(TAIL, EL, F, 2 * field(TAIL))
    whole = np.arange(-30, 51., 2)                  # wing and tail together

    def overlapped(factor):
        """The wing, then the tail at twice its field, with this factor where they overlap."""
        return field(whole) * np.repeat([1, factor, 2], [25, 6, 10])[:, None, None, None]

    is_field(api.combine_datasets([first, second], 'coherent-add'), wing + body, name='coherent-add')
    is_power(api.combine_datasets([first, second], 'incoherent_add'), powers[0] + powers[1], 'incoherent-add')
    for policy, factor in (('priority-first', 1), ('priority-last', 2), ('coherent-mean', 1.5)):
        is_field(api.combine_datasets([first, louder], 'stitch', stitch_policy=policy), overlapped(factor), whole, name=f'stitch {policy}')
    is_field(api.combine_datasets([first, louder], 'join', overlap='last'), overlapped(2), whole, name='join, last wins')
    with api.operation_result_storage(mode='disk', cache_dir=str(p.work)):
        on_disk = first.coherent_add(second)
    is_field(on_disk, wing + body, name='sum kept on disk')
    p.check('sum kept on disk: its samples are in the chosen folder',
            sum(path.stat().st_size for path in p.work.glob('grim-result-*/*')) >= on_disk.rcs_power.nbytes)
    messages('combining refused', {
        'conflicting overlap': refusal(api.combine_datasets, [first, louder], 'join'),
        'unknown operation': refusal(api.combine_datasets, [first, louder], 'average'),
        'nothing': refusal(api.combine_datasets, [], 'join'),
        'other axes': refusal(api.combine_datasets, [first, louder], 'coherent-add'),
        'small budget': refusal(api.combine_datasets, [first, louder], 'stitch', max_output_bytes=1000)})

with p.step('audit'):
    holes, uneven = wing.copy(), [0, 1, 3, 4]
    holes[3, 1, 4, 0] = np.nan
    for name, item in (('complete', first), ('one missing sample', grid(AZ, EL, F, holes)),
                       ('uneven frequencies', grid(AZ, EL, F[uneven], wing[:, :, uneven]))):
        report = api.audit_dataset(item)
        metrics = report['metrics']
        p.text(f'audit/{name}', {'status': report['status'], 'readiness': metrics['readiness'], 'metadata': metrics['metadata'],
                                 **{kind: [entry['code'] for entry in report[kind]] for kind in ('errors', 'warnings', 'info')}})
        p.value(f'audit/{name}', [metrics['grid'][key] for key in (
            'cell_count', 'finite_power_count', 'missing_power_count', 'sparsity_fraction', 'minimum_finite_power', 'maximum_finite_power')])

with p.step('figures without a window'):
    from GRIM_Backend.plotting.registry import PLOT_MODES
    from GRIM_Backend.scripting.workspace import plot_datasets
    pair = [('wing', first), ('body', second)]

    def figure(label, datasets, **options):
        """Draw with every frequency unless told otherwise, and record the picture."""
        made = plot_datasets(datasets, **{**dict(azimuths=AZ, elevations=[0.], frequencies=F, polarization='VV'), **options})
        shown = drawn(made)
        for key, array in shown.items():
            p.value(f'figure/{label}/{key}', array)
        p.text(f'figure/{label}/wording', legend(made))
        return made, shown

    # Datasets in other units are matched physically and drawn in the units of the reference.
    radians = first.convert_axis_units(azimuth='rad', frequency='MHz')
    _, shown = figure('mixed units', [('wing', first), ('same in radians', radians)], mode='azimuth_rect', frequencies=[10.])
    agree('figure: the same data in other units draws the same curve', shown['curve 1 y'], decibels(wing[:, 0, 5, 0]))
    agree('figure: the same data in other units has the same angles', shown['curve 1 x'], AZ)
    made, shown = figure('compass', [('wing', first)], mode='azimuth_polar', frequencies=[10.], polar_zero='E', phase=True)
    p.value('figure/compass/zero and direction', [made.axes[0].get_theta_offset(), made.axes[0].get_theta_direction()])
    agree('figure: polar phase', shown['curve 0 y'], np.degrees(np.angle(wing[:, 0, 5, 0])))
    made, shown = figure('frequency against azimuth', pair, mode='heatmap', polarization=['VV', 'HH'], scale='linear', color_limits=(0, 4),
                         shared_colorbar=False, heatmap_options={
                             'axes': ['frequency', 'azimuth'], 'horizontal_cuts': True, 'cut_position': [9.3, 11]})
    agree('figure: linear waterfall of the second dataset in HH', shown['image 3'], powers[1][:, 0, :, 1])
    agree('figure: its cut at the nearest azimuth', shown['curve 3 y'], powers[1][20, 0, :, 1])
    p.value('figure/frequency against azimuth/colour limits', [mesh.get_clim() for ax in made.axes for mesh in ax.collections if mesh.colorbar])
    _, shown = figure('swapped difference', pair, mode='delta_map', delta_options={'x_axis': 'frequency', 'y_axis': 'azimuth', 'limit': 6})
    agree('figure: delta map over swapped axes', shown['image 0'], decibels(wing[:, 0, :, 0] / body[:, 0, :, 0]))
    made, _ = figure('band CDF', pair, mode='cdf', cdf_options={'grouping': 'band', 'band_count': 2, 'threshold_enabled': True, 'threshold': 0.})
    p.text('figure/band CDF/lookup', made._grim_cdf_lookup_table)

    swept, two_axes = dict(frequencies=F), dict(mode='waterfall', frequencies=F)
    messages('figure refused', {name: refusal(plot_datasets, datasets, **{**dict(
        mode='azimuth_rect', azimuths=AZ, elevations=[0.], frequencies=[10.], polarization='VV'), **options}) for name, datasets, options in (
            ('no dataset', [], {}), ('empty cut', pair, {'elevations': []}), ('missing cut', pair, {'elevations': [2.5]}),
            ('missing polarization', pair, {'polarization': 'HV'}), ('no polarization', pair, {'polarization': []}),
            ('unknown reference', pair, {'reference_index': 2}),
            ('delta map in phase', pair, dict(swept, mode='delta_map', phase=True)),
            ('delta map option', pair, dict(swept, mode='delta_map', delta_options={'colour': 1})),
            ('delta map of one', pair[:1], dict(swept, mode='delta_map')),
            ('CDF of phase', pair, dict(swept, mode='cdf', phase=True)),
            ('waterfall axes', pair, dict(two_axes, heatmap_options={'axes': ['azimuth', 'azimuth']})),
            ('waterfall aggregation', pair, dict(two_axes, heatmap_options={'aggregation': 'mean'})),
            ('waterfall cut', pair, dict(two_axes, heatmap_options={'cut_position': [1]})),
            ('sweep percentile', pair, dict(swept, mode='frequency', sweep_options={'mode': 'percentile', 'percentile': 120})),
            ('two radar images', pair, dict(swept, mode='isar_image')),
            ('colour limits', pair[:1], dict(swept, mode='isar_image', color_limits=(1, 0))))})
    # Every plot of the suite, called without a polarization: a supported one stops there, the others say that no script can draw them.
    messages('figure mode', {f'{mode} ({PLOT_MODES[mode].label})': refusal(
        plot_datasets, pair[:1], mode=mode, azimuths=AZ, elevations=EL, frequencies=F, polarization=[]) for mode in sorted(PLOT_MODES)})

with p.step('saving a batch'):
    from GRIM_Backend.scripting.workspace import save_dataset_batch
    targets = [(first, p.work / 'batch 1.grim'), (second, p.work / 'batch 2.grim')]
    written = save_dataset_batch(targets)
    p.check('a saved batch loads back unchanged', len(written) == 2 and not any(
        differing(samples(RcsGrid.load(str(path))), samples(item)) for path, (item, _) in zip(written, targets)))
    messages('batch refused', {'nothing to save': refusal(save_dataset_batch, []),
                               'one target twice': refusal(save_dataset_batch, [targets[0], (second, targets[0][1])])})

with p.step('radar image functions'):
    from GRIM_Backend.isar.artifact import build_isar_manifest
    angles, hertz = np.radians(SWEEP_AZ), SWEEP_F * 1e9

    # Phase steps of a scatterer at the scene corners, taken directly from the two-way path.
    scene = .4, .5
    corners = np.array([(side * scene[0], end * scene[1]) for side in (1, -1) for end in (1, -1)])
    path = corners @ np.array([np.sin(angles), np.cos(angles)])
    phase = 4 * np.pi / C * path[..., None] * hertz
    plan = api.plan_isar(SWEEP_AZ, hertz, scene_half_extent_m=scene, reconstruction='auto')
    for axis, name in ((1, 'azimuth'), (2, 'frequency')):
        agree(f'image plan: largest phase step along {name}', [plan[f'max_native_{name}_phase_step_rad']], [abs(np.diff(phase, axis=axis)).max()], 1e-9)
    for key, entry in plan.items():
        if isinstance(entry, float):
            p.value(f'image plan/{key}', entry)
    p.text('image plan/choice', {key: plan[key] for key in ('recommended_reconstruction', 'selected_reconstruction', 'warnings')})

    # Image coordinates are cross range = -y and down range = -x of the body.
    spots, sizes = [(.1, .2, 0), (-.3, .05, 0)], np.array([1, .5j])
    every_az, every_f = (axis.ravel() for axis in np.meshgrid(angles, hertz, indexing='ij'))
    operator = api.PolarPointOperator(every_az, every_f, [(-y, -x) for x, y, _ in spots])
    received = operator.forward(sizes)
    agree('point operator: forward is the exact field', received,
          sum(size * point(spot, SWEEP_AZ, [0.], SWEEP_F) for spot, size in zip(spots, sizes)).ravel(), 1e-9)
    trial = np.exp(1j * np.arange(received.size))
    p.check('point operator: adjoint is the conjugate transpose', np.isclose(
        np.vdot(trial, received), np.vdot(operator.adjoint(trial), sizes), rtol=1e-10))

    def form(dataset, **options):
        """One coherent image with its complex pixels."""
        (band,), _ = api.form_isar(dataset, **{'reconstruction': 'accurate', 'retain_complex': True, **options})
        return band

    size = .7 * np.exp(.9j)
    for method, tolerance in (('fast', .5), ('backprojection', .01), ('accurate', .05)):
        axes = form(stored('two points'), reconstruction=method)     # put the scatterer on a pixel of this method's grid
        at = np.argmin(abs(axes['x_range'] - .2)), np.argmin(abs(axes['y_range'] + .3))
        spot = -axes['y_range'][at[1]], -axes['x_range'][at[0]], 0
        single = grid(SWEEP_AZ, EL[:1], SWEEP_F, size * point(spot, SWEEP_AZ, EL[:1], SWEEP_F)[..., None], ('VV',))
        band = form(single, reconstruction=method)
        image = np.asarray(band['complex_image'])
        found = api.physical_coefficients(image, band['x_range'], band['y_range'], band['image_contract'])[at]
        p.value(f'image/{method}/recovered scatterer', found)
        p.value(f'image/{method}/magnitude', np.abs(image)[::4, ::4])
        p.value(f'image/{method}/axes', [band[axis][end] for axis in ('x_range', 'y_range') for end in (0, -1)])
        p.check(f'image/{method}: a scatterer comes back with its amplitude and phase', abs(found - size) < tolerance * abs(size),
                f'{found:.3f} instead of {size:.3f}')

    # A recipe repeats the last image, also from the same data in other units.
    formation = {'dataset': single, 'bands': [range(SWEEP_AZ.size)], 'freq_indices_sorted': range(SWEEP_F.size), 'freq_hz': hertz,
                 'elev_idx': 0, 'elevation_deg': 0., 'pol_idx': 0, 'window_name': 'Hanning', 'recon': 'accurate', 'unit_name': 'm',
                 'flip_x': False, 'flip_y': False}
    api.save_recipe(p.work / 'image.isar.json', api.recipe_from_params(formation))
    recipe = api.load_recipe(p.work / 'image.isar.json')
    p.check('image recipe: file round trip', recipe == api.recipe_from_params(formation))
    p.text('image recipe/options', recipe['options'])
    for name, dataset in (('the same data', single), ('Hz and radians', single.convert_axis_units(azimuth='rad', elevation='rad', frequency='Hz'))):
        agree(f'image recipe: same image from {name}', form(dataset, **api.recipe_arguments(dataset, recipe))['complex_image'], image)
    messages('image recipe refused', {
        'another schema': refusal(api.recipe_arguments, single, {**recipe, 'schema': 'x'}),
        'another option': refusal(api.recipe_arguments, single, {**recipe, 'options': {'speed': 1}}),
        'missing polarization': refusal(api.recipe_arguments, single, {**recipe, 'polarization': 'HV'}),
        'missing samples': refusal(api.recipe_arguments, first, recipe)})

    saved_image = api.save_isar_artifact(p.work / 'image', [band], build_isar_manifest(single, formation, [band], 0.))
    p.text('image file/name', os.path.basename(saved_image))
    manifest, (loaded,) = api.load_isar_artifact(saved_image)
    p.check('image file: round trip', all(np.array_equal(loaded[key], band[key]) for key in ('x_range', 'y_range', 'complex_image')))
    loaded = api.hydrate_band(loaded, manifest)
    p.check('image file: its azimuths are attached again', np.array_equal(loaded['az_values'], SWEEP_AZ))
    double = form(grid(SWEEP_AZ, EL[:1], SWEEP_F, 2 * np.asarray(single.rcs), ('VV',)))
    compared = api.compare_images(build_isar_manifest(single, formation, [double], 0.), double, manifest, loaded)
    bright = compared['b_db'] > -60
    agree('image comparison: twice the field is 6.02 dB', compared['delta_db'][bright], np.full(bright.sum(), decibels(2)), 1e-4)
    p.value('image comparison/statistics', list(compared['statistics'].values()))
    p.text('image comparison/refused', refusal(api.compare_images, manifest, loaded, {
        **manifest, 'formation': {**manifest['formation'], 'window': 'Rectangular'}}, loaded))

with p.step('command line'):
    from GRIM_Backend.scripting import cli
    sys.argv[0], os.environ['COLUMNS'] = 'run_headless.py', '100'     # argparse shows the name and wraps at the width

    def grim(*args):
        """Run the command; @ stands for the work folder."""
        return outcome(cli.main, [str(p.work / arg[1:]) if arg.startswith('@') else arg for arg in args])

    def combined(name, *args):
        """Run a command that has to write a dataset and load the result."""
        code, output, errors = grim(*args, '-o', f'@{name}.grim')
        p.check(f'command {name}: succeeds and prints its file', code == 0 and output.strip() == str(p.work / f'{name}.grim'),
                f'{code} {output} {errors}')
        return stored(name)

    louder.save(str(p.work / 'louder.grim'))
    is_field(combined('join', '--folder', '@parts', '--pattern', 'run*', '--recursive', '--workers', '2'), wing, name='command join')
    is_field(combined('join last', '@wing.grim', '@louder.grim', '--overlap', 'last'), overlapped(2), whole, name='command join last')
    is_field(combined('stitch', '@wing.grim', '@louder.grim', '--operation', 'stitch', '--stitch-policy', 'Coherent_Mean'),
             overlapped(1.5), whole, name='command stitch')
    is_power(combined('incoherent-add', '@wing.grim', '@body.grim', '--operation', 'incoherent-add'), powers[0] + powers[1],
             'command incoherent-add')

    code, output, _ = grim('--audit', '@wing.grim', '@sentri.csv')
    reports = [entry['report'] for entry in json.loads(output)['datasets']]
    p.text('command audit', [code, [(report['status'], [entry['code'] for entry in report['info']]) for report in reports]])
    p.value('command audit/cells', [report['metrics']['grid']['cell_count'] for report in reports])
    grim('--audit', '@wing.grim', '-o', '@report.json')
    p.check('command audit: a file holds the same report', json.loads((p.work / 'report.json').read_text())['datasets'][0]['report'] == reports[0])
    p.text('command help', grim('--help')[1])

    (p.work / 'damaged.grim').write_bytes((p.work / 'wing.grim').read_bytes()[:900])
    overlap = ['@wing.grim', '@louder.grim']
    messages('command refused', {name: '{0!r} | {2}'.format(*grim(*args)) for name, args in {
        'nothing to do': [], 'no output': ['@wing.grim'], 'files and folder': ['@wing.grim', '--folder', '@parts'],
        'missing folder': ['--folder', '@nowhere', '-o', '@x.grim'], 'no match': ['--folder', '@parts', '--pattern', '*.csv', '-o', '@x.grim'],
        'missing file': ['@nothing.grim', '-o', '@x.grim'], 'folder as input': ['@parts', '-o', '@x.grim'],
        'folder as output': ['@wing.grim', '-o', '@parts'], 'missing output folder': ['@wing.grim', '-o', '@nowhere/x.grim'],
        'output is an input': ['@wing.grim', '-o', '@wing.grim'], 'audit over its input': ['--audit', '@wing.grim', '-o', '@wing.grim'],
        'unknown operation': ['@wing.grim', '--operation', 'average', '-o', '@x.grim'],
        'conflicting overlap': [*overlap, '-o', '@x.grim'], 'other axes': [*overlap, '--operation', 'coherent-add', '-o', '@x.grim'],
        'damaged file': ['@damaged.grim', '-o', '@x.grim'], 'not a dataset': ['@parts/notes.txt', '-o', '@x.grim'],
        'over the memory limit': [*overlap, '--operation', 'stitch', '--max-gib', '1e-6', '-o', '@x.grim']}.items()})
    p.check('command: nothing is written after an error', not (p.work / 'x.grim').exists())
    # A limit just above the need lets the same command pass, so the number is really read in GiB.
    is_field(combined('within the memory limit', *overlap, '--operation', 'stitch', '--max-gib', '0.01'), overlapped(1), whole,
             name='command within the memory limit')

    # The real program, once with success and once with an error.
    code, _, errors = program(backend / 'run_headless.py', 'wing.grim', 'body.grim', '--operation', 'coherent-add', '-o', 'by program.grim')
    p.check('run_headless.py succeeds', code == 0 and not errors, f'{code} {errors[-500:]}')
    is_field(stored('by program'), wing + body, name='run_headless.py coherent-add')
    code, _, errors = program(backend / 'run_headless.py', 'wing.grim', 'louder.grim', '-o', 'x.grim')
    p.text('command/conflict as the user sees it', f'exit {code}\n' + '\n'.join(line for line in errors.splitlines() if not line.startswith('  ')))

with p.step('examples'):
    from GRIM_Backend.reports import report as rendering

    def example(name, **settings):
        """Follow an example's header: edit the settings, then start the file."""
        path = backend / 'examples' / name
        source = path.read_text(encoding='utf-8')
        for setting, value in settings.items():
            source, found = re.subn(rf'(?m)^{setting}\b[^=\n]*=.*$', lambda _: f'{setting} = {value!r}', source)
            if found != 1:
                raise LookupError(f'{name} has no setting {setting}')
        space = {'__name__': '__main__', '__file__': str(path), '__package__': None}
        return outcome(exec, compile(source, name, 'exec'), space), space

    study = p.work / 'study'
    study.mkdir()
    first.save(str(study / 'wing.grim'))
    second.save(str(study / 'body.grim'))
    plotted, render = [], rendering.render_plot_png

    def keep_numbers(spec, *args, **named):
        plotted.append(spec)
        return render(spec, *args, **named)

    def sweeps(label, kind, **settings):
        """Run a plot example and return its curves, plot by plot in file order (body, wing)."""
        plotted.clear()
        rendering.render_plot_png = keep_numbers
        result, _ = example(f'plot_folder_{kind}_sweeps.py', INPUT_FOLDER=str(study), OUTPUT_FOLDER=str(p.work / label), DPI=72,
                            FIGURE_WIDTH_INCHES=5., FIGURE_HEIGHT_INCHES=3., **settings)
        rendering.render_plot_png = render
        p.text(f'example/{label}', result)
        for spec in plotted:
            for curve in spec.series:
                p.value(f'example/{label}/{spec.plot_id}/{curve.label}', [curve.x, curve.y])
        # Width and height stand at a fixed place in a PNG file.
        p.text(f'example/{label}/pictures', {path.name: struct.unpack('>II', path.read_bytes()[16:24])
                                             for path in sorted((p.work / label).glob('*.png'))})
        return [curve for spec in plotted for curve in spec.series]

    curves = sweeps('azimuth sweeps', 'azimuth', FREQUENCIES=(8., 10.), ELEVATION=5., POLARIZATIONS=('HH',))
    for index, exact in enumerate((body[:, 1, 0, 1], wing[:, 1, 0, 1], body[:, 1, 5, 1], wing[:, 1, 5, 1])):
        agree(f'azimuth example: curve {index}', curves[index].y, decibels(exact))
    curve, = sweeps('phase in radians', 'azimuth', INPUT_PATTERN='wing*', FREQUENCIES=(12.,), QUANTITY='phase', ANGLE_DISPLAY_UNIT='rad')
    agree('azimuth example: phase', np.exp(1j * np.radians(curve.y)), np.exp(1j * np.angle(wing[:, 0, -1, 0])))
    agree('azimuth example: angles in radians', curve.x, np.radians(AZ))
    curve, _ = sweeps('frequency cut', 'frequency', AZIMUTH=10., FREQUENCY_DISPLAY_UNIT='MHz')
    agree('frequency example: exact cut', curve.y, decibels(body[20, 0, :, 0]))
    agree('frequency example: MHz', curve.x, F * 1e3)
    _, curve = sweeps('frequency band', 'frequency', AZIMUTH_BAND=(-10., 10.), AZIMUTH_PERCENTILE=80., AZIMUTH_INTERPOLATE=True)
    agree('frequency example: percentile over a sector', curve.y, 10 * np.log10(np.percentile(powers[0][10:21, 0, :, 0], 80, axis=0)))

    result, _ = example('join_folder.py', INPUT_FOLDER=str(parts), OUTPUT_FILE=str(p.work / 'joined by example'), FILE_PATTERN='run*',
                        SEARCH_SUBFOLDERS=True, PARALLEL_LOADERS=2)
    p.text('example/join', result)
    is_field(stored('joined by example'), wing, name='join example')

    # Ask for the sample next to (10.7 deg, 4 deg, 9.2 GHz) in radians and MHz.
    question = dict(DATASET_PATH=str(p.work / 'wing.grim'), QUERY_AZIMUTH=float(np.radians(10.7)), QUERY_ELEVATION=float(np.radians(4)),
                    QUERY_ANGLE_UNIT='rad', QUERY_FREQUENCY=9200., QUERY_FREQUENCY_UNIT='MHz', QUERY_POLARIZATION='hh')
    (code, output, _), _ = example('query_dataset.py', NEAREST_MATCH=True, **question)
    p.text('example/query', [code, re.sub(r'\d+\.\d{6,}', '#', output)])
    sample, exact = json.loads(output)['sample'], wing[20, 1, 3, 1]
    answer = [sample[key] for key in ('linear_power', 'field_magnitude', 'display_magnitude_db', 'phase_degrees')]
    p.value('example/query', answer)
    agree('query example: sample', [*answer, sample['complex']['real'], sample['complex']['imag']],
          [abs(exact) ** 2, abs(exact), decibels(exact), np.degrees(np.angle(exact)), exact.real, exact.imag])

    (code, output, _), space = example('simple_data_access.py', FOLDER=str(study), AZIMUTH=10.7, ELEVATION=4., FREQUENCY=9.3, POLARIZATION='hh')
    p.text('example/simple access', [code, re.sub(r'\d+\.\d{6,}', '#', output)])
    both = np.array([powers[1], powers[0]])
    for name, exact in (('point_values', both[:, 20, 1, 3, 1]), ('azimuth_cuts', both[:, :, 1, 3, 1]), ('frequency_cuts', both[:, 20, 1, :, 1])):
        p.value(f'example/simple access/{name}', space[name])
        agree(f'simple access example: {name}', space[name], exact)

    messages('example refused', {name: '{0!r} {2}'.format(*result) for name, (result, _) in {
        'join over an existing file': example('join_folder.py', INPUT_FOLDER=str(parts), OUTPUT_FILE=str(p.work / 'wing.grim')),
        'join of conflicting files': example('join_folder.py', INPUT_FOLDER=str(study), OUTPUT_FILE=str(p.work / 'x.grim')),
        'query between the samples': example('query_dataset.py', **question),
        'plots of an empty folder': example('plot_folder_azimuth_sweeps.py', INPUT_FOLDER=str(study), INPUT_PATTERN='*.csv'),
        'plots with a file that is no dataset': example('plot_folder_frequency_sweeps.py', INPUT_FOLDER=str(parts)),
        'plots of a missing cut': example('plot_folder_frequency_sweeps.py', INPUT_FOLDER=str(study), AZIMUTH=11.),
        'phase over a sector': example('plot_folder_frequency_sweeps.py', INPUT_FOLDER=str(study), AZIMUTH_BAND=(-10., 10.), QUANTITY='phase'),
        'access without a folder': example('simple_data_access.py', FOLDER=str(p.work / 'nowhere'))}.items()})

with p.step('diagnostics'):
    from GRIM_Backend.execution import diagnostics
    code, output, _ = program(backend / 'run_diagnostics.py')
    lines = output.splitlines()
    states = [re.match(r'\[(\w+) *\] \[(\w+)\] ([^:]*)', line).groups() for line in lines if line.startswith('[')]
    p.text('diagnostics/checks', '\n'.join(map(' '.join, states)))
    p.text('diagnostics/verdict', '\n'.join(lines[lines.index('', 3):]))
    p.check('diagnostics: the installation is healthy', code == 0 and 'RESULT: READY' in output and len(states) == 13 and not any(
        state != 'PASS' and scope == 'required' for state, scope, _ in states), output)

    # The lists of required files against the files that exist.
    copy, missing = p.work / 'copy', {}
    for place, listed, unlisted in (
            ('GRIM_Backend', diagnostics.GRIM_STARTUP_FILES, ('examples',)),
            ('tools/GHOST/ghost_backend', (*diagnostics.GHOST_SENTINELS, *diagnostics.GHOST_MODULE_LOCATIONS.values()), ('tests', 'data_tools', 'results')),
            ('tools/FREDDY', diagnostics.FREDDY_SENTINELS, ('tests',))):
        present = {path.relative_to(p.tree / place).as_posix() for path in (p.tree / place).rglob('*.py')}
        p.check(f'diagnostics: every file listed for {place} exists', present.issuperset(listed), sorted(set(listed) - present))
        p.text(f'diagnostics/{place} files that no list names', sorted(name for name in present.difference(listed) if name.split('/')[0] not in unlisted))
        for name in set(listed):
            (copy / place / name).parent.mkdir(parents=True, exist_ok=True)
            (copy / place / name).touch()
        missing[place] = sorted(listed)[len(listed) // 2]
        (copy / place / missing[place]).unlink()
    p.text('diagnostics/modules the open window uses that the list does not name', sorted(needed_to_start.difference(diagnostics.GRIM_STARTUP_FILES)))

    # A copy that lacks one listed file of each part must be refused, and the report must name the file.
    results = {result.key: result for result in diagnostics.collect_diagnostics(copy, module_directory=copy / 'GRIM_Backend', environ={})}
    for key, name in zip(('grim_source', 'ghost_workspace', 'freddy_workspace'), missing.values()):
        p.check(f'diagnostics: {key} names a missing file', results[key].status == 'FAIL' and f'Missing: {name}' in results[key].details,
                results[key].details)
    p.value('diagnostics/exit code for the damaged copy', diagnostics.startup_exit_code(results.values()))

p.finish()
