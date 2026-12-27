"""UPD-135: the analysis pages keep the chosen datasets, channel and place, in the real window.

    WORK=EMPTY_FOLDER PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python kept_choices.py PICTURES [PART ...]

Six files that differ in channels, units, azimuth numbering, steps and elevations. Their field follows a formula, so each
drawn curve shows which dataset, channel and direction it holds. A model of its own says what should be shown.

each     every file as dataset A, for places near the seam, between the steps, and on the steps, in every view
options  places, channels and datasets chosen in Options, then another A, Update, another view, another page, another axis
update   datasets that leave the selection, come back, are renamed, removed, or have the same name
auto     the same while plots follow the lists by themselves
edited   dataset A or the active dataset is changed or replaced while the page is open
hold     another dataset B, A, channel, or place adds a curve, and the same again does not
random=N N random steps (SEED in the environment); follow=N the same while plots follow the lists by themselves
"""
import os
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
helpers = HERE.parent / 'UPD-024_to_028' / 'window.py'
exec(compile(helpers.read_text(encoding='utf-8'), str(helpers), 'exec'))
from PySide6.QtCore import Qt
pictures = Path(sys.argv[1])
pictures.mkdir(exist_ok=True)
parts = sys.argv[2:] or ['each', 'options', 'update', 'auto', 'edited', 'hold', 'random=150']
errors, bad = [], 0
sys.excepthook = lambda *all_of_it: errors.append(''.join(traceback.format_exception(*all_of_it))[-900:])
GHZ = np.linspace(8., 12., 21)
ALL = 'HH', 'HV', 'VH', 'VV'


def say(right, text):
    global bad
    bad += not right
    print('right' if right else 'WRONG', text, flush=True)


def value(number, azimuth, elevation, ghz, channel):
    """The field of file ``number``: its size and its phase say where and what it is."""
    a, c = np.radians(azimuth), ALL.index(channel)
    size = 10. ** ((3. * number + 2.1 * np.cos(a) + 1.3 * np.sin(2. * a + .4) + .11 * elevation + .8 * c + .5 * np.sin(3. * ghz)) / 20.)
    metres = .02 + .004 * number + (.003 * c + .002 * np.cos(a) + .0004 * elevation) * (1. + .3 * number)       # A - B shows the place, too.
    return size * np.exp(4j * np.pi * ghz / .299792458 * metres)


class File:
    def __init__(self, number, name, azimuths, elevations, ghz, channels, angle='deg', frequency='GHz'):
        self.number, self.name, self.channels = number, name, channels
        self.axes = dict(azimuth=np.asarray(azimuths, float), elevation=np.asarray(elevations, float), frequency=np.asarray(ghz, float))
        self.units = dict(azimuth=angle, elevation=angle, frequency=frequency)
        self.grid = self.build()

    def scale(self, axis):
        return {'deg': 1., 'rad': np.pi / 180., 'GHz': 1., 'MHz': 1000.}[self.units[axis]]

    def build(self):
        az, el, f = (self.axes[name] for name in ('azimuth', 'elevation', 'frequency'))
        field = np.stack([value(self.number, az[:, None, None], el[None, :, None], f[None, None, :], channel) for channel in self.channels], axis=-1)
        return RcsGrid(*(self.axes[name] * self.scale(name) for name in ('azimuth', 'elevation', 'frequency')), list(self.channels), rcs=field, units=dict(self.units))

    def text(self, axis, row, digits=9):
        return f'{axis}={self.axes[axis][row] * self.scale(axis):.{digits}g} {self.units[axis]}'


def make_files():
    return [File(0, 'turn', np.arange(0., 360., 10.), [0., 5.], GHZ, ALL),
            File(1, 'signed', np.arange(-180., 180., 10.), [5., 0., 10.], GHZ, ('VV', 'VH', 'HH', 'HV'), frequency='MHz'),
            File(2, 'coarse', np.arange(5., 365., 20.), [5.], GHZ, ('HV', 'VH')),
            File(3, 'radians', np.arange(-180., 181., 5.), [-5., 0., 5.], GHZ, ('HH', 'VV'), angle='rad'),
            File(4, 'closed', np.arange(0., 361., 15.), [0., 10.], GHZ[::2] + .1, ('VV', 'HH')),
            File(5, 'cut', [0.], [0.], GHZ, ('VV',))]


window = open_window(1500, 900)
files = [File(0, 'first', [0., 1.], [0.], GHZ, ALL)]
add(window, files[0].grid, 'first')
window.table.selectRow(0)
settle(window, .2)
button(window, 'phase_analysis').click()        # The page is made when it is opened for the first time.
settle(window, .3)
analysis = window.inline_analysis


