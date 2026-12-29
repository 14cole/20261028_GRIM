"""Plotting tab: every plot type except the ISAR images, the statistics behind them, and Plot Manipulation.

Eight small datasets with known fields are loaded into the real main window.
Each plot is made with the window's own buttons and settings, and what reached
the Matplotlib figure is recorded. Truth is computed here from the same fields.

A result that is wrong on main today is recorded as it is, so that a repair
shows up as a change. Checks are kept for results that must never change.
"""
from probe_kit import Probe, point_targets
import csv
import json
import re
import time
import numpy as np

p = Probe('plotting')

C = .299792458                                      # meters times GHz
AZ, EL, F = np.arange(0., 361., 4.), np.array([-5., 0., 10.]), np.linspace(8., 12., 81)
POLS = ['VV', 'HH', 'HV', 'VH']
AZ5, F9 = np.arange(0., 360., 5.), np.linspace(8., 12., 9)
SIGNED_AZ, F17 = np.arange(-180., 180., 5.), np.linspace(8., 12., 17)
POINT_AZ, POINT_F = np.arange(-60., 61., 2.), np.linspace(8., 12., 161)
FINE_AZ, FINE_F = np.arange(0., 360.), np.linspace(8., 12., 321)

# The exact fields. SCALED is TARGETS with a known loss and a known phase lead.
TARGETS = point_targets(AZ, EL, F, POLS)
LOSS = .5 * (1 + .3 * np.cos(np.radians(AZ)))[:, None] * F / 10
LEAD = 30 + 20 * np.sin(np.radians(AZ))             # degrees
SCALED = TARGETS[..., :2] * (LOSS * np.exp(1j * np.radians(LEAD))[:, None])[:, None, :, None]
SIGNED = 2 * point_targets(SIGNED_AZ, [0., 10.], F17, ['HH', 'VV'])
HOLES = point_targets(AZ5, [0.], F9, ['VV', 'HH'])
HOLES[:, :, 2, 0] = np.nan                          # 9 GHz was never measured in VV
HOLES[10:14, 0, :, 0] = np.nan                      # nor 50 to 65 deg
HOLES[20, 0, 4, 0] = 0                              # an exact null at 100 deg, 10 GHz
POINT_PATH = .3 * np.cos(np.radians(POINT_AZ)) - .2 * np.sin(np.radians(POINT_AZ))
POINT = (.5 * np.exp(4j * np.pi * POINT_F / C * POINT_PATH[:, None]))[:, None, :, None]
FINE = point_targets(FINE_AZ, [0.], FINE_F, ['VV'])  # 115,560 samples
WIDTH = point_targets(AZ5, [0.], F9, ['VV'])        # read as a 2-D scattering width in meters
WAVENUMBER = 2 * np.pi * F9 / C                     # dBke is 10 log10(k times the width)
VV, HH = 0, 1
F10, EL0 = 40, 1                                    # rows of 10 GHz and of 0 deg elevation
CLEAR = slice(5, 41)                                # 20 to 160 deg, away from the 0/360 seam


def db(power):
    with np.errstate(divide='ignore'):
        return 10 * np.log10(power)


def power(field):
    return np.abs(field) ** 2