def calm(longest=10.):
    end = time.monotonic() + longest
    while time.monotonic() < end:
        app.processEvents()
        if not (analysis._analysis_runner.busy or window._background_job_active() or getattr(window, '_ordinary_plot_pending', False)):
            break
        time.sleep(.004)
    settle(window, .05)


def button_(name):
    return button(window, name)


def begin(auto=False):
    """New rows with the six files, and the page Magnitude + phase."""
    window.table.setRowCount(0)
    settle(window, .05)
    files[:] = make_files()
    for row, file in enumerate(files):
        add(window, file.grid, file.name)
        file.grid = window.table.item(row, 0).data(Qt.UserRole)
    window.btn_auto_plot.setChecked(auto)
    hold(False)
    settle(window, .1)


def hold(on):
    window.btn_hold.setChecked(on)


def of(grid):
    return next(file for file in files if file.grid is grid)


def rows_of(names):
    return [row for name in names for row in range(window.table.rowCount()) if window.table.item(row, 0).text() == name]


def select(*names):
    window.table.clearSelection()
    for row in rows_of(names):
        window.table.selectionModel().select(window.table.model().index(row, 0), QItemSelectionModel.Select | QItemSelectionModel.Rows)
    calm()


def listing_of(name):
    return {'azimuth': window.list_az, 'elevation': window.list_elev, 'frequency': window.list_freq, 'polarization': window.list_pol}[name]


def picked(name):
    """The samples of the active dataset that are chosen in its list, which can have another order than the file."""
    active = of(window.active_dataset)
    texts = [index.data() for index in listing_of(name).selectedIndexes()]
    if name == 'polarization':
        return sorted(active.channels.index(text) for text in texts)
    values = active.axes[name] * active.scale(name)
    return sorted(int(np.argmin(np.abs(values - float(text.split()[0])))) for text in texts)


def parameters(**rows):
    """Samples of the active dataset, by their number in the file, or a channel by its name."""
    for name, row in rows.items():
        listing, active = listing_of(name), of(window.active_dataset)
        texts = [listing.item(each).text() for each in range(listing.count())]
        listing.clearSelection()
        if row == 'all':
            where = range(len(texts))
        elif name == 'polarization':
            where = [texts.index(row if isinstance(row, str) else active.channels[row])]
        else:
            where = [int(np.argmin([abs(float(text.split()[0]) - active.axes[name][row] * active.scale(name)) for text in texts]))]
        for each in where:
            listing.item(each).setSelected(True)
    calm()


def page(name, view=None):
    button_({'phase': 'phase_analysis', 'polarization': 'polarization', 'measure': 'measure'}[name]).click()
    calm()
    if view is not None:
        show(view)


def show(view):
    views = analysis.phase_view if analysis.phase_view.findText(view) >= 0 else analysis.pol_view
    views.setCurrentIndex(views.findText(view))
    calm()


def choose(combo, text):
    row = combo.findText(text)
    assert row >= 0, f'{text!r} is not in {[combo.itemText(n) for n in range(combo.count())][:6]}'
    combo.setCurrentIndex(row)
    calm()


def update():
    analysis.refresh_button.click()
    calm()


class Model:
    """What should be shown, from what was done. It knows the files by their grids and works in degrees and GHz."""

    def __init__(self):
        self.a = self.b = self.chosen_a = None
        self.channels = {'A': 'HH', 'B': 'VV'}
        self.places = {}

    def update(self):
        """What Update does: the selected datasets, and the place in the parameter lists."""
        self.datasets = [of(grid) for _, grid in window._selected_datasets()]
        active = of(window.active_dataset)
        self.places = {}
        for name in 'azimuth', 'elevation', 'frequency':
            rows = picked(name)
            if rows:
                self.places[name] = active.axes[name][rows[0]], active.text(name, rows[0], 12)
        rows = picked('polarization')
        if rows:
            self.places['polarization'] = active.channels[rows[0]], active.channels[rows[0]]
        if self.chosen_a not in self.datasets:
            self.chosen_a = None
        self.a = self.chosen_a or self.datasets[0]
        if len(self.datasets) > 1 and (self.b not in self.datasets or self.b is self.a):
            self.b = next(file for file in self.datasets if file is not self.a)
        elif len(self.datasets) == 1:
            pass         # B is remembered until there is another one.

    def dataset_a(self, file):
        self.a = self.chosen_a = file

    def dataset_b(self, file):
        self.b = file

    def place(self, name, row):
        """Chosen in Options, on dataset A."""
        self.places[name] = (self.a.channels[row],) * 2 if name == 'polarization' else (self.a.axes[name][row], self.a.text(name, row, 12))

    def shown(self, axis):
        """The rows of A that may be shown on each axis, and what the line above the plot has to say."""
        rows, missing = {}, []
        for name in 'azimuth', 'elevation', 'frequency', 'polarization':
            if name == 'polarization':
                wanted, text = self.places.get(name, (self.a.channels[0],) * 2)
                found = [n for n, channel in enumerate(self.a.channels) if channel == wanted]
                rows[name] = found or [0]
                if not found:
                    missing.append((text, self.a.channels[0]))
                continue
            values = self.a.axes[name]
            wanted, text = self.places.get(name, (values[0], self.a.text(name, 0, 12)))
            away = np.abs((values - wanted + 180.) % 360. - 180.) if name == 'azimuth' else np.abs(values - wanted)
            rows[name] = [int(n) for n in np.flatnonzero(away < away.min() + 1e-9)]
            if away.min() > 1e-9 and name != axis:
                missing.append((text, [self.a.text(name, n, 12) for n in rows[name]]))      # As in the list in Options.
        return rows, missing