# --- driving the window ---------------------------------------------------------------------------
def save(name, *axes, units=None, **data):
    """Write one dataset file and return its path."""
    grid = RcsGrid(*axes, units={'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'GHz', **(units or {})}, **data)
    path = p.work / f'{name}.grim'
    grid.save(str(path))
    return str(path)


def row_of(name):
    """The table index of a dataset."""
    names = [w.table.item(row, 0).text() for row in range(w.table.rowCount())]
    return w.table.model().index(names.index(name), 0)


def select(*names):
    """Select datasets in the table in this order. The last one becomes the active dataset."""
    w.table.clearSelection()
    flags = QItemSelectionModel.SelectionFlag
    for name in names:
        w.table.selectionModel().setCurrentIndex(row_of(name), flags.Select | flags.Rows)
    p.pump()


def choose(**wanted):
    """Select values in the parameter lists: pol, f, el, az, in the units the lists show."""
    lists = {'pol': w.list_pol, 'f': w.list_freq, 'el': w.list_elev, 'az': w.list_az}
    for name, values in wanted.items():
        shown, values = lists[name].coordinate_values(), np.atleast_1d(values)
        match = [str(v) in values if name == 'pol' else np.isclose(float(v), values, atol=1e-6).any() for v in shown]
        lists[name].select_rows(list(np.flatnonzero(match)), clear=True)
    p.pump()


def drawn():
    """Wait for a plot that is being prepared in the background."""
    p.pump(lambda: not getattr(w, '_ordinary_plot_pending', False), what='the plot')


def press(role, page='plotting'):
    """Click a button of the Plots, ISAR or Plot Manipulation page."""
    w._plot_controls_by_tab[page][role].click()
    drawn()


def switch(role, on):
    """Turn Hold, Phase, PbP or another toggle on or off."""
    if w._plot_controls_by_tab['plotting'][role].isChecked() != on:
        press(role)


def settings():
    """The sweep, CDF, sector and range settings of the Plotting tab."""
    return w._plot_contexts['plotting'].analysis_controls


def setup(*names, **values):
    """Start a step from a known state: toggles off, dB scale, these datasets and values."""
    for role in ('hold', 'phase', 'pbp'):
        switch(role, False)
    pick(w.combo_plot_scale, 'dbsm')
    select(*names)
    choose(**values)


def pick(combo, key):
    """Choose a combo entry by its data or by its text."""
    index = max(combo.findData(key), combo.findText(str(key)))
    if index < 0:
        raise LookupError(f'{key} is not among the choices')
    combo.setCurrentIndex(index)
    drawn()


def errors_of(action):
    """Do something that fails on main today. The error becomes a recorded text, not a problem."""
    before = len(p.problems)
    action()
    errors = [found['error'] for found in p.problems[before:]]
    del p.problems[before:]
    return '; '.join(errors) or 'no error'


def mouse(kind, x, y, ax=None, **more):
    """Send a mouse event at a data position of the plot."""
    px, py = (ax or w.plot_ax).transData.transform((x, y))
    w.plot_canvas.callbacks.process(kind, MouseEvent(kind, w.plot_canvas, px, py, **more))


def view():
    """The x and y limits on screen."""
    return [w.plot_ax.get_xlim(), w.plot_ax.get_ylim()]


def drag(start, end, steps=1):
    """Drag the left mouse button between two data positions."""
    first, last = w.plot_ax.transData.transform([start, end])
    moves = [('motion_notify_event', *(first + (last - first) * k / steps), None) for k in range(1, steps + 1)]
    for kind, x, y, held in (('button_press_event', *first, MouseButton.LEFT), *moves,
                             ('button_release_event', *last, MouseButton.LEFT)):
        w.plot_canvas.callbacks.process(kind, MouseEvent(kind, w.plot_canvas, x, y, button=held))
    p.pump()


def hover(x, y):
    """Rest the pointer at a data position and return the readout."""
    w.hover_readout.setText('')
    mouse('motion_notify_event', x, y)
    p.pump(lambda: w.hover_readout.text(), what='the hover readout')
    return w.hover_readout.text()


# --- recording ------------------------------------------------------------------------------------
def curves(ax=None):
    """The x and y of every curve that has data on one set of axes."""
    return [(np.asarray(line.get_xdata(), float), np.asarray(line.get_ydata(), float))
            for line in (ax or w.plot_ax).lines]


def image(ax=None):
    """The cell values of the image on one set of axes, rows from bottom to top."""
    ax = ax or w.plot_ax
    shown = [a for a in (*ax.images, *ax.collections) if isinstance(a, (AxesImage, QuadMesh))][0]
    return np.ma.filled(np.ma.asarray(shown.get_array(), float), np.nan), shown


def record(name, thin=1):
    """Record everything the figure shows, under one name."""
    if w.plot_figure.stale:                         # painting failed or has not happened yet
        w.plot_canvas.draw()
    p.text(f'{name}: status', w.status.currentMessage())
    bars = [bar.ax for bar in w.plot_colorbars or []]
    panels = [ax for ax in w.plot_figure.axes if ax not in bars]
    for ax in bars:
        p.text(f'{name}: color bar {bars.index(ax) + 1}', ax.get_ylabel() or ax.get_xlabel())
    for number, ax in enumerate(panels, 1):
        part = name if len(panels) == 1 else f'{name}, panel {number}'
        legend = ax.get_legend()
        p.text(f'{part}: title, x, y, legend', '\n'.join([ax.get_title(), ax.get_xlabel(), ax.get_ylabel(), *(
            t.get_text() for t in (legend.get_texts() if legend else ()))]))
        p.value(f'{part}: limits', [ax.get_xlim(), ax.get_ylim()])
        for i, (x, y) in enumerate(curves(ax), 1):
            p.value(f'{part}: curve {i}', np.stack([x, y])[:, ::thin])
        if any(isinstance(a, (AxesImage, QuadMesh)) for a in (*ax.images, *ax.collections)):
            cells, shown = image(ax)
            p.value(f'{part}: image', cells[::thin, ::thin])
            p.value(f'{part}: color limits', shown.get_clim())
            edges = shown.get_extent() if isinstance(shown, AxesImage) else shown.get_coordinates()
            p.value(f'{part}: image edges', edges if isinstance(shown, AxesImage) else
                    np.concatenate([edges[0, ::thin, 0], edges[::thin, 0, 1]]))


def agree(name, got, truth, tolerance=1e-9):
    """Check a result against truth computed in this file."""
    got, truth = np.atleast_1d(np.asarray(got, float)), np.atleast_1d(np.asarray(truth, float))
    if got.shape != truth.shape:
        p.check(name, False, f'shape {got.shape} instead of {truth.shape}')
        return
    gap = np.abs(got - truth)
    gap[(got == truth) | (np.isnan(got) & np.isnan(truth))] = 0
    p.check(name, np.all(gap <= tolerance), f'largest error {np.max(gap, initial=0):.3g}, allowed {tolerance:g}')


# --- start ----------------------------------------------------------------------------------------
with p.step('load eight datasets'):
    from matplotlib.backend_bases import KeyEvent, MouseButton, MouseEvent
    from matplotlib.collections import QuadMesh
    from matplotlib.image import AxesImage
    from PySide6.QtCore import QItemSelectionModel
    from PySide6.QtWidgets import QApplication, QComboBox, QMessageBox, QPushButton
    from matplotlib.colors import to_hex, to_rgb
    from matplotlib.image import imread
    from GRIM_Backend.datasets.grid import RcsGrid
    files = [save('targets', AZ, EL, F, POLS, rcs=TARGETS),
             save('scaled', AZ, EL, F, POLS[:2], rcs=SCALED),
             save('signed', SIGNED_AZ, [0., 10.], F17 * 1e3, ['HH', 'VV'], rcs=SIGNED, units={'frequency': 'MHz'}),
             save('holes', AZ5, [0.], F9, ['VV', 'HH'], rcs=HOLES),
             save('power', AZ5, [0.], F9, ['VV', 'HH'], rcs_power=power(HOLES)),
             save('point', POINT_AZ, [0.], POINT_F, ['VV'], rcs=POINT),
             save('fine', FINE_AZ, [0.], FINE_F, ['VV'], rcs=FINE),
             save('width', AZ5, [0.], F9, ['VV'], rcs=WIDTH, units={
                 'rcs_log_unit': 'dBke', 'rcs_linear_quantity': 'sigma_2d', 'phase_wrap': '0_360'})]
    w = p.window()
    w._handle_files_dropped(files)
    p.pump(lambda: w.table.rowCount() == len(files), what='the datasets to load')
    p.text('datasets in the table', ', '.join(w.table.item(r, 0).text() for r in range(w.table.rowCount())))

# --- cuts -----------------------------------------------------------------------------------------
with p.step('azimuth cuts'):
    setup('targets', pol='VV', f=[9., 10., 11.], el=0., az=AZ)
    press('azimuth_rect')
    record('azimuth cuts at 9, 10, 11 GHz')
    rows = [20, 40, 60]
    agree('azimuth cuts equal the field sum', [y for _, y in curves()], db(power(TARGETS[:, EL0, rows, VV])).T)
    agree('azimuth cuts sit on the measured angles', [x for x, _ in curves()], [AZ] * 3)
    switch('pbp', True)
    record('point-by-point band of 9, 10, 11 GHz')
    levels = db(power(TARGETS[:, EL0, rows, VV]))
    agree('the band spans the lowest and highest curve', np.sort([y for _, y in curves()], axis=0),
          [levels.min(1), levels.max(1)])
    switch('pbp', False)
    choose(f=10.)
    switch('phase', True)
    press('azimuth_rect')
    record('azimuth cut in phase')
    agree('phase is the angle of the field', np.exp(1j * np.radians(curves()[0][1])).imag,
          np.sin(np.angle(TARGETS[:, EL0, F10, VV])))
    switch('phase', False)
    pick(w.combo_plot_scale, 'linear')
    press('azimuth_rect')
    record('azimuth cut in linear power')
    agree('linear scale is power', curves()[0][1], power(TARGETS[:, EL0, F10, VV]))
    pick(w.combo_plot_scale, 'dbsm')
    choose(pol=['VV', 'HV'])
    press('azimuth_rect')
    record('azimuth cuts of VV and HV')
    agree('each polarization shows its own channel', [y for _, y in curves()],
          db(power(TARGETS[:, EL0, F10, [0, 2]])).T)

with p.step('a sector across 0/360 degrees'):
    seam = np.r_[0:21:4, 340:361:4]
    setup('targets', pol='VV', f=10., el=0., az=seam)
    press('azimuth_rect')
    record('sector 340 to 20 deg')
    x, y = curves()[0]
    agree('the sector keeps its angles', x[np.isfinite(x)], seam)
    agree('the sector keeps its levels', y[np.isfinite(x)], db(power(TARGETS[seam // 4, EL0, F10, VV])))
    p.check('no line is drawn across the gap', np.isnan(x).sum() == 1, x)
    press('azimuth_polar')
    record('sector 340 to 20 deg, polar')
    x, y = curves()[0]
    agree('polar angles are the azimuths in radians', x[np.isfinite(x)], np.radians(seam))
    agree('polar radius is the level', y[np.isfinite(x)], db(power(TARGETS[seam // 4, EL0, F10, VV])))
    p.value('polar zero direction before (rad)', w.plot_ax.get_theta_offset())
    w.combo_polar_zero.setCurrentIndex(w.combo_polar_zero.currentIndex() + 1)
    p.text('polar zero direction', w.combo_polar_zero.currentText())
    p.value('polar zero direction after (rad)', w.plot_ax.get_theta_offset())
    w.combo_polar_zero.setCurrentIndex(w.combo_polar_zero.currentIndex() - 1)

# --- sweeps over azimuth statistics ---------------------------------------------------------------
STATISTICS = {'mean': lambda x: x.mean(0), 'median': lambda x: np.median(x, 0), 'max': lambda x: x.max(0),
              'percentile': lambda x: np.percentile(x, 90, axis=0, method='inverted_cdf')}

with p.step('frequency sweep'):
    setup('targets', pol='VV', f=F, el=0., az=AZ[CLEAR])
    samples = power(TARGETS[CLEAR, EL0, :, VV])
    press('frequency')
    for name, truth in STATISTICS.items():
        pick(settings().combo_sweep_aggregation, name)
        record(f'frequency sweep, {name} of 20 to 160 deg')
        agree(f'frequency sweep {name} is taken in linear power', curves()[0], [F, db(truth(samples))])
    settings().chk_sweep_interpolate.setChecked(True)
    agree('interpolated percentile', curves()[0][1], db(np.percentile(samples, 90, axis=0)))
    settings().spin_sweep_percentile.setValue(25)
    record('frequency sweep, interpolated P25')
    agree('interpolated P25', curves()[0][1], db(np.percentile(samples, 25, axis=0)))
    settings().chk_sweep_interpolate.setChecked(False)
    settings().spin_sweep_percentile.setValue(90)
    choose(az=[20., 24.])
    pick(settings().combo_sweep_aggregation, 'individual')
    record('frequency sweep at 20 and 24 deg')
    agree('individual cuts', [y for _, y in curves()], db(power(TARGETS[[5, 6], EL0, :, VV])))
    switch('pbp', True)
    record('frequency sweep band')
    switch('pbp', False)
    pick(settings().combo_sweep_aggregation, 'mean')
    switch('phase', True)
    choose(az=AZ[CLEAR])
    press('frequency')
    record('frequency sweep, circular mean phase')
    unit = TARGETS[CLEAR, EL0, :, VV] / np.abs(TARGETS[CLEAR, EL0, :, VV])
    agree('mean phase is circular', curves()[0][1], np.degrees(np.angle(unit.mean(0))), 1e-7)
    pick(settings().combo_sweep_aggregation, 'median')
    record('frequency sweep, circular median phase')
    switch('phase', False)
    choose(az=AZ)
    press('frequency')
    record('frequency sweep, median of 0 to 360 deg')

with p.step('elevation sweep'):
    setup('targets', pol='HH', f=[9., 10.], el=EL, az=AZ[CLEAR])
    press('elevation_sweep')
    record('elevation sweep at 9 and 10 GHz')
    agree('elevation sweep is the median power', [y for _, y in curves()],
          db(np.median(power(TARGETS[CLEAR][:, :, [20, 40], HH]), 0)).T)

# --- datasets that do not match -------------------------------------------------------------------
with p.step('different grids and units'):
    # `signed` runs from -180 to 175 deg, in MHz, with HH stored first.
    setup('signed', 'targets', pol='VV', f=10., el=0., az=AZ)
    press('azimuth_rect')
    record('two grids, azimuth')
    lines = dict(zip(('signed', 'targets'), curves()))
    angle = lines['signed'][0]
    agree('the second grid keeps its own angles and levels', lines['signed'][1],
          db(power(SIGNED[np.searchsorted(SIGNED_AZ, (np.round(angle) + 180.) % 360. - 180.), 0, 8, 1])))
    agree('the active grid is unchanged', lines['targets'][1], db(power(TARGETS[:, EL0, F10, VV])))
    choose(f=F, az=40.)
    press('frequency')
    record('two grids, frequency')
    agree('MHz are drawn on the GHz axis', curves()[0], [F17, db(power(SIGNED[44, 0, :, 1]))])
    setup('targets', 'signed', pol='HH', f=10000., el=10., az=SIGNED_AZ)
    press('azimuth_rect')
    record('two grids, the signed one active')
    agree('signed angles', curves()[1], [SIGNED_AZ, db(power(SIGNED[:, 1, 8, 0]))])

with p.step('scattering width in dBke'):
    setup('width', pol='VV', f=10., el=0., az=AZ5)
    press('azimuth_rect')
    record('cut of a scattering width')
    agree('dBke is 10 log10 of wavenumber times width', curves()[0][1], db(WAVENUMBER[4] * power(WIDTH[:, 0, 4, 0])))
    choose(f=F9)
    pick(settings().combo_sweep_aggregation, 'mean')
    press('frequency')
    agree('each frequency uses its own wavenumber', curves()[0],
          [F9, db(WAVENUMBER * power(WIDTH[:, 0, :, 0]).mean(0))])
    pick(settings().combo_sweep_aggregation, 'median')
    pick(w.combo_plot_scale, 'linear')
    p.text('axis of a linear scattering width', w.plot_ax.get_ylabel())
    pick(w.combo_plot_scale, 'dbsm')
    choose(f=10.)
    switch('phase', True)
    press('azimuth_rect')
    agree('phase declared as 0 to 360 deg', curves()[0][1], np.degrees(np.angle(WIDTH[:, 0, 4, 0])) % 360, 1e-7)
    switch('phase', False)
    select('width', 'targets')
    choose(pol='VV', f=10., el=0., az=AZ5)
    press('azimuth_rect')
    p.text('axis of dBke drawn with dBsm', w.plot_ax.get_ylabel())

with p.step('missing samples, a null and no phase'):
    setup('holes', pol='VV', f=10., el=0., az=AZ5)
    p.value('frequencies offered for VV', w.list_freq.coordinate_values())
    p.value('azimuths offered for VV', w.list_az.coordinate_values())
    press('azimuth_rect')
    record('cut with missing samples and a null')
    x, y = curves()[0]
    level = db(power(HOLES[:, 0, 4, VV]))
    kept = np.isfinite(level)
    agree('measured samples keep their levels', y[np.isfinite(y)], level[kept])
    agree('measured samples keep their angles', x[np.isfinite(y)], AZ5[kept])
    p.check('missing samples break the line', np.isnan(x).sum() == 1 and not np.isfinite(y[x == 100.]).any(), x)
    choose(f=F9, az=AZ5)
    pick(settings().combo_sweep_aggregation, 'mean')
    press('frequency')
    record('sweep with a missing frequency')
    x, y = curves()[0]
    there = np.isfinite(power(HOLES[0, 0, :, VV]))
    agree('the mean counts the null as zero power', y[np.isfinite(y)],
          db(power(HOLES[kept | (AZ5 == 100.), 0][:, there, VV]).mean(0)))
    p.check('the missing frequency stays empty', not np.isfinite(y[~there]).any(), y)
    pick(settings().combo_sweep_aggregation, 'median')
    setup('power', pol='VV', f=10., el=0., az=AZ5)
    press('azimuth_rect')
    record('power-only cut')
    agree('power-only levels', curves()[0][1][np.isfinite(curves()[0][1])], level[kept])
    switch('phase', True)
    press('azimuth_rect')
    p.text('phase of a power-only dataset', w.status.currentMessage())
    p.value('values offered for phase of a power-only dataset',
            [w.list_freq.count(), w.list_elev.count(), w.list_az.count()])

with p.step('hold'):
    setup('targets', pol='VV', f=10., el=0., az=AZ)
    press('azimuth_rect')
    switch('hold', True)
    choose(pol='HH')
    press('azimuth_rect')
    record('HH drawn over a held VV cut')
    agree('hold keeps the first curve', [y for _, y in curves()], db(power(TARGETS[:, EL0, F10, [VV, HH]])).T)
    press('frequency')
    p.text('hold refuses another axis', w.status.currentMessage())
    p.value('curves left after the refusal', len(curves()))
    switch('hold', False)
    press('clear')
    p.value('curves left after Clear', len(curves()))

# --- images ---------------------------------------------------------------------------------------
with p.step('waterfall'):
    setup('targets', pol='VV', f=F, el=0., az=AZ)
    press('waterfall')
    record('waterfall')
    agree('waterfall cells are the levels', image()[0], db(power(TARGETS[:, EL0, :, VV])).T)
    controls = w._plot_contexts['plotting'].image_analysis_controls
    controls.spin_x.setValue(61.)                   # snaps to 60 deg
    controls.spin_y.stepBy(3)                       # 10 GHz plus three samples
    p.value('waterfall cut position', controls.cut_position())
    field = controls.spin_x.lineEdit()
    p.text('waterfall cut position field', 'readable' if field.width() >= field.fontMetrics().horizontalAdvance(
        field.text()) else 'too narrow to show its number')
    p.text('hover readout on a waterfall', hover(60., 9.))
    p.check('the hover readout shows the level of its cell',
            f'z: {db(power(TARGETS[15, EL0, 20, VV])):.2f}' in w.hover_readout.text(), w.hover_readout.text())
    cuts = [curves(ax)[0] for ax in w.plot_figure.axes[1:3]]
    agree('horizontal cut', cuts[0], [AZ, db(power(TARGETS[:, EL0, F10 + 3, VV]))])
    agree('vertical cut', cuts[1], [db(power(TARGETS[15, EL0, :, VV])), F])
    for name, number in dict(zmin=-20, zmax=10, zstep=5).items():
        getattr(w, f'spin_plot_{name}').setValue(number)
    drawn()
    agree('color limits follow the number fields', image()[1].get_clim(), [-20, 10])
    agree('color bar ticks follow the step', w.plot_colorbars[0].get_ticks(), np.arange(-20, 11, 5))
    for name in ('zmin', 'zmax', 'zstep'):          # equal limits mean automatic ones
        getattr(w, f'spin_plot_{name}').setValue(0)
    first = w.combo_colormap.currentText()
    pick(w.combo_colormap, 'magma')
    p.text('color maps, before and after choosing magma', f'{first}, {image()[1].get_cmap().name}')
    pick(w.combo_colormap, first)
    w.chk_colormap_invert.setChecked(True)
    drawn()
    p.text('color map inverted', image()[1].get_cmap().name)
    w.chk_colormap_invert.setChecked(False)
    w.chk_colorbar.setChecked(False)
    drawn()
    p.check('Show Colorbar off removes the color bar', not w.plot_colorbars and len(w.plot_figure.axes) == 3)
    w.chk_colorbar.setChecked(True)
    switch('phase', True)
    press('waterfall')
    record('waterfall in phase', thin=2)
    agree('waterfall phase', np.sin(np.radians(image()[0])), np.sin(np.angle(TARGETS[:, EL0, :, VV])).T)
    switch('phase', False)
    choose(el=[-5., 0.])
    press('waterfall')
    record('waterfall of two elevations', thin=4)
    bars = [len(w.plot_colorbars)]
    for on in (not w.chk_colorbar_shared.isChecked(), w.chk_colorbar_shared.isChecked()):
        w.chk_colorbar_shared.setChecked(on)
        drawn()
        bars.append(len(w.plot_colorbars))
    p.value('color bars of two panels: at first, Shared Colorbar switched, and switched back', bars)
    pick(controls.combo_aggregation, 'mean_power')
    record('waterfall of the mean over elevation', thin=2)
    agree('mean over elevation is taken in power', image()[0], db(power(TARGETS[:, :2, :, VV]).mean(1)).T)
    pick(controls.combo_aggregation, 'panels')
    choose(f=10., el=EL)
    pick(controls.combo_y, 'elevation')
    record('waterfall of azimuth against elevation')
    agree('azimuth against elevation', image()[0], db(power(TARGETS[:, :, F10, VV])).T)
    choose(el=0.)
    pick(controls.combo_y, 'frequency')
    pick(controls.combo_x, 'azimuth')

with p.step('delta map'):
    setup('targets', pol='VV', f=F, el=0., az=AZ[CLEAR])
    press('waterfall')
    select('targets', 'scaled')
    p.text('delta map straight after a waterfall', errors_of(lambda: press('delta_map')))
    press('clear')
    press('delta_map')
    record('delta map')
    truth = -20 * np.log10(LOSS[CLEAR]).T
    agree('delta map is the known level difference', image()[0], truth)
    controls = w.delta_map_controls
    controls.swap.click()
    drawn()
    agree('swapping A and B flips the sign', image()[0], -truth)
    controls.swap.click()
    controls.auto_limit.setChecked(False)
    controls.limit.setValue(3)
    drawn()
    p.value('delta map limits set to 3 dB', image()[1].get_clim())
    controls.auto_limit.setChecked(True)
    drawn()
    mouse('button_press_event', 60., 9., button=MouseButton.LEFT)
    p.text('delta map cell at 60 deg, 9 GHz', w.hover_readout.text())
    a, b = (db(power(field[15, EL0, 20, VV])) for field in (TARGETS, SCALED))
    p.check('the clicked cell shows its two levels', f'A {a:.4g} dBsm | B {b:.4g} dBsm | A - B {a - b:+.4g} dB'
            in w.hover_readout.text(), w.hover_readout.text())
    pick(controls.y_axis, 'elevation')
    choose(el=EL)
    press('delta_map')
    record('delta map of azimuth against elevation')
    pick(controls.y_axis, 'frequency')
    select('targets')
    press('delta_map')
    p.text('delta map of one dataset', w.status.currentMessage())

# --- comparing and counting -----------------------------------------------------------------------
with p.step('RF Compare'):
    from GRIM_Backend.plotting.modes import compare_mode
    setup('targets', 'scaled', pol='VV', f=10., el=0., az=AZ[CLEAR])
    press('compare')
    record('RF Compare')
    a, b = power(TARGETS[CLEAR, EL0, F10, VV]), power(SCALED[CLEAR, EL0, F10, VV])
    gap = db(a) - db(b)
    residual = curves(w.plot_figure.axes[1])[-1]
    agree('RF Compare residual is first minus second', residual, [AZ[CLEAR], gap])
    title = w.plot_figure.axes[0].get_title()
    for name, value in (('median', np.median(gap)), ('mean', np.mean(abs(gap))), ('P95', np.sort(abs(gap))[-(-95 * len(gap) // 100) - 1])):
        p.check(f'RF Compare title shows the {name} difference', f'{value:.2f} dB' in title, f'{value:.4f} in {title}')
    got = compare_mode.rf_agreement_statistics(AZ[CLEAR], a, b)
    p.value('RF Compare scores', [got.score, *(s.score for s in got.sectors)])
    p.value('RF Compare concordance, linear and dB', [got.linear_ccc, got.log_ccc])
    # 10 against 11 GHz differ with either sign. Squaring the power doubles the swing in dB, because the
    # textbook concordance is only meant for patterns that vary a lot.
    a, b = a ** 2, power(TARGETS[CLEAR, EL0, 60, VV]) ** 2
    gap = db(a) - db(b)
    got = compare_mode.rf_agreement_statistics(AZ[CLEAR], a, b)
    concordance = [2 * np.mean((u - u.mean()) * (v - v.mean())) / (u.var() + v.var() + (u.mean() - v.mean()) ** 2)
                   for u, v in ((a, b), (db(a), db(b)))]
    agree('agreement statistics', [got.linear_ccc, got.log_ccc, got.linear_nrmse, got.median_db_delta, got.mae_db,
                                   got.p95_db, got.peak_offset],
          [*concordance, np.sqrt(np.mean((a - b) ** 2) / np.mean((a ** 2 + b ** 2) / 2)), np.median(gap),
           np.mean(abs(gap)), np.sort(abs(gap))[-(-95 * len(gap) // 100) - 1], AZ[CLEAR][a.argmax()] - AZ[CLEAR][b.argmax()]])
    switch('phase', True)
    press('compare')
    record('RF Compare in phase')
    agree('phase residual', curves(w.plot_figure.axes[1])[-1][1], -LEAD[CLEAR], 1e-7)
    got = compare_mode.phase_agreement_statistics(AZ[CLEAR], np.zeros(36), LEAD[CLEAR])
    phasor = np.exp(-1j * np.radians(LEAD[CLEAR]))
    agree('phase agreement statistics', [got.mean_error, got.phasor_agreement, got.residual_coherence],
          [np.degrees(np.angle(phasor.mean())), phasor.real.mean(), abs(phasor.mean())])
    p.value('phase match of a lead, of no relation and of opposite phase', [got.score, *(
        compare_mode.phase_agreement_statistics(np.arange(36.), np.zeros(36), other).score
        for other in (np.arange(36) * 100., np.full(36, 180.)))])
    # Two nearly constant curves half a dB apart, and unequal curves over the whole circle.
    flat = compare_mode.rf_agreement_statistics(np.arange(36.), 1 + .01 * np.sin(np.arange(36.)), np.full(36, 1.12))
    p.value('RF Compare of two flat curves', [flat.score, flat.linear_ccc, flat.log_ccc, flat.mae_db])
    switch('phase', False)
    choose(az=AZ)
    press('compare')
    record('RF Compare over the full circle')
    w.chk_compare_show_all_azimuths.setChecked(True)
    w.spin_compare_az_min.setValue(60)
    w.spin_compare_az_max.setValue(120)
    w.spin_compare_az_max.editingFinished.emit()
    drawn()
    record('RF Compare, statistics from 60 to 120 deg')
    choose(f=F, az=40.)
    press('compare')
    record('RF Compare over frequency')
    select('targets')
    press('compare')
    p.text('RF Compare of one dataset', w.status.currentMessage())

with p.step('CDF'):
    setup('targets', pol='VV', f=F[::4], el=0., az=AZ[CLEAR])
    w._plot_cdf()
    drawn()
    record('CDF of 20 to 160 deg')
    samples = db(power(TARGETS[CLEAR, EL0, ::4, VV]))
    ranked, share = np.sort(samples, axis=None), 100 / samples.size
    agree('CDF counts the samples at or below each level', [v[1:-1] for v in curves()[0]],
          [ranked, share * np.arange(1, samples.size + 1)])
    pick(settings().combo_cdf, 'exceedance')
    record('exceedance of 20 to 160 deg')
    agree('exceedance counts the samples at or above each level', [v[1:-1] for v in curves()[0]],
          [ranked, share * np.arange(samples.size, 0, -1)])
    pick(settings().combo_cdf, 'cdf')
    settings().chk_cdf_threshold.setChecked(True)
    settings().spin_cdf_threshold.setValue(2)
    drawn()
    p.text('CDF lookup at 2 dBsm', settings().cdf_results.toPlainText())
    row = settings().cdf_results.toPlainText().splitlines()[-1].split('\t')
    [b for b in settings().cdf_dialog.findChildren(QPushButton) if b.text() == 'Copy lookup table'][0].click()
    p.check('Copy lookup table copies what is shown',
            QApplication.clipboard().text() == settings().cdf_results.toPlainText())
    agree('CDF lookup', [float(v) for v in row[-2:]], [100 * np.mean(samples <= 2), 100 * np.mean(samples >= 2)], 1e-6)
    settings().chk_cdf_threshold.setChecked(False)
    pick(settings().combo_cdf_weighting, 'azimuth_frequency')
    record('CDF weighted by azimuth and frequency measure')
    ends = [np.r_[.5, np.ones(n - 2), .5] / (n - 1) for n in samples.shape]
    order = np.argsort(samples, axis=None)
    agree('weighted CDF', curves()[0][1][1:-1], 100 * np.cumsum(np.outer(*ends).ravel()[order]))
    pick(settings().combo_cdf_weighting, 'samples')
    settings().spin_cdf_bands.setValue(2)
    settings().spin_cdf_sector_width.setValue(90)
    pick(settings().combo_cdf_grouping, 'band_sector')
    record('CDF by frequency band and sector')
    p.text('CDF groups', settings().cdf_results.toPlainText())
    pick(settings().combo_cdf_grouping, 'run')
    choose(f=10., az=AZ)
    w._plot_cdf()
    drawn()
    record('CDF of 0 to 360 deg')
    setup('holes', pol='VV', f=F9, el=0., az=AZ5)
    w._plot_cdf()
    drawn()
    record('CDF with missing samples and a null')
    settings().chk_cdf_threshold.setChecked(True)
    settings().spin_cdf_threshold.setValue(0)
    pick(w.combo_plot_scale, 'linear')
    tails = [float(v) for v in settings().cdf_results.toPlainText().splitlines()[-1].split('\t')[-2:]]
    agree('both tails include the samples equal to the threshold', tails,
          [100 / np.isfinite(HOLES[..., VV]).sum(), 100], 1e-6)
    settings().chk_cdf_threshold.setChecked(False)
    pick(w.combo_plot_scale, 'dbsm')
    choose(f=10.)
    w._plot_range_freq()
    drawn()
    p.text('range-frequency map of one frequency', w.status.currentMessage())
    p.value('CDF limits after that refusal', view())

with p.step('sector statistics'):
    from GRIM_Backend.plotting.modes import sector_stats_mode
    boxes = [('Right', [60, 120], [8e9, 10e9]), ('Nose', [330, 30], [8e9, 12e9]), ('Signed', [-30, 30], [8e9, 12e9])]
    setup('targets', pol='VV', f=10., el=0., az=AZ)

    def edit_boxes(dialog):
        """Fill the box table as a user would, save it, load it back and accept."""
        dialog._load_boxes([dict(name=n, azimuth_band=a, frequency_band=b) for n, a, b in boxes])
        p.files.extend([p.work / 'boxes.csv'] * 2)
        dialog._save_csv()
        dialog._load_csv()
        pick(dialog.combo_statistic, 'mean')
        dialog.accept()
        return dialog.result()

    p.on_dialog['SectorStatisticsDialog'] = edit_boxes
    w._show_sector_statistics_settings()
    p.text('saved boxes', (p.work / 'boxes.csv').read_text(encoding='utf-8'))
    press('sector_stats')
    record('sector statistics')
    table = w.plot_figure._grim_sector_table
    p.text('sector table', sector_stats_mode.table_text(table))
    p.value('sector table: samples, mean, median, min, max, P90', [row[5:11] for row in table['rows']])
    inside = power(TARGETS[15:31, EL0, :41, VV])
    agree('statistics of 60 to 120 deg, 8 to 10 GHz', table['rows'][0][5:11], [inside.size, *db(np.array([
        inside.mean(), np.median(inside), inside.min(), inside.max(),
        np.percentile(inside, 90, method='inverted_cdf')]))])
    p.check('the drawn segment spans the box', np.allclose(curves()[0][0][:2], [60, 120]), curves()[0][0])
    settings().set_sector_settings(statistic='percentile', percentile=75., interpolate=True,
                                   boxes=[dict(name='Right', azimuth_band=[60, 120], frequency_band=[8e9, 10e9])])
    press('sector_stats')
    record('sector statistics, interpolated P75')
    agree('interpolated P75', curves()[0][1][0], db(np.percentile(inside, 75)))
    before = w.table.rowCount()
    w._create_sector_statistics_datasets()
    p.pump(lambda: w.table.rowCount() > before and not w._background_job_active(), what='the box dataset')
    made = w.table.item(before, 0).text()
    p.text('box dataset', f'{made}: {w.status.currentMessage()}')
    select(made)
    choose(f=9., az=AZ)
    press('azimuth_rect')
    record('cut through the box dataset')
    agree('the box dataset repeats the statistic', np.unique(curves()[0][1].round(9)),
          db(np.percentile(inside, 75)), 1e-8)

# --- down range -----------------------------------------------------------------------------------
def profile(field, f_ghz, ranges):
    """Hann-weighted range profile in power, summed directly at each range (meters)."""
    taper = .5 - .5 * np.cos(2 * np.pi * np.arange(f_ghz.size) / (f_ghz.size - 1))
    steer = np.exp(4j * np.pi / C * np.outer(ranges, f_ghz))
    return power(steer @ (taper * field).T / taper.sum())


with p.step('range-frequency map'):
    setup('targets', pol='VV', f=F, el=0., az=[0., 4., 8.])
    w._plot_range_freq()
    drawn()
    record('range-frequency map', thin=2)
    cells, shown = image()
    edges = shown.get_coordinates()
    middle = lambda e: (e[1:] + e[:-1]) / 2
    ranges, centers = middle(edges[:, 0, 1]) * .0254, middle(edges[0, :, 0])
    width = 20                                      # a quarter of 81 samples
    truth = [profile(TARGETS[:3, EL0, s:s + width, VV], F[s:s + width], ranges).mean(1) for s in range(len(centers))]
    agree('sub-band profiles', cells, db(np.array(truth)).T, 1e-6)
    agree('sub-band centers', centers, [F[s:s + width].mean() for s in range(len(centers))])
    choose(az=0.)
    settings().spin_range_subband.setValue(100)
    pick(settings().combo_range_unit, 'm')
    record('range profile of the full band', thin=2)
    cells, shown = image()
    ranges = middle(shown.get_coordinates()[:, 0, 1])
    agree('full-band profile, in meters', cells[:, 0], db(profile(TARGETS[:1, EL0, :, VV], F, ranges))[:, 0], 1e-6)
    agree('strongest scatterer at its range', ranges[np.argmax(cells[:, 0])], 0, .02)
    pick(settings().combo_range_window, 'Rectangular')
    record('range profile, rectangular window', thin=2)
    pick(settings().combo_range_window, 'Hanning')
    pick(settings().combo_range_unit, 'in')
    settings().spin_range_subband.setValue(25)

with p.step('azimuth against down range'):
    setup('point', pol='VV', f=POINT_F, el=0., az=POINT_AZ)
    press('az_vs_range', 'isar')
    record('azimuth against down range', thin=2)
    cells, shown = image()
    left, right, low, high = shown.get_extent()
    count = cells.shape[0]
    ranges = (low + (np.arange(count) + .5) * (high - low) / count) * .0254
    pitch = ranges[1] - ranges[0]
    truth = db(profile(POINT[:, 0, :, 0], POINT_F, ranges))
    strong = truth > -60
    agree('azimuth against range is the windowed transform', cells[strong], truth[strong], .01)
    agree('the scatterer moves with azimuth', ranges[np.argmax(cells, axis=0)], -POINT_PATH, pitch)
    agree('the scatterer keeps its level', cells.max(0), np.full(POINT_AZ.size, db(.25)), .1)
    w.chk_isar_flip_y.setChecked(True)
    press('az_vs_range', 'isar')
    cells, shown = image()
    low, high = shown.get_extent()[2:]
    ranges = (low + (np.arange(count) + .5) * (high - low) / count) * .0254
    agree('Flip Y mirrors down range', ranges[np.argmax(cells, axis=0)], POINT_PATH, pitch)
    p.text('range axis with Flip Y', w.plot_ax.get_ylabel())
    w.chk_isar_flip_y.setChecked(False)
    select('power')
    choose(pol='VV', f=F9, el=0., az=AZ5)
    press('az_vs_range', 'isar')
    p.text('azimuth against down range without phase', w.status.currentMessage())
    w._plot_async_threshold = 1                     # the same refusal, now from the background worker
    press('az_vs_range', 'isar')
    p.text('azimuth against down range without phase, in the background', w.status.currentMessage())
    del w._plot_async_threshold

# --- measuring and diagnosing one cut -------------------------------------------------------------
def results(name, key):
    """Record the table of Measure, Phase or Polarization analysis and return it by row name."""
    rows = [[str(cell) for cell in row] for row in w.inline_analysis._panels[key][2].rows]
    lines = '\n'.join(' | '.join(row) for row in rows)
    p.text(name, re.sub(r'-?\d\.\d+e-1\d', 'rounding', lines))    # digits below 1e-9 carry no result
    return {row[0]: row[1] for row in rows}


with p.step('measure a cut'):
    setup('targets', pol='VV', f=10., el=0., az=AZ[CLEAR])
    press('azimuth_rect')
    press('measure', 'isar')
    panel = w.inline_analysis
    got = results('measured trace', 'measure')
    x, y = AZ[CLEAR], db(power(TARGETS[CLEAR, EL0, F10, VV]))
    top = y.argmax()
    # The 3 dB width runs between the two crossings, interpolated on the dB curve.
    low = np.flatnonzero(y < y[top] - 3)
    ends = [np.interp(y[top] - 3, y[[out, out + step]], x[[out, out + step]])
            for out, step in ((low[low < top].max(), 1), (low[low > top].min(), -1))]
    names = ['Median', 'Displayed standard deviation', 'Displayed peak to peak', 'Peak-lobe width']
    agree('measured median, deviation, span and 3 dB width', [float(got[n]) for n in names],
          [np.median(y), y.std(), np.ptp(y), ends[1] - ends[0]], 1e-7)
    p.value('measured mean of the trace (dBsm)', float(got['Mean']))
    panel.measure_buttons[0].click()
    panel.measure_buttons[1].click()
    p.text('markers from Peak and Minimum', '\n'.join(m['text'].get_text() for m in w._plot_markers))
    agree('Peak and Minimum mark the extremes', [w.plot_ax.lines[0].get_xdata()[m['index']] for m in w._plot_markers],
          [x[top], x[y.argmin()]])
    panel.use_region.setChecked(True)
    panel.region_start.setValue(100)
    panel.region_stop.setValue(140)
    panel._update_current()
    got = results('measured region 100 to 140 deg', 'measure')
    agree('region median', float(got['Median']), np.median(y[(x >= 100) & (x <= 140)]), 1e-7)
    panel.use_region.setChecked(False)
    panel.trace_combo.setCurrentIndex(0)            # the dataset's own samples instead of the drawn curve
    got = results('measured native cut', 'measure')
    linear = power(TARGETS[CLEAR, EL0, F10, VV])
    agree('linear mean and median', [float(got['Mean (linear power)']), float(got['Median (linear power)'])],
          [linear.mean(), np.median(linear)], 1e-7)
    p.files.append(p.work / 'measured.csv')
    panel._export_results('measure')
    p.text('exported measurement', (p.work / 'measured.csv').read_text(encoding='utf-8-sig'))

with p.step('phase analysis'):
    setup('scaled', 'targets', pol='VV', f=F, el=0., az=40.)
    press('frequency')
    press('phase_analysis')
    pick(panel.dataset_combo, 'targets')
    pick(panel.reference_combo, 'scaled')
    pick(panel.phase_view, 'phase')
    record('phase analysis')
    results('phase analysis results', 'phase')
    field = TARGETS[10, EL0, :, VV]
    agree('unwrapped phase', curves(w.plot_figure.axes[1])[1][1], np.degrees(np.unwrap(np.angle(field))), 1e-7)
    pick(panel.phase_view, 'residual')
    record('phase of A minus B')
    got = results('phase of A minus B, results', 'phase')
    agree('phase of A minus B is the known lead', float(got['Circular mean phase difference']), -LEAD[10], 1e-6)
    pick(panel.phase_view, 'iq_compare')
    p.text('I/Q comparison', w.plot_figure.axes[0].get_title())
    results('I/Q comparison results', 'phase')
    p.files.append(p.work / 'iq.csv')
    panel._export_iq_samples()
    with open(p.work / 'iq.csv', encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    p.text('I/Q export columns', ', '.join(rows[0]))
    sample = lambda rows, *names: np.array([[float(row[n]) for n in names] for row in rows])
    columns = ['Coordinate', 'I (native)', 'Q (native)', 'Log level', 'Phase (deg)']
    p.value('I/Q export', sample(rows, *columns))
    both = np.r_[field, SCALED[10, EL0, :, VV]]
    agree('exported I/Q is the complex field', sample(rows, *columns[:4]),
          np.stack([np.r_[F, F], both.real, both.imag, db(power(both))], 1))
    pick(panel.phase_view, 'iq_repeat')
    results('repeated runs', 'phase')
    # A point 0.3 m toward the radar gives a pure delay of -2 * 0.3 m / c for exp(+jwt).
    setup('point', pol='VV', f=POINT_F, el=0., az=0.)
    press('phase_analysis')
    pick(panel.phase_view, 'slope')
    record('phase slope of one point', thin=4)
    got = results('phase slope of one point, results', 'phase')
    agree('apparent delay (ns)', 1e9 * float(got['Run 1 apparent delay s']), -.6 / C, 1e-6)
    pick(panel.phase_sign, '-jwt')
    panel._update_current()
    agree('the other time sign flips the delay', 1e9 * float(results('phase slope for exp(-jwt)', 'phase')[
        'Run 1 apparent delay s']), .6 / C, 1e-6)
    pick(panel.phase_sign, 'auto')
    pick(panel.phase_view, 'iq_compensated')
    panel.iq_controls.phase_offset.setValue(30.)
    panel.iq_controls.delay_ns.setValue(-.6 / C)
    panel.iq_controls.delay_ns.editingFinished.emit()
    drawn()
    results('phase and delay removed', 'phase')
    p.files.append(p.work / 'flat.csv')
    panel._export_iq_samples()
    with open(p.work / 'flat.csv', encoding='utf-8-sig', newline='') as stream:
        flat = [row for row in csv.DictReader(stream) if row['Series'] == 'Corrected']
    agree('removing the delay leaves a constant phase', sample(flat, 'Phase (deg)')[:, 0],
          np.full(POINT_F.size, np.degrees(np.angle(POINT[30, 0, 80, 0])) - 30), 1e-6)
    panel.iq_controls.phase_offset.setValue(0.)
    panel.iq_controls.delay_ns.setValue(0.)
    pick(panel.phase_view, 'phase')

with p.step('polarization analysis'):
    setup('targets', pol='VV', f=F, el=0., az=40.)
    press('polarization')
    for kind in ('ratios', 'reciprocity', 'phase'):
        pick(panel.pol_view, kind)
        record(f'polarization {kind}', thin=2)
        got = results(f'polarization {kind}, results', 'polarization')
        if kind == 'ratios':
            agree('HH / VV and VV / VH', [float(got[n]) for n in (
                'HH / VV median', 'HH / VV phase difference', 'VV / VH median')],
                [20 * np.log10(.9), np.degrees(.3), -20 * np.log10(.05)], 1e-6)
        if kind == 'reciprocity':
            agree('HV / VH', [float(got['HV / VH median']), float(got['HV / VH phase difference'])], [0, 90], 1e-6)
    pick(panel.pol_view, 'ratios')
    panel.deactivate()

with p.step('analysis functions called from a script'):
    from GRIM_Backend.datasets.statistics_bands import band_statistics_dataset
    from GRIM_Backend.plotting import engineering_tools
    grid = RcsGrid.load(files[0])
    cut = engineering_tools.dataset_cut(grid, 'azimuth', elevation_index=EL0, frequency_index=F10, polarization='HH')
    agree('a cut read by a script', [cut.x, cut.power], [AZ, power(TARGETS[:, EL0, F10, HH])])
    roof = 10 - 2 * abs(np.arange(11.) - 5)         # a straight-sided peak, so every answer is exact
    got = engineering_tools.measure_trace(np.arange(11.), roof, level=4.)
    agree('crossings and 3 dB width of a straight-sided peak',
          [*got['crossings'], got['bandwidth']['width'], got['mean']], [2, 8, 3, roof.mean()])
    # Two of these sectors hold 0 and 360 deg, one direction that is stored twice.
    for start, stop in ((340, 20), (-30, 30), (60, 120)):
        out = band_statistics_dataset(grid, statistic='percentile', percentile=90, axes=('azimuth',),
                                      azimuth_band=(start, stop))
        p.value(f'P90 over {start} to {stop} deg: azimuths', out.azimuths)
        p.value(f'P90 over {start} to {stop} deg: power', out.power[0, EL0, :, VV])
    agree('P90 over 60 to 120 deg from a script', out.power[0, EL0, :, VV],
          np.percentile(power(TARGETS[15:31, EL0, :, VV]), 90, axis=0, method='inverted_cdf'))

# --- Plot Manipulation ----------------------------------------------------------------------------
with p.step('limits, fit, zoom and pan'):
    setup('targets', pol='VV', f=10., el=0., az=AZ[CLEAR])
    press('azimuth_rect')
    full = view()
    for name, number in dict(xmin=30, xmax=130, ymin=-20, ymax=10, xstep=25, ystep=5).items():
        getattr(w, f'spin_plot_{name}').setValue(number)
    agree('limits follow the number fields', view(), [[30, 130], [-20, 10]])
    agree('ticks follow the steps', np.r_[w.plot_ax.get_xticks(), w.plot_ax.get_yticks()],
          [30, 55, 80, 105, 130, -20, -15, -10, -5, 0, 5, 10])
    press('fit_x')
    agree('Fit X leaves y alone', view(), [full[0], [-20, 10]])
    press('fit_y')
    agree('Fit Y restores the full view', view(), full)
    mouse('scroll_event', 90., 0., step=1)
    agree('one scroll step zooms 1.2 times about the pointer', view(),
          [[90 + (v - 90) / 1.2 for v in full[0]], [v / 1.2 for v in full[1]]])
    press('fit_both')
    agree('Fit Both restores the full view', view(), full)
    switch('zoom_box', True)
    drag((50., -3.), (100., 6.))
    agree('zoom box shows the dragged box', view(), [[50, 100], [-3, 6]])
    agree('the number fields follow the zoom', [getattr(w, f'spin_plot_{name}').value() for name in (
        'xmin', 'xmax', 'ymin', 'ymax')], [50, 100, -3, 6], 1e-6)
    switch('pan', True)
    p.check('Pan turns the zoom box off', not w._plot_controls_by_tab['plotting']['zoom_box'].isChecked())
    drag((70., 0.), (80., 2.))
    agree('pan moves the view with the pointer', view(), [[40, 90], [-5, 4]])
    drag((80., 0.), (70., -2.), steps=20)           # a real drag has many steps; main moves only half as far then
    p.text('pan in 20 steps', 'the view follows the pointer' if np.allclose(view(), [[50, 100], [-3, 6]], atol=1e-6)
           else f'the view went to {np.round(view(), 3).tolist()} instead of [[50, 100], [-3, 6]]')
    for name, number in dict(xmin=40, xmax=90, ymin=-5, ymax=4).items():
        getattr(w, f'spin_plot_{name}').setValue(number)
    switch('pan', False)
    p.text('hover readout on a cut', hover(60., 1.))
    switch('auto_scale', False)
    choose(pol='HH')
    press('azimuth_rect')
    p.value('limits after replotting without Auto Scale', view())
    switch('auto_scale', True)
    press('azimuth_rect')
    p.value('limits after replotting with Auto Scale', view())
    w.chk_plot_legend.setChecked(False)
    legend = w.plot_ax.get_legend()
    p.check('Legend off hides the legend', legend is None or not legend.get_visible())
    w.chk_plot_legend.setChecked(True)
    w.chk_plot_grid_visible.setChecked(False)
    p.text('grid with Show Grid off', 'hidden' if not any(
        line.get_visible() for line in w.plot_ax.get_xgridlines()) else 'still drawn')
    w.chk_plot_grid_visible.setChecked(True)
    press('azimuth_polar')
    switch('zoom_box', True)
    mouse('button_press_event', 1., 0., button=MouseButton.LEFT)
    p.text('zoom box on a polar plot', w.status.currentMessage())
    switch('zoom_box', False)

with p.step('markers'):
    setup('targets', pol='VV', f=10., el=0., az=AZ[CLEAR])
    press('azimuth_rect')
    switch('markers', True)
    x, y = curves()[0]
    labels = lambda: '\n'.join(m['text'].get_text() for m in w._plot_markers)
    for i in (10, 20):
        for kind in ('button_press_event', 'button_release_event'):
            mouse(kind, x[i], y[i], button=MouseButton.LEFT)
    p.text('two markers', labels())
    w.plot_canvas.callbacks.process('key_press_event', KeyEvent('key_press_event', w.plot_canvas, 'right'))
    w.plot_canvas.callbacks.process('key_press_event', KeyEvent('key_press_event', w.plot_canvas, 'shift+right'))
    p.text('second marker moved by 1 and 10 samples', labels())
    truth = db(power(TARGETS[CLEAR, EL0, :, VV]))
    p.check('the marker reads its sample', f'x {x[31]:g} deg\ny {truth[31, F10]:.6g} dBsm' in labels(), labels())
    p.check('the marker difference', f'{x[31] - x[10]:+g}, {truth[31, F10] - truth[10, F10]:+.4g}' in labels(),
            labels())
    choose(f=11.)
    press('azimuth_rect')
    p.text('markers after replotting at 11 GHz', labels())
    p.check('markers read the new curve', f'{truth[31, 60]:.6g} dBsm' in labels(), labels())
    w._clear_plot_markers()
    switch('markers', False)

# --- stepping through a parameter -----------------------------------------------------------------
def slide(steps=1, repaint=False):
    """Press Next on the parameter slider and wait for each plot, then a moment as a person does.

    A repaint within 40 ms after the click puts the slider back on main, so the click is lost."""
    bar, known = w.plot_slider, len(p.problems)
    for _ in range(steps):
        quiet = time.time() + .15
        p.pump(lambda: time.time() > quiet)
        bar.btn_next.click()
        if repaint:
            w.plot_canvas.draw()
        p.pump(lambda: len(p.problems) > known or not (
            bar._debounce.isActive() or getattr(w, '_slider_request', None)), what='the slider')


def export_sweep(stride):
    """Export every so many slider positions as images. Return the manifest."""
    folder = p.work / f'sweep {len(list(p.work.glob("sweep *")))}'
    folder.mkdir()
    p.files.append(folder)

    def every(dialog):
        dialog.stride.setValue(stride)
        dialog.accept()
        return dialog.result()

    p.on_dialog['SweepExportDialog'] = every
    known = len(p.problems)
    w.plot_slider.btn_export.click()
    p.pump(lambda: w._sweep_export is None or len(p.problems) > known, what='the sweep export')
    hangs = w._sweep_export is not None             # an error can leave the export waiting for ever
    if hangs:
        w._sweep_export.cancel()
    for box in w.findChildren(QMessageBox):         # the closing message, which does not block
        box.close()
    p.pump()
    made = next(folder.iterdir())
    manifest = json.loads((made / 'manifest.json').read_text(encoding='utf-8'))
    manifest['status'] = 'never finished' if hangs else manifest['status']
    manifest['images'] = [imread(made / frame['file'])[..., :3] for frame in manifest['frames']]
    return manifest


def frames(manifest):
    """One line for each exported frame."""
    return '\n'.join(f"{f['label']}: rows {f['sample_rows']}, bounds {f['bounds']}" for f in manifest['frames'])


with p.step('parameter slider and sweep export'):
    setup('targets', pol='VV', f=10., el=0., az=AZ[CLEAR])
    press('azimuth_rect')
    switch('slider', True)
    bar = w.plot_slider
    p.pump()
    p.text('slider at 10 GHz', f'{bar.value_label.text()} | {bar.sequence_note.text()}')
    slide(3)
    record('cut three slider steps on')
    p.text('slider three steps on', bar.value_label.text())
    agree('the slider draws the next samples', curves()[0][1], db(power(TARGETS[CLEAR, EL0, F10 + 3, VV])))
    slide(repaint=True)
    # 0 or 1 by chance, so it is only noted in the log.
    print('slider rows moved by a click with a repaint right after it:', w.list_freq.row(w.list_freq.selectedItems()[0]) - F10 - 3)
    choose(f=float(F[F10 + 3]))
    press('azimuth_rect')
    done = export_sweep(40)
    p.text('sweep export', ' '.join(str(done[key]) for key in ('status', 'plot_mode', 'axis', 'unit', 'datasets')))
    p.text('sweep export frames', frames(done))
    agree('the export covers every fortieth frequency', [f['bounds'] for f in done['frames']],
          np.stack([F[::40]] * 2, 1))
    agree('the selection is restored after the export', curves()[0][1], db(power(TARGETS[CLEAR, EL0, F10 + 3, VV])))
    p.value('exported frame sizes', [i.shape for i in done['images']])
    choose(f=10.)
    press('azimuth_rect')
    w.plot_figure.savefig(p.work / 'direct.png', dpi=w.plot_figure.dpi)
    direct = imread(p.work / 'direct.png')[..., :3]
    p.check('an exported frame is the plot of its frequency',
            np.array_equal(done['images'][1][:direct.shape[0]], direct))
    switch('hold', True)
    slide(2)
    agree('under Hold the slider replaces only its own curve', [y for _, y in curves()],
          db(power(TARGETS[CLEAR, EL0][:, [F10, F10 + 2], VV])).T)
    switch('hold', False)
    pick(bar.combo_axis, 'azimuth')
    p.text('slider on the plotted axis', bar.sequence_note.text())
    pick(bar.combo_axis, 'elevation')
    slide()
    p.text('elevation slider', bar.value_label.text())
    agree('the slider steps through elevation', curves()[0][1], db(power(TARGETS[CLEAR, 2, F10 + 2, VV])))
    pick(bar.combo_axis, 'frequency')

    # VV was never measured at 9 GHz, so the list shows eight of the nine frequencies.
    setup('holes', pol='VV', f=8., el=0., az=AZ5)
    press('azimuth_rect')
    p.pump()
    told = [bar.sequence_note.text()]

    def play():
        for position in (1, 2, bar.slider.maximum()):
            bar.slider.setValue(position - 1)       # Next then moves to the wanted position
            slide()
            told.append(f'{bar.value_label.text()} draws {w.plot_ax.get_legend().get_texts()[0].get_text()}')

    told.append(errors_of(play))
    p.text('slider over a list without 9 GHz', '\n'.join(told))
    bar.btn_prev.click()                            # one good move clears what a failed one left behind
    p.pump(lambda: not bar._debounce.isActive(), what='the slider')
    choose(f=9.5)
    press('azimuth_rect')
    done = {}
    fault = errors_of(lambda: done.update(export_sweep(4)))
    p.text('sweep export over a list without 9 GHz', f"{done['status']}: {fault}\n{frames(done)}")
    p.value('frequency selected after that export', w.list_freq.coordinate_values()[w.list_freq.selected_rows()[0]])
    switch('slider', False)

# --- drawing on a plot ----------------------------------------------------------------------------
with p.step('overlay and ruler on an image'):
    from GRIM_Backend.plotting.overlay_data import read_overlay_points, transform_points
    setup('point', pol='VV', f=POINT_F, el=0., az=POINT_AZ)
    press('az_vs_range', 'isar')
    press('measure', 'isar')
    for x, y in ((-20., 5.), (30., -7.5)):
        mouse('button_press_event', x, y, button=MouseButton.LEFT)
    ruler = w.inline_analysis.image_measurement
    p.text('ruler from (-20 deg, 5 in) to (30 deg, -7.5 in)', '\n'.join(' | '.join(map(str, r)) for r in ruler.rows))
    agree('ruler separations', [float(r[1]) for r in ruler.rows if 'separation' in r[0]], [50, 12.5], 1e-6)
    w.inline_analysis.deactivate()

    overlays = w.spatial_overlays
    outline = np.array([[-20, 0], [20, 0], [20, 10], [np.nan, np.nan], [40, -5], [50, 5]])
    (p.work / 'outline.csv').write_text('x,y\n-20,0\n20,0\n20,10\n\n40,-5\n50,5\n')

    def in_centimeters(dialog):
        [c for c in dialog.findChildren(QComboBox) if c.findText('cm') >= 0][0].setCurrentText('cm')
        return dialog.DialogCode.Accepted

    p.on_dialog['QDialog'] = in_centimeters
    p.files.append(p.work / 'outline.csv')
    overlays.load_file()
    p.text('overlay loaded', w.status.currentMessage())
    drawn_points = lambda: np.stack([overlays.active.artist.get_xdata(), overlays.active.artist.get_ydata()], 1)
    agree('overlay lengths in cm are drawn in inches', drawn_points(), outline * [1, 1 / 2.54])
    overlays.edit_overlay()
    overlays.transform_dialog.translation[1].setText('2')
    overlays.transform_dialog.mirror_y.setChecked(True)
    overlays.transform_dialog.accept()
    p.pump()
    moved = outline * [1, 1 / 2.54]                 # flipped about the middle of its bounds, then raised 2 in
    moved[:, 1] = np.nanmin(moved[:, 1]) + np.nanmax(moved[:, 1]) - moved[:, 1] + 2
    agree('overlay flipped and moved', drawn_points(), moved)
    overlays.measure_between((overlays.active, 0), (overlays.active, 2))
    p.text('distance between two overlay points', overlays.measure_label.text())
    p.files.append(p.work / 'saved.xy')
    overlays.save_xy()
    p.text('saved overlay', (p.work / 'saved.xy').read_text(encoding='utf-8'))
    agree('the saved overlay reads back', read_overlay_points(p.work / 'saved.xy'), moved)
    overlays.remove_active()
    # Complex numbers turn toward +y: mirror about x = 5, turn 30 deg about (5, 5), then shift.
    arm = (5 - outline[:, 0]) + 1j * (outline[:, 1] - 5)
    spun = arm * np.exp(1j * np.radians(30)) + (5 + 5j) + (1 + 2j)
    agree('mirror, turn 30 deg about (5, 5) and shift by (1, 2)', transform_points(
        outline, angle_deg=30, offset=(1, 2), pivot=(5, 5), mirror_x=True), np.stack([spun.real, spun.imag], 1))

with p.step('appearance'):
    setup('scaled', 'targets', pol='VV', f=10., el=0., az=AZ)
    press('azimuth_rect')
    first, colors = curves(), {}
    themes = w._application_palette_actions
    start = [name for name, action in themes.items() if action.isChecked()]
    for name in [name for name in themes if name not in start] + start:
        themes[name].trigger()
        p.pump()
        legend = w.plot_ax.get_legend().get_texts()[0]
        colors[name] = [to_hex(c) for c in (
            w.plot_ax.get_facecolor(), w.plot_ax.xaxis.label.get_color(), legend.get_color())]
    p.text('plot background, axis text and legend text of each theme',
           '\n'.join(f'{name}: {found}' for name, found in colors.items()))
    brightness = lambda c: np.dot(to_rgb(c), [.21, .72, .07])
    p.check('every theme keeps text apart from its background', all(
        abs(brightness(ground) - brightness(c)) > .4 for ground, *texts in colors.values() for c in texts), colors)
    p.check('a theme change keeps the curves', all(np.array_equal(a, b) for a, b in zip(first, curves())))
    key = w._dataset_plot_key(dict(w._selected_datasets())['scaled'])
    w._set_dataset_plot_style([key], color='#112233', linewidth=3., linestyle='--')
    p.text('line style after an edit', '\n'.join(
        f'{to_hex(line.get_color())} {line.get_linewidth():g} {line.get_linestyle()}' for line in w.plot_ax.lines))
    w._remove_plot_dataset(key)
    p.value('curves left after removing one dataset', len(curves()))
    agree('the other dataset stays', curves()[0], [AZ, db(power(TARGETS[:, EL0, F10, VV]))])
    w._set_dataset_plot_style([key])
    p.files.append(p.work / 'plot.png')
    w._export_plot()
    p.text('exported plot', w.status.currentMessage())
    p.value('exported plot size', imread(p.work / 'plot.png').shape)
    select('targets')
    choose(f=[9., 10., 11.])
    switch('pbp', True)
    for fill in ('heatmap_rcs', 'heatmap_density'):
        w.pbp_fill_mode = fill
        press('azimuth_rect')
        record(f'point-by-point band, {fill}', thin=2)
    w.pbp_fill_mode = 'solid'

# --- replotting on its own ------------------------------------------------------------------------
def settled():
    """Wait for the plot that Auto Plot makes after a selection changes."""
    p.pump()
    p.pump(lambda: not w._autoplot_timer.isActive(), what='Auto Plot')
    drawn()


with p.step('Auto Plot'):
    setup('targets', pol='VV', f=10., el=0., az=AZ)
    press('azimuth_rect')
    switch('auto_plot', True)
    choose(f=11.)
    settled()
    agree('Auto Plot follows the selection', curves()[0][1], db(power(TARGETS[:, EL0, 60, VV])))
    shown = lambda: [t.get_text().split(' | ')[0] for t in getattr(w.plot_ax.get_legend(), 'texts', [])]
    select('scaled', 'targets')
    settled()
    p.text('Auto Plot with scaled and targets selected draws', shown())
    flags = QItemSelectionModel.SelectionFlag
    w.table.selectionModel().select(row_of('scaled'), flags.Deselect | flags.Rows)
    settled()
    p.text('Auto Plot with scaled deselected draws', shown())
    select()
    settled()
    p.text('Auto Plot with nothing selected draws', shown())
    switch('auto_plot', False)

with p.step('a selection large enough for the background worker'):
    setup('fine', pol='VV', f=FINE_F, el=0., az=FINE_AZ)
    w._plot_waterfall()
    p.text('waterfall of 115,560 samples is prepared', 'in the background' if w._ordinary_plot_pending else 'at once')
    drawn()
    record('waterfall of 115,560 samples', thin=8)
    agree('large waterfall', image()[0], db(power(FINE[:, 0, :, 0])).T)
    press('frequency')
    record('median over 360 azimuths', thin=4)
    agree('large median', curves()[0], [FINE_F, db(np.median(power(FINE[:, 0, :, 0]), 0))])
    w._plot_cdf()
    drawn()
    record('CDF of 115,560 samples', thin=8)

with p.step('close'):
    w.close()
    p.pump()

p.finish()