model = Model()


def title():
    return window.plot_figure.axes[0].get_title()


def drawn(axes=0):
    """The curves of a panel, of the newest drawing last."""
    return [line for line in window.plot_figure.axes[axes].lines if not str(line.get_label()).startswith('_')]


def near(x, y, wantx, wanty, turn=None):
    x, y = np.asarray(x, float), np.asarray(y, float)
    keep = np.isfinite(x) & np.isfinite(y)
    x, y = x[keep], y[keep]
    if len(x) != len(wantx):
        return False
    order, other = np.argsort(x), np.argsort(wantx)
    away = y[order] - np.asarray(wanty)[other]
    if turn:
        away = (away + turn / 2.) % turn - turn / 2.
    return bool(np.abs(x[order] - np.asarray(wantx)[other]).max() < 1e-6 * max(1., np.abs(wantx).max()) and np.abs(away).max() < 1e-3)


def rules():
    """What is wrong with the page as it is now."""
    wrong = list(errors)
    errors.clear()
    axis = analysis.axis_combo.currentData()
    if analysis.dataset_combo.currentText() != model.a.name:
        wrong.append(f'dataset A is {analysis.dataset_combo.currentText()!r}, not {model.a.name!r}')
    several = len(model.datasets) > 1
    if several and analysis.reference_combo.currentText() != model.b.name:
        wrong.append(f'dataset B is {analysis.reference_combo.currentText()!r}, not {model.b.name!r}')
    rows, missing = model.shown(axis)
    index = {name: analysis.fixed[name].currentIndex() for name in rows}
    for name in rows:
        if name != axis and index[name] not in rows[name]:
            wrong.append(f'{name} is {analysis.fixed[name].currentText()!r}, not one of {rows[name]}')
    if wrong:
        return wrong
    file, said = model.a, analysis.summary.text()
    view = {'phase': analysis.phase_view, 'polarization': analysis.pol_view}.get(analysis.active_key)
    view = view.currentData() if view is not None else 'measure'
    place = {name: file.axes[name][index[name]] for name in ('azimuth', 'elevation', 'frequency')}
    channel = file.channels[index['polarization']]
    whole = not (file.grid is analysis._snapshot_dataset and analysis._selected_sweep_preference)
    taken = file.axes[axis] if whole or not swept() else file.axes[axis][swept()]
    native = taken * file.scale(axis)

    def curve(of_, channel_):
        at = {**place, axis: taken}
        return value(of_.number, at['azimuth'], at['elevation'], at['frequency'], channel_) * np.ones(len(taken))
    level = lambda field: 20. * np.log10(np.abs(field))
    failed = 'Analysis unavailable' in said
    # The line above the plot
    if not failed:
        note = said.split(': this is ')[0] if ' has no ' in said else ''
        want = missing if analysis.active_key != 'polarization' else [each for each in missing if isinstance(each[1], list)]
        if analysis.active_key == 'measure' and analysis.trace_combo.currentData() is not None:
            want = []         # It measures a curve of the plot.
        if bool(note) != bool(want):
            wrong.append(f'the line says {said[:120]!r}, and missing are {want}')
        for text, instead in want:
            if text not in said or not any(each in said for each in ([instead] if isinstance(instead, str) else instead)):
                wrong.append(f'the line says {said[:140]!r}, without {text!r} and {instead!r}')
    where = ', '.join(file.text(name, index[name]) for name in ('azimuth', 'elevation', 'frequency') if name != axis)
    if analysis.active_key == 'phase' and view in ('phase', 'slope', 'residual', 'iq'):
        second = (model.b if several else file) if view == 'residual' else None        # A minus itself, if it is alone
        if view == 'residual':
            can = channel in second.channels and all(
                np.any((np.abs((second.axes[name] - place[name] + 180.) % 360. - 180.) if name == 'azimuth' else np.abs(second.axes[name] - place[name])) < 1e-9)
                for name in place if name != axis)
            common = [n for n, each in enumerate(taken) if np.any(
                (np.abs((second.axes[axis] - each + 180.) % 360. - 180.) if axis == 'azimuth' else np.abs(second.axes[axis] - each)) < 1e-9)]
            if not can:
                return wrong if failed else [*wrong, f'nothing can be compared, but it says {said[:100]!r}']
            if not common:         # The plot is empty then, and Results says "Common / usable samples 0 / 0".
                points = len(drawn()[-1].get_xdata()) if drawn() else 0        # Without a curve since UPD-140
                return wrong if not failed and not points else [*wrong, f'nothing in common, but {points} points: {said[:100]!r}']
        if view == 'slope' and axis != 'frequency':
            return wrong if failed else [*wrong, 'a slope over another axis']
        if failed:
            return [*wrong, f'{said[:200]!r}']
        if view != 'iq' and f'{file.name} | {channel} | {where}' not in title().replace('\n', ' '):
            wrong.append(f'the title is {title()!r}, not {file.name} | {channel} | {where}')
        if view == 'phase':
            line = drawn()[-1]
            if not near(line.get_xdata(), line.get_ydata(), native, level(curve(file, channel))):
                wrong.append('the level curve holds other values')
            phase = np.degrees(np.angle(curve(file, channel)))
            if not any(near(line.get_xdata(), line.get_ydata(), native, phase, 360.) for line in drawn(1)):
                wrong.append('the phase curve holds other values')
        elif view == 'residual':
            line = drawn()[-1]
            phase = np.degrees(np.angle(curve(file, channel) * curve(second, channel).conj()))
            if not near(line.get_xdata(), line.get_ydata(), native[common], phase[common], 360.):
                wrong.append('the residual holds other values')
        elif view == 'iq':
            points = np.concatenate([np.column_stack((line.get_xdata(), line.get_ydata())) for line in window.plot_figure.axes[0].lines if len(line.get_xdata()) > 2] or [np.empty((0, 2))])
            field = curve(file, channel)
            found = points[:, 0] + 1j * points[:, 1]
            if len(found) and np.abs(field[:, None] - found[None, :]).min(axis=1).max() > 1e-4 * np.abs(field).max():
                wrong.append('the trajectory holds other values')
    elif analysis.active_key == 'polarization':
        if failed:
            have = set(file.channels)
            needed = {'ratios': [{'HH', 'VV'}, {'HH', 'HV'}, {'VV', 'VH'}], 'reciprocity': [{'HV', 'VH'}], 'phase': []}[view]
            return wrong if needed and not any(pair <= have for pair in needed) else [*wrong, f'{said[:200]!r}']
        if file.name not in title():
            wrong.append(f'the title is {title()!r}, without {file.name}')
        for line in drawn():
            channel_ = next((each for each in ALL if str(line.get_label()).endswith(each)), None)
            if line.get_label().startswith(file.name) and channel_ is not None and getattr(line, '_grim_cut_key', (None,))[-1] == tuple(index.values()):
                if not near(line.get_xdata(), line.get_ydata(), native, level(curve(file, channel_))):
                    wrong.append(f'the level curve {line.get_label()} holds other values')
        if view == 'phase':
            both = [next((each for each in (model.channels[which], usual) if each in file.channels),
                         file.channels[min(len(file.channels) - 1, int(which == 'B'))]) for which, usual in (('A', 'HH'), ('B', 'VV'))]
            if [analysis.pol_a.currentText(), analysis.pol_b.currentText()] != both:
                wrong.append(f'channels {analysis.pol_a.currentText()} and {analysis.pol_b.currentText()}, not {both}')
    elif analysis.active_key == 'measure' and analysis.trace_combo.currentData() is None and not failed:
        line = drawn()[-1]
        if not near(line.get_xdata(), line.get_ydata(), native, level(curve(file, channel))):
            wrong.append('the measured curve holds other values')
        if f'{file.name} | {channel} | {where}' not in title().replace('\n', ' '):
            wrong.append(f'the title is {title()!r}, not {file.name} | {channel} | {where}')
    return wrong


def swept():
    """The rows of the cut's axis that were chosen in the lists when Update was pressed."""
    return list(analysis._sweep_snapshot.get(analysis.axis_combo.currentData(), ()))


def check(what, picture=None):
    wrong = rules()
    say(not wrong, f'{what}: {title()!r} | {analysis.summary.text()[:110]!r}' + ''.join(f'; {each}' for each in wrong[:4]))
    if picture or wrong:
        window.grab().save(str(pictures / f'{picture or "WRONG " + what}.png'.replace('/', '-').replace(':', '')[:100]))
    return not wrong


VIEWS = 'Magnitude + phase', 'I/Q trajectory', 'Phase residual A − B', 'Frequency phase-slope fit'
POLS = 'Channel strengths / ratios', 'HV / VH reciprocity', 'Channel phase difference'


def each():
    begin()
    for active, rows in (('turn', dict(azimuth=34, elevation=1, polarization='VV')), ('signed', dict(azimuth=0, elevation=2, polarization='VH')),
                         ('radians', dict(azimuth=72, elevation=0, polarization='VV')), ('closed', dict(azimuth=24, elevation=1, polarization='HH')), ('cut', {})):
        select(active, *(file.name for file in files if file.name != active))
        assert of(window.active_dataset).name == active, of(window.active_dataset).name
        parameters(frequency='all', **rows)
        page('phase', VIEWS[0])
        model.update()
        for file in files:
            choose(analysis.dataset_combo, file.name)
            model.dataset_a(file)
            for view in VIEWS:
                show(view)
                check(f'{active} is active, A is {file.name}, {view}', picture='coarse in place of turn' if (active, file.name, view) == ('turn', 'coarse', VIEWS[0]) else None)
            show(VIEWS[0])
            for axis in 'Azimuth', 'Elevation', 'Frequency':
                choose(analysis.axis_combo, axis)
                check(f'{active} is active, A is {file.name}, over {axis}')
        choose(analysis.dataset_combo, active)
        model.dataset_a(next(file for file in files if file.name == active))
        page('polarization', POLS[0])
        model.update()
        for file in files:
            choose(analysis.dataset_combo, file.name)
            model.dataset_a(file)
            for view in POLS:
                show(view)
                check(f'{active} is active, A is {file.name}, {view}')
        page('measure')
        model.update()
        analysis.trace_combo.setCurrentIndex(0)
        calm()
        for file in files:
            choose(analysis.dataset_combo, file.name)
            model.dataset_a(file)
            check(f'{active} is active, A is {file.name}, Measure')
        model.dataset_a(next(file for file in files if file.name == active))
        choose(analysis.dataset_combo, active)


def file_(name):
    return next(file for file in files if file.name == name)


def options():
    begin()
    select('turn', 'signed', 'coarse', 'radians')
    parameters(frequency='all', azimuth=34, elevation=1, polarization='VV')
    page('phase', VIEWS[0])
    model.update()
    check('first drawing')
    for name, wanted in (('signed', 'azimuth'), ('radians', 'elevation'), ('turn', 'polarization')):
        choose(analysis.dataset_combo, name)
        model.dataset_a(file_(name))
        row = {'azimuth': 3, 'elevation': 1, 'polarization': 0}[wanted]
        analysis.fixed[wanted].setCurrentIndex(row)
        calm()
        model.place(wanted, row)
        check(f'{wanted} chosen in Options on {name}')
        for other in 'coarse', 'turn', 'signed', 'radians':
            choose(analysis.dataset_combo, other)
            model.dataset_a(file_(other))
            check(f'... and then A is {other}')
    # A place chosen in Options on a dataset that shows another one than the lists have.
    choose(analysis.dataset_combo, 'coarse')
    model.dataset_a(file_('coarse'))
    analysis.fixed['azimuth'].setCurrentIndex(2)
    calm()
    model.place('azimuth', 2)
    check('azimuth chosen on coarse')
    choose(analysis.dataset_combo, 'turn')
    model.dataset_a(file_('turn'))
    check('... and the nearest one of turn')
    for view in VIEWS[1:]:
        show(view)
        check(f'... in {view}')
    page('polarization', POLS[2])
    model.update()
    check('another page takes the lists again')
    for combo, which, channel in ((analysis.pol_a, 'A', 'VH'), (analysis.pol_b, 'B', 'HV')):
        choose(combo, channel)
        model.channels[which] = channel
        check(f'channel {which} is {channel}')
    for other in 'signed', 'coarse', 'radians', 'turn':
        choose(analysis.dataset_combo, other)
        model.dataset_a(file_(other))
        check(f'... and then A is {other}')
    update()
    model.update()
    check('... and Update')
    parameters(azimuth=5)
    update()
    model.update()
    check('another azimuth in the lists')
    choose(analysis.pol_a, 'HH')
    choose(analysis.pol_b, 'VV')
    model.channels.update(A='HH', B='VV')
    check('the usual channels again')


def updates():
    begin()
    select('turn', 'signed', 'coarse', 'radians')
    parameters(frequency='all', azimuth=0, elevation=0, polarization=0)
    page('phase', VIEWS[0])
    model.update()
    check('A and B are the first two')
    choose(analysis.dataset_combo, 'radians')
    model.dataset_a(file_('radians'))
    choose(analysis.reference_combo, 'turn')
    model.dataset_b(file_('turn'))
    for what in 'Update', 'and again':
        update()
        model.update()
        check(f'{what} keeps both')
    page('polarization')
    model.update()
    check('another page keeps both')
    page('phase')
    model.update()
    check('... and back')
    window.table.item(rows_of(['radians'])[0], 0).setText('a new name')
    file_('radians').name = 'a new name'
    calm()
    update()
    model.update()
    check('a new name')
    select('signed', 'turn', 'a new name')
    update()
    model.update()
    check('selected in another order')
    choose(analysis.reference_combo, 'a new name')
    model.dataset_b(file_('a new name'))
    check('B is A')
    update()
    model.update()
    check('... Update chooses another B')
    select('coarse', 'signed')
    update()
    model.update()
    check('without the chosen A')
    select('signed', 'coarse', 'turn', 'a new name')
    update()
    model.update()
    check('all again: A is the first one')
    choose(analysis.dataset_combo, 'turn')
    model.dataset_a(file_('turn'))
    select('turn')
    update()
    model.update()
    check('only A')
    select('coarse', 'turn', 'signed')
    update()
    model.update()
    check('and others again')
    # Two rows with the same name
    window.table.item(rows_of(['coarse'])[0], 0).setText('signed')
    file_('coarse').name = 'signed'
    calm()
    first = window.table.item(rows_of(['signed'])[0], 0).data(Qt.UserRole), window.table.item(rows_of(['signed'])[1], 0).data(Qt.UserRole)
    select('turn', 'signed')
    update()
    model.update()
    check('two of the same name')
    for row in range(analysis.dataset_combo.count()):
        analysis.dataset_combo.setCurrentIndex(row)
        calm()
        model.dataset_a(of(analysis._datasets[row][1]))
        check(f'... number {row} is A')
        update()
        model.update()
        check(f'... number {row} is A after Update')
        say(of(analysis._datasets[analysis.dataset_combo.currentIndex()][1]) is model.a, f'... and it is the same one: {model.a.number}')
    # The chosen A is taken out of the table.
    row = next(row for row in range(window.table.rowCount()) if window.table.item(row, 0).data(Qt.UserRole) is model.a.grid)
    window.table.clearSelection()
    window.table.selectRow(row)
    calm()
    window._delete_selected_datasets() if hasattr(window, '_delete_selected_datasets') else window.table.removeRow(row)
    calm()
    select('turn', 'signed')
    update()
    model.update()
    check('the chosen A was removed')


def auto():
    begin(auto=True)
    select('turn', 'signed', 'coarse')
    parameters(frequency='all', azimuth=0, elevation=0, polarization=0)
    page('phase', VIEWS[0])
    model.update()
    check('first drawing')
    choose(analysis.dataset_combo, 'signed')
    model.dataset_a(file_('signed'))
    choose(analysis.reference_combo, 'turn')
    model.dataset_b(file_('turn'))
    check('signed minus turn')
    for azimuth in 1, 19, 35, 18:
        parameters(azimuth=azimuth)
        settle(window, .4)
        calm()
        model.update()
        check(f'azimuth {azimuth * 10} chosen in the lists')
    show(VIEWS[2])
    check('the residual')
    for azimuth in 3, 27:
        parameters(azimuth=azimuth)
        settle(window, .4)
        calm()
        model.update()
        check(f'the residual, azimuth {azimuth * 10}')
    parameters(polarization='VH')
    settle(window, .4)
    model.update()
    check('the residual, another channel')
    window.btn_auto_plot.setChecked(False)


def edited():
    """GRIM's own operations change or replace the datasets while the page is open."""
    begin()
    select('turn', 'signed', 'radians')
    parameters(frequency='all', azimuth=34, elevation=1, polarization='VV')
    page('phase', VIEWS[0])
    model.update()
    choose(analysis.dataset_combo, 'signed')
    model.dataset_a(file_('signed'))
    check('signed is A')
    # The active dataset gets fewer azimuths: the place that was chosen no longer has this row.
    from GRIM_Backend.datasets import transforms
    turn = file_('turn')
    row = rows_of(['turn'])[0]
    item = window.table.item(row, 0)
    smaller = File(0, 'turn', np.arange(0., 100., 10.), [0., 5.], GHZ, ALL)
    replace = getattr(window, '_replace_dataset_in_row', None)
    print('  replace through', 'the window' if replace else 'the item of the table')
    item.setData(Qt.UserRole, smaller.grid)
    files[files.index(turn)] = smaller
    calm()
    choose(analysis.dataset_combo, 'radians')
    model.dataset_a(file_('radians'))
    check('the active dataset was replaced, and radians is A')
    choose(analysis.dataset_combo, 'turn') if False else None
    window._on_dataset_selection_changed()
    calm()
    parameters(frequency='all', azimuth=3, elevation=1, polarization='VV')
    update()
    model.update()
    check('Update after it')
    choose(analysis.dataset_combo, 'turn')
    model.dataset_a(smaller)
    check('the replaced one is A')


def held():
    """One curve for each dataset A, dataset B and place that was shown, with its own values. The names, colors and legends of
    held curves are checked by ../UPD-134/residual_names.py."""
    begin()
    # Curves over other units begin a new plot, so all of these have GHz.
    files[1].units['frequency'] = 'GHz'
    row = rows_of(['signed'])[0]
    window.table.item(row, 0).setData(Qt.UserRole, files[1].build())
    files[1].grid = window.table.item(row, 0).data(Qt.UserRole)
    calm()
    select('turn', 'signed', 'radians')
    parameters(frequency='all', azimuth=0, elevation=0, polarization='VV')
    page('phase', VIEWS[2])
    model.update()
    hold(True)
    shown = []

    def counted(what, residual=True):
        rows = model.shown('frequency')[0]
        index = tuple(analysis.fixed[name].currentIndex() for name in ('azimuth', 'elevation', 'polarization'))
        look = model.a, model.b if residual else None, index
        if look not in shown:
            shown.append(look)
        wrong = rules()
        for a, b, (azimuth, elevation, channel) in shown:
            at = a.axes['azimuth'][azimuth], a.axes['elevation'][elevation], GHZ, a.channels[channel]
            want = np.degrees(np.angle(value(a.number, *at) * value(b.number, *at).conj())) if b else 20. * np.log10(np.abs(value(a.number, *at)))
            same = sum(near(line.get_xdata(), line.get_ydata(), GHZ, want, 360. if b else None) for line in drawn())
            if same != 1:
                wrong.append(f'{same} curves hold the values of {a.name}, {b and b.name}, {index}')
        if len(drawn()) != len(shown):
            wrong.append(f'{len(drawn())} curves for {len(shown)} looks')
        say(not wrong, f'{what}: {len(drawn())} curves' + ''.join(f'; {each}' for each in wrong[:4]))

    counted('turn minus signed')
    for which, name in ('B', 'radians'), ('B', 'signed'), ('A', 'radians'), ('B', 'turn'), ('A', 'signed'), ('A', 'radians'), ('B', 'signed'), ('A', 'turn'):
        choose(analysis.dataset_combo if which == 'A' else analysis.reference_combo, name)
        (model.dataset_a if which == 'A' else model.dataset_b)(file_(name))
        counted(f'{which} is {name}')
    for name, row in ('azimuth', 4), ('azimuth', 0), ('polarization', 0), ('elevation', 1):
        analysis.fixed[name].setCurrentIndex(row)
        calm()
        model.place(name, row)
        counted(f'{name} {row}')
    window.plot_canvas.grab().save(str(pictures / 'held.png'))
    for what in 'Update', 'and again':
        update()
        model.update()
        counted(what)
    show(VIEWS[0])
    shown.clear()
    counted('another view begins again', residual=False)
    for which, name in ('B', 'radians'), ('A', 'radians'), ('A', 'signed'), ('B', 'turn'), ('A', 'turn'):
        choose(analysis.dataset_combo if which == 'A' else analysis.reference_combo, name)
        (model.dataset_a if which == 'A' else model.dataset_b)(file_(name))
        counted(f'Magnitude + phase, {which} is {name}', residual=False)
    hold(False)


def random(steps, auto=False):
    seed = int(os.environ.get('SEED', 1))
    rng = np.random.default_rng(seed)
    begin(auto=auto)
    select('turn', 'signed', 'coarse')
    parameters(frequency='all', azimuth=0, elevation=0, polarization=0)
    page('phase', VIEWS[0])
    model.update()
    model.channels.update(A='HH', B='VV')
    done = wrong = 0
    for step in range(steps):
        kind = rng.choice(['select', 'lists', 'lists', 'update', 'A', 'A', 'A', 'B', 'place', 'place', 'view', 'view', 'page', 'axis', 'channel'])
        if kind == 'select':
            names = [file.name for file in rng.permutation(np.array(files, dtype=object))[:rng.integers(1, 7)]]
            select(*names)
            text = f'select {names}'
        elif kind == 'lists':
            active = of(window.active_dataset)
            axis = rng.choice(['azimuth', 'elevation', 'polarization'])
            row = int(rng.integers(len(active.channels) if axis == 'polarization' else len(active.axes[axis])))
            parameters(**{axis: row})
            text = f'{axis} {row} in the lists'
        elif kind == 'update':
            if not window.list_freq.selectedIndexes():
                parameters(frequency='all')
            update()
            model.update()
            text = 'Update'
        elif kind in 'AB':
            combo = analysis.dataset_combo if kind == 'A' else analysis.reference_combo
            row = int(rng.integers(combo.count()))
            changes = combo.currentIndex() != row
            combo.setCurrentIndex(row)
            calm()
            if changes:
                (model.dataset_a if kind == 'A' else model.dataset_b)(of(analysis._datasets[row][1]))
            text = f'{kind} is {combo.currentText()}'
        elif kind == 'place':
            name = rng.choice(['azimuth', 'elevation', 'frequency', 'polarization'])
            combo = analysis.fixed[name]
            if not combo.isEnabled():
                continue
            row = int(rng.integers(combo.count()))
            changes = combo.currentIndex() != row
            combo.setCurrentIndex(row)
            calm()
            if changes:
                model.place(name, row)
            text = f'{name} {combo.currentText()} in Options'
        elif kind == 'view':
            views, name = (VIEWS, 'phase') if analysis.active_key == 'phase' else (POLS, 'polarization') if analysis.active_key == 'polarization' else (None, None)
            if views is None:
                continue
            text = str(rng.choice(views))
            show(text)
        elif kind == 'page':
            text = str(rng.choice(['phase', 'polarization', 'measure']))
            page(text)
            model.update()
            if text == 'measure':
                analysis.trace_combo.setCurrentIndex(0)
                calm()
        elif kind == 'axis':
            text = str(rng.choice(['Azimuth', 'Elevation', 'Frequency']))
            choose(analysis.axis_combo, text)
        else:
            if analysis.active_key != 'polarization':
                continue
            which = str(rng.choice(['A', 'B']))
            combo = analysis.pol_a if which == 'A' else analysis.pol_b
            row = int(rng.integers(combo.count()))
            changes = combo.currentIndex() != row
            combo.setCurrentIndex(row)
            calm()
            if changes:
                model.channels[which] = combo.currentText()
            text = f'channel {which} is {combo.currentText()}'
        done += 1
        if auto and kind in ('select', 'lists'):
            settle(window, .35)
            calm()
            if window.list_freq.selectedIndexes():
                model.update()
        found = rules() if window.table.selectionModel().selectedRows() else []
        if found:
            wrong += 1
            say(False, f'step {step}, {text}: {title()!r} | {analysis.summary.text()[:110]!r}' + ''.join(f'; {each}' for each in found[:4]))
            window.grab().save(str(pictures / f'WRONG step {seed} {step}.png'))
            if wrong > 7:
                break
    say(not wrong, f'{done} random steps{", plots follow the lists" * auto}, seed {seed}: {wrong} wrong')
    window.btn_auto_plot.setChecked(False)


for part in parts:
    before = time.monotonic()
    try:
        random(int(part.split('=')[1]), part.startswith('follow')) if '=' in part else dict(each=each, options=options, update=updates, auto=auto, edited=edited, hold=held)[part]()
    except Exception:
        say(False, f'{part}: {traceback.format_exc()[-900:]}')
    say(not errors, f'part {part} in {time.monotonic() - before:.0f} s {errors[:2]}')
    errors.clear()
print(f'ALL: {bad} WRONG', flush=True)
window._confirm_python_script_close = lambda *_: True
window.close()
settle(window, .2)
from probe_kit import leave
leave(1 if bad else 0)
