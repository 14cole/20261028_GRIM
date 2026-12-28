"""UPD-164 to 166: GHOST's Geometry and Solver pages in the whole GRIM window, as a person uses them.

    ../UPD-024_to_028/run.sh CHECKOUT ../UPD-166/pages.py [PART …]        SEED=…  PICTURES=folder  START=theme

curves       colors, line styles and legend for few and many frequencies and incidences, in every theme and in small windows
live         a curve keeps its color from the first moment of a run to the result
bistatic     a single incidence at first; the number of files told is the number of files written
half         which outlines are taken for the half outline of a round body
remembered   the entries at the next start, whatever page GRIM was closed on
drops        .geo files dropped: with changes, several at once, during a run
plotting     Show in Plotting against GHOST's own curves: every kind of result, removed datasets, stale results, Hold
more         the menu More: report, densities, an interrupted run
follow       a file that another program wrote: changed, damaged, gone
random=N     N random steps; after each the page has to fit itself and its result
"""
import faulthandler
import itertools
import os
import re
import sys
import time
import traceback
from pathlib import Path

faulthandler.dump_traceback_later(float(os.environ.get('AT_MOST', 420)), exit=True)
HERE = Path(__file__).resolve().parent
sys.path.insert(1, str(HERE.parent / 'UPD-024_to_028'))
import numpy as np
from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QColor, QDragEnterEvent, QDragMoveEvent, QDropEvent
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from window import app, open_window, work
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.ui.palette import APPLICATION_PALETTES

told, errors, wrong, answer = [], [], 0, [None]
StandardButton = QMessageBox.StandardButton
for kind in ('question', 'warning', 'information', 'critical'):
    setattr(QMessageBox, kind, staticmethod(lambda *a, _kind=kind, **k: (told.append((_kind, str(a[2]) if len(a) > 2 else '')), answer[0] or (StandardButton.Yes if _kind == 'question' else StandardButton.Ok))[1]))
QMessageBox.exec = lambda box: (told.append(('box', box.text())), 1)[1]
asked = []
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (asked.append(('open', a[1:4])), (files.pop(0) if files else '', ''))[1])
QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (asked.append(('save', a[1:4])), (files.pop(0) if files else '', ''))[1])
files = []
sys.excepthook = lambda kind, value, trace: (errors.append(''.join(traceback.format_exception(kind, value, trace)[-5:])), print('WRONG', errors[-1], flush=True))


def say(right, text):
    global wrong
    wrong += not right
    print(f"{'right' if right else 'WRONG'} {text}", flush=True)


def pause(seconds, until=None):
    end = time.monotonic() + seconds
    while time.monotonic() < end and not (until and until()):
        app.processEvents(); time.sleep(.003)
    return until is None or bool(until())


def start(size=(1400, 900)):
    global window, ghost, editor, page
    window = open_window(*size)
    window._confirm_python_script_close = lambda *_: True
    if os.environ.get('START'):
        window._apply_application_palette(os.environ['START'], persist=False)
    window.main_tabs.setCurrentWidget(window.ghost_integration)
    pause(.3)
    ghost = window.ghost_integration.workspace
    editor, page = ghost.geometry_tab, ghost.solver_tab
    ghost.setCurrentWidget(page)
    pause(.2)


# ---- geometry files -----------------------------------------------------------

def geo(name, points, kind='2 0 0 0 0', title=None):
    """A .geo file with one segment through these points, in meters."""
    rows = '\n'.join(f'{a[0]:.12g} {a[1]:.12g} {b[0]:.12g} {b[1]:.12g}' for a, b in zip(points, points[1:]))
    path = work / f'{name}.geo'
    path.write_text(f'Title: {title or name}\nSegment: skin 2\nproperties: {kind}\n{rows}\nIBCS_Resistances:\nDielectrics:\n', encoding='utf-8')
    return path


def ring(radius=.05, sides=12, turn=1., middle=(0., 0.)):
    angles = -turn * 2 * np.pi * np.arange(sides + 1) / sides
    return [(middle[0] + radius * np.cos(a), middle[1] + radius * np.sin(a)) for a in angles]


def half_ring(radius=.05, sides=12):
    """From the top of the axis over +x to its lower end."""
    return [(radius * np.sin(a) if 0 < k < sides else 0., radius * np.cos(a)) for k, a in enumerate(np.pi * np.arange(sides + 1) / sides)]


def choose(combo, data):
    at = combo.findData(data)
    if at < 0:
        raise LookupError(f'{data}: {[combo.itemData(k) for k in range(combo.count())]}')
    combo.setCurrentIndex(at)


def listed(mode, entry, text):
    mode.setCurrentIndex(0); entry.setText(text)


def enter(frequencies='0.5', azimuths='0 90 180', *, solver='2d', scattering='monostatic', seen_from='0 45 90 135 180', elevations='0', mesh='single', save=True, output=''):
    choose(page.cmb_solver_kind, solver)
    if solver == '2d':
        choose(page.cmb_scatter_mode, scattering)
    page.cmb_units.setCurrentText('meters')
    choose(page.cmb_mesh_workflow, mesh)
    listed(page.cmb_freq_mode, page.edit_freq_list, frequencies)
    listed(page.cmb_elev_mode, page.edit_elev_list, azimuths)
    if solver == 'bor':
        listed(page.cmb_bor_elev_mode, page.edit_bor_elev_list, elevations)
    elif scattering == 'bistatic':
        listed(page.cmb_obs_mode, page.edit_obs_angles, seen_from)
    page.chk_export_after_solve.setChecked(save)
    page.edit_output.setText(str(output))
    pause(.02)


def idle(seconds=120):
    return pause(seconds, lambda: not page.job_is_running() and page.progress_box.isHidden()) and pause(.05) is not None


def solve(**entries):
    if entries or not page.edit_freq_list.text():
        enter(**entries)
    before = len(told)
    page.btn_run.click()
    done = idle()
    for line in told[before:]:
        print('       told:', line)
    return done


def quiet(seconds=60):
    """Until no file is loading and no plot is due."""
    handover = getattr(window, '_po_handover', None)
    pause(seconds, lambda: not window._background_job_active() and not (handover and handover._timer.isActive()))
    pause(.15)


# ---- looking at the plot --------------------------------------------------------

def light(color):
    value = np.asarray(QColor(color).getRgbF()[:3] if isinstance(color, str) else color[:3], float)
    value = np.where(value <= .04045, value / 12.92, ((value + .055) / 1.055) ** 2.4)
    return float(value @ (.2126, .7152, .0722))


def contrast(one, other):
    a, b = sorted((light(one), light(other)))
    return (b + .05) / (a + .05)


def plotted():
    """The curves on the page: label -> (color, line style, x, y)."""
    from matplotlib.colors import to_rgba
    return {line.get_label(): (to_rgba(line.get_color()), line.get_linestyle(), np.asarray(line.get_xdata(), float), np.asarray(line.get_ydata(), float)) for line in page.canvas.ax.lines}


def look_at_plot(name, expected_rows=None):
    """What is wrong with the drawn figure: the legend, its colors, texts that overlap or leave the figure."""
    canvas = page.canvas
    canvas.draw()
    draw = canvas.get_renderer()
    ax, bad = canvas.ax, []
    paper = canvas.fig.bbox
    legend = ax.get_legend()
    boxes = {'axes': ax.get_window_extent(draw), 'title': ax.title.get_window_extent(draw), 'y label': ax.yaxis.label.get_window_extent(draw), 'x label': ax.xaxis.label.get_window_extent(draw)}
    if legend is None:
        bad.append('no legend')
    else:
        boxes['legend'] = legend.get_window_extent(draw)
    for other in canvas.fig.axes[1:]:
        boxes['bar'] = other.get_tightbbox(draw)
    for key, box in boxes.items():
        if box.x0 < paper.x0 - 1 or box.x1 > paper.x1 + 1 or box.y0 < paper.y0 - 1 or box.y1 > paper.y1 + 1:
            bad.append(f'{key} leaves the figure ({box.x0 - paper.x0:.0f}, {paper.x1 - box.x1:.0f}, {box.y0 - paper.y0:.0f}, {paper.y1 - box.y1:.0f})')
    for one, other in itertools.combinations(boxes, 2):
        a, b = boxes[one], boxes[other]
        wide, high = min(a.x1, b.x1) - max(a.x0, b.x0), min(a.y1, b.y1) - max(a.y0, b.y0)
        if wide > .5 and high > .5:
            bad.append(f'{one} on {other} by {wide:.0f} x {high:.0f}')
    if boxes['axes'].width < .35 * paper.width or boxes['axes'].height < .35 * paper.height:
        bad.append(f'the axes have only {boxes["axes"].width / paper.width:.0%} x {boxes["axes"].height / paper.height:.0%}')
    ground = canvas.fig.get_facecolor()
    curves = plotted()
    for label, (color, *_rest) in curves.items():
        if contrast(color, ground) < 3:
            bad.append(f'{label} has a contrast of {contrast(color, ground):.1f}')
    texts = [text for text in (legend.get_texts() if legend else [])]
    for text in [ax.title, ax.xaxis.label, ax.yaxis.label, *ax.get_xticklabels(), *texts]:
        from matplotlib.colors import to_rgba
        if text.get_text() and contrast(to_rgba(text.get_color()), ground) < 4.5:
            bad.append(f'text {text.get_text()!r} has a contrast of {contrast(to_rgba(text.get_color()), ground):.1f}')
    return bad, [text.get_text() for text in texts], curves


def group_of(label):
    """(frequency, incidence, polarization) of a label."""
    numbers = re.match(r'([\d.eE+-]+) GHz, (VV|HH)(?:, incident (-?[\d.]+)°)?$', label)
    return float(numbers[1]), None if numbers[3] is None else float(numbers[3]), numbers[2]


def picture(name):
    folder = os.environ.get('PICTURES')
    if folder:
        Path(folder).mkdir(parents=True, exist_ok=True)
        pause(.15)
        window.grab().save(str(Path(folder) / f'{name}.png'))


# ---- the parts ------------------------------------------------------------------

def curves_(only=None):
    editor.open_file(str(geo('rod', ring()))); pause(.1)
    few, more, many = '0.5', ' '.join(f'{.5 + .05 * k:g}' for k in range(8)), ' '.join(f'{.4 + .05 * k:g}' for k in range(14))
    cases = {'one frequency': dict(frequencies=few), 'three frequencies': dict(frequencies='0.5 0.75 1'), 'eight frequencies': dict(frequencies=more),
             'twelve frequencies': dict(frequencies=' '.join(f'{.4 + .05 * k:g}' for k in range(12))), 'fourteen frequencies': dict(frequencies=many),
             'one incidence': dict(scattering='bistatic', azimuths='30'), 'three incidences': dict(scattering='bistatic', azimuths='-30 0 45'),
             'two frequencies, three incidences': dict(frequencies='0.5 0.75', scattering='bistatic', azimuths='-30 0 45'),
             'three frequencies, five incidences': dict(frequencies='0.5 0.75 1', scattering='bistatic', azimuths='-30 0 45 90 135'),
             'one incidence, fourteen frequencies': dict(frequencies=many, scattering='bistatic', azimuths=os.environ.get('FROM', '30')),
             'fourteen incidences': dict(scattering='bistatic', azimuths=' '.join(str(10 * k) for k in range(14))),
             'a round body': dict(solver='bor', frequencies='0.5 0.75', azimuths='0 30 60 90 120 150 180'), 'a round body, one look': dict(solver='bor', frequencies='0.5 0.75', azimuths='90')}
    for name, entries in cases.items():
        if only is not None and name != list(cases)[only]:
            continue
        if entries.get('solver') == 'bor':
            editor.open_file(str(geo('ball', half_ring()))); pause(.1)
        if not solve(output=work / f"{re.sub(r'[^a-z]', '_', name)}.grim", **entries) or page.last_result is None:
            say(False, f'{name}: {page.lbl_status.text()}')
            continue
        bad, rows, lines = look_at_plot(name)
        groups = {}
        for label, (color, style, _x, _y) in lines.items():
            frequency, incidence, polarization = group_of(label)
            groups.setdefault((frequency, incidence), set()).add(color)
            if style != {'VV': '-', 'HH': '--'}[polarization]:
                bad.append(f'{label} is drawn with {style}')
        colors = [next(iter(each)) for each in groups.values()]
        if any(len(each) > 1 for each in groups.values()):
            bad.append('VV and HH of one group have two colors')
        apart = len(set(colors))
        nearest = min((np.abs(np.subtract(a, b)).max() for a, b in itertools.combinations(sorted(set(colors)), 2)), default=1.)
        say(not bad, f'{name}: {len(lines)} curves, {len(groups)} groups in {apart} colors (nearest {nearest:.2f}), legend {rows}{", color bar" if len(page.canvas.fig.axes) > 1 else ""}, title {page.canvas.ax.get_title()!r}, x {page.canvas.ax.get_xlabel()!r}: {bad}')
        wanted = {f'{f:g} GHz' for f, _ in groups} if len({f for f, _ in groups}) > 1 else set()
        text = ' '.join(rows)
        if len(page.canvas.fig.axes) == 1:
            say(all(word in text for word in wanted) and {'VV', 'HH'} <= {word for row in rows for word in re.split(r'[ ,]+', row)}, f'      the legend names {sorted(wanted)} and VV, HH')
        found = []
        for theme in APPLICATION_PALETTES:
            window._apply_application_palette(theme, persist=False); pause(.05)
            for size in ((1400, 900), (1366, 700), (1280, 650)):
                window.resize(*size); pause(.08)
                bad, *_ = look_at_plot(name)
                found += [f'{theme} {size[0]} x {size[1]}: {each}' for each in bad]
                if theme in ('Dark', 'Windows Classic') and size[1] in (900, 650):
                    picture(f'{name} {theme} {size[1]}'.replace(' ', '_'))
        say(not found, f'      in every theme and size: {len(found)} {found[:6]}')
        window.resize(1400, 900); window._apply_application_palette(os.environ.get('START', 'Dark'), persist=False); pause(.1)


def live_():
    editor.open_file(str(geo('rod', ring()))); pause(.1)
    for name, entries in {'mono': dict(frequencies=' '.join(f'{.5 + .1 * k:g}' for k in range(7))), 'bistatic': dict(frequencies='0.5 0.6 0.7', scattering='bistatic', azimuths='0 30 60'),
                          'many': dict(frequencies=' '.join(f'{.5 + .05 * k:g}' for k in range(15)))}.items():
        enter(output=work / f'live {name}.grim', **entries)
        seen = {}
        page.btn_run.click()
        end = time.monotonic() + 120
        while time.monotonic() < end and (page.job_is_running() or not page.progress_box.isHidden()):
            app.processEvents()
            if page._preview_kind is not None:
                for label, (color, style, *_r) in plotted().items():
                    seen.setdefault(label, []).append((color, style))
            time.sleep(.002)
        last = {label: value[:2] for label, value in plotted().items()}
        changed = {label: (value[0], last.get(label)) for label, value in seen.items() if set(value) != {last.get(label)}}
        say(not changed and seen, f'{name}: {len(seen)} of {len(last)} curves were seen during the run, all in their final color: {list(changed.items())[:2]}')


def bistatic_():
    editor.open_file(str(geo('rod', ring()))); pause(.1)
    choose(page.cmb_scatter_mode, 'bistatic'); pause(.05)
    first = page.cmb_elev_mode.currentText(), page.edit_elev_list.text()
    say(page._incident_azimuth_count() == 1 and page.run_output_notice.isHidden(), f'chosen for the first time: {first}, {page._incident_azimuth_count()} incidence, notice {page.run_output_notice.text() if page.run_output_notice.isVisible() else "none"}')
    enter(scattering='bistatic', azimuths='0')
    for text, count in (('0', 1), ('0 45', 2), ('0, 45, 45', 2), ('0 45 90 135', 4), ('', None), ('x', None), ('-30 330', 2)):
        page.edit_elev_list.setText(text); pause(.02)
        shown = page.run_output_notice.text() if page.run_output_notice.isVisible() else ''
        right = shown == ('' if count == 1 else f'{count or "Several"} files, one per incident azimuth')
        say(right, f'list {text!r}: {shown!r}')
        if count:
            page.edit_output.setText(str(work / f'n{count}_{len(text)}' / 'x.grim'))
            (work / f'n{count}_{len(text)}').mkdir(exist_ok=True)
            solve_now()
            made = sorted(each.name for each in (work / f'n{count}_{len(text)}').glob('*.grim'))
            say(len(made) == count or text == '0, 45, 45' and not made, f'      written: {made}')        # the same one twice is refused, as before
    page.cmb_elev_mode.setCurrentIndex(1)
    for begin, end, step, count in (('0', '30', '10', 4), ('0', '25', '10', 4), ('0', '0', '1', 1), ('0', '360', '90', 5), ('0', '10', '0', None), ('0', '10', '-5', None), ('', '10', '5', None), ('0', '1', '0.1', 11)):
        for entry, text in ((page.edit_elev_start, begin), (page.edit_elev_stop, end), (page.edit_elev_step, step)):
            entry.setText(text)
        pause(.02)
        shown = page.run_output_notice.text() if page.run_output_notice.isVisible() else ''
        print(f'      range {begin}:{end}:{step}: {shown!r}, status {page.lbl_status.text()[:80]!r}')
        if count:
            folder = work / f'r{begin}_{end}_{step}'.replace('.', 'p'); folder.mkdir(exist_ok=True)
            page.edit_output.setText(str(folder / 'x.grim'))
            solve_now()
            made = sorted(each.name for each in folder.glob('*.grim'))
            say(shown == ('' if len(made) == 1 else f'{len(made)} files, one per incident azimuth'), f'      told {shown!r}, written {len(made)}: {made[:6]}')
    choose(page.cmb_scatter_mode, 'monostatic'); pause(.02)
    say(page.run_output_notice.isHidden(), 'monostatic again: no notice')
    say((page.edit_elev_start.text(), page.edit_elev_stop.text()) == ('0', '360') or page.cmb_elev_mode.currentIndex() == 0, f'and its own azimuths: {page.cmb_elev_mode.currentText()}, {page.edit_elev_start.text()}:{page.edit_elev_stop.text()}:{page.edit_elev_step.text()}, list {page.edit_elev_list.text()!r}')


def solve_now():
    before = len(told)
    page.btn_run.click(); idle()
    for line in told[before:]:
        print('       told:', line)


def half_():
    box = [(0, .1), (.05, .1), (.05, -.1), (0, -.1)]
    outlines = {'half a circle': (half_ring(), True), 'half a circle, the other way': (half_ring()[::-1], True), 'a cylinder with flat ends': (box, True), 'a cone': ([(0, .1), (.05, -.1), (0, -.1)], True),
                'a cone without its base': ([(0, .1), (.05, -.1)], False), 'a whole circle': (ring(), False), 'a circle that touches the axis': (ring(middle=(.05, 0.)), False), 'a closed box on the axis': (box + box[:1], False),
                'a strip along x': ([(-.05, 0), (.05, 0)], False), 'a strip from the axis': ([(0, 0), (.05, 0)], False), 'an open half on the left': ([(-x, y) for x, y in half_ring()], None),
                'an open C away from the axis': ([(.02 + x, y) for x, y in half_ring()], False), 'an open half that is a sheet': (half_ring(), 'sheet')}
    for name, (points, wanted) in outlines.items():
        editor.open_file(str(geo('outline', points, kind='1 0 1 0 0' if wanted == 'sheet' else '2 0 0 0 0'))); pause(.05)
        if wanted == 'sheet':
            path = work / 'outline.geo'
            path.write_text(path.read_text().replace('IBCS_Resistances:\n', 'IBCS_Resistances:\n1 constant 100 0\n').replace('IBCS_Resistances:\n1 constant 100 0', 'IBCS_Resistances:\n1 100 0'))
            editor.open_file(str(path)); pause(.05)
        told.clear()
        page.btn_run.setEnabled(True)
        enter(); page.btn_run.click(); idle()
        status = page.lbl_status.text()
        hinted = 'half outline' in status
        editor.btn_validate.click()
        pause(60, lambda: editor._validation_worker is None)
        for dialog in editor.findChildren(__import__('PySide6.QtWidgets', fromlist=['QDialog']).QDialog):
            dialog.reject()
        pause(.05)
        rows = [' | '.join((editor.validation_results.item(row, column).text() if editor.validation_results.item(row, column) else '') for column in range(editor.validation_results.columnCount())) for row in range(editor.validation_results.rowCount())]
        warned = any('half outline' in row for row in rows)
        say(wanted in (None, 'sheet') or hinted == wanted == warned, f'{name}: solved in 2D it says {status[:110]!r}; Validate {"warns" if warned else "does not warn"}; boxes {[text[:90] for _, text in told]}')


def every_entry():
    from PySide6.QtWidgets import QCheckBox, QComboBox, QLineEdit
    found = {}
    for name in dir(page):
        each = getattr(page, name, None) if name.startswith(('cmb_', 'edit_', 'chk_')) else None
        if isinstance(each, QComboBox):
            found[name] = each.currentText()
        elif isinstance(each, QLineEdit):
            found[name] = each.text()
        elif isinstance(each, QCheckBox):
            found[name] = each.isChecked()
    for group in ('twod_options_widget', 'bistatic_options_widget', 'bor_options_widget'):
        holder = getattr(page, group)
        for name, each in vars(holder).items():
            if isinstance(each, QComboBox):
                found[f'{group}.{name}'] = each.currentText()
            elif isinstance(each, QLineEdit):
                found[f'{group}.{name}'] = each.text()
            elif isinstance(each, QCheckBox):
                found[f'{group}.{name}'] = each.isChecked()
            elif hasattr(each, 'value') and hasattr(each, 'setValue'):
                found[f'{group}.{name}'] = each.value()
    return found


def remembered_():
    usual = every_entry()
    print(f'      {len(usual)} entries')
    rng = np.random.default_rng(int(os.environ.get('SEED', 1)))
    from PySide6.QtWidgets import QComboBox, QLineEdit
    for turn, (where, leave_) in enumerate((('the Solver page', lambda: ghost.setCurrentWidget(page)), ('the Geometry page', lambda: ghost.setCurrentWidget(editor)), ('Plotting', lambda: window.main_tabs.setCurrentIndex(0)),
                                            ('the Solver page', lambda: ghost.setCurrentWidget(page)))):
        ghost.setCurrentWidget(page); pause(.05)
        choose(page.cmb_solver_kind, ('2d', '2d', 'bor', '2d')[turn])
        if turn != 2:
            choose(page.cmb_scatter_mode, ('bistatic', 'monostatic', '', 'bistatic')[turn])
        choose(page.cmb_mesh_workflow, 'single')
        page.cmb_units.setCurrentText(('meters', 'inches', 'meters', 'inches')[turn])
        for name in ('edit_freq_start', 'edit_freq_stop', 'edit_freq_step', 'edit_freq_list', 'edit_elev_list', 'edit_elev_start', 'edit_elev_stop', 'edit_obs_angles', 'edit_obs_step', 'edit_bor_elev_list', 'edit_bor_elev_stop'):
            getattr(page, name).setText(str(int(rng.integers(1, 90))))
        for name in ('cmb_freq_mode', 'cmb_elev_mode', 'cmb_obs_mode', 'cmb_bor_elev_mode'):
            combo = getattr(page, name)
            combo.setCurrentIndex(int(rng.integers(combo.count())))
        page.chk_export_after_solve.setChecked(bool(rng.integers(2)))
        pause(.05)
        entered = every_entry()
        leave_(); pause(.1)
        opened = page.btn_tools.isChecked()
        window.close(); pause(.3)
        start()
        now = every_entry()
        lost = {name: (value, now[name]) for name, value in entered.items() if now[name] != value and name not in ('edit_output',)}
        say(not lost, f'GRIM closed on {where}: {lost}')
        say(editor.geometry_units() == page.cmb_units.currentText() and editor.geometry_mode() == page.cmb_solver_kind.currentData(), f'      the Geometry page agrees: {editor.geometry_units()}, {editor.geometry_mode()}; Advanced open before {opened}, now {page.btn_tools.isChecked()}')
        say(not page.edit_output.text() and not page.geometry_name.text(), f'      no output and no geometry: {page.edit_output.text()!r}, {page.geometry_name.text()!r}')
    # GRIM closed without the GHOST tab ever opened keeps them, too
    kept = window._settings.value('ghost/solver-entries-v1')
    window.close(); pause(.2)
    second = open_window(); second._confirm_python_script_close = lambda *_: True; pause(.2); second.close(); pause(.2)
    start()
    say(window._settings.value('ghost/solver-entries-v1') == kept and every_entry() == now, 'a start without the GHOST tab changes nothing')


def broken_():
    """Whatever stands in the settings, the page opens, and a run works."""
    import json
    key, usual = 'ghost/solver-entries-v1', every_entry()
    page._remember(); good = json.loads(window._settings.value(key))
    kept = {'no text': '', 'no JSON': '{', 'a list': '[]', 'a number': '7', 'null': 'null', 'empty': '{}',
            'another solver': json.dumps(dict(good, solver='3-D')), 'no azimuths': json.dumps({k: v for k, v in good.items() if k != 'azimuths'}),
            'azimuths cut': json.dumps(dict(good, azimuths={'monostatic': [0, '1']})), 'azimuths of another kind': json.dumps(dict(good, azimuths={'other': [0, '0', '0', '0', '0']})),
            'a mode out of range': json.dumps(dict(good, azimuths={'monostatic': [9, '0', '0', '360', '1'], 'bistatic': [-3, '0', '0', '360', '1']})),
            'mesh of another kind': json.dumps(dict(good, mesh={'2d_monostatic': 'other', 'x': 'single'})), 'unknown entry': json.dumps(dict(good, entries=dict(good['entries'], edit_nothing='1', cmb_units='furlongs'))),
            'a number for a text': json.dumps(dict(good, entries=dict(good['entries'], edit_freq_list=5))), 'a text for a check mark': json.dumps(dict(good, entries=dict(good['entries'], chk_export_after_solve='yes'))),
            'a text for a number': json.dumps(dict(good, entries={**good['entries'], 'twod_options_widget.panels_per_wavelength': 'many'})), 'numbers beyond the limits': json.dumps(dict(good, entries={**good['entries'], 'twod_options_widget.panels_per_wavelength': 1e9, 'twod_options_widget.panels_per_primitive': -5})),
            'bytes of another program': '\x00\x01'}
    for name, text in kept.items():
        before = len(errors)
        window._settings.setValue(key, text); window._settings.sync()
        editor._set_dirty(False)
        page._settings = None                                  # do not write over it
        window.close(); pause(.1); start()
        changed = {k: v for k, v in every_entry().items() if v != usual[k]}
        editor.open_file(str(geo('rod', ring()))); pause(.05)
        solve(output=work / 'after.grim')
        fine = page.last_result is not None and len(errors) == before and '1 frequency solved' in page.lbl_status.text()
        say(fine, f'{name}: the page opens and solves; {len(changed)} entries differ from the usual {list(changed.items())[:3]}')
        ghost.setCurrentWidget(editor); ghost.setCurrentWidget(page)
        say(json.loads(window._settings.value(key))['solver'] == page.cmb_solver_kind.currentText(), '      and is kept rightly from then on')


def drop_on(widget, *paths, shift=False):
    mime = QMimeData(); mime.setUrls([QUrl.fromLocalFile(str(path)) for path in paths])
    place = QPointF(widget.mapTo(window, widget.rect().center()))
    possible = Qt.DropAction.CopyAction | Qt.DropAction.MoveAction
    keys = Qt.KeyboardModifier.ShiftModifier if shift else Qt.KeyboardModifier.NoModifier
    enter_ = QDragEnterEvent(place.toPoint(), possible, mime, Qt.MouseButton.LeftButton, keys)
    if shift:
        enter_.setDropAction(Qt.DropAction.MoveAction)
    app.sendEvent(window.windowHandle(), enter_)
    if not enter_.isAccepted():
        return None
    move = QDragMoveEvent(place.toPoint(), possible, mime, Qt.MouseButton.LeftButton, keys)
    move.setDropAction(enter_.dropAction()); move.accept()
    app.sendEvent(window.windowHandle(), move)
    if not move.isAccepted():
        return None
    drop = QDropEvent(place, possible, mime, Qt.MouseButton.LeftButton, keys)
    drop.setDropAction(move.dropAction())
    app.sendEvent(window.windowHandle(), drop)
    pause(.3)
    return drop.dropAction() if drop.isAccepted() else None


def drops_():
    one, two = geo('one', ring()), geo('two', ring(.03))
    copy = Qt.DropAction.CopyAction
    for where, widget in (('Solver page', page), ('its plot', page.canvas), ('an entry', page.edit_freq_start), ('Geometry page', editor), ('its table', editor.table.viewport())):
        ghost.setCurrentWidget(editor if widget in (editor, editor.table.viewport()) else page); pause(.05)
        editor._set_dirty(False)
        for shift in (False, True):
            editor.open_file(str(two)); pause(.05)
            done = drop_on(widget, one, shift=shift)
            say(done == copy and Path(editor.loaded_path) == one, f'on the {where}{" with Shift" if shift else ""}: {done}, now {Path(editor.loaded_path).name}')
    # several at once
    told.clear()
    editor.open_file(str(two)); done = drop_on(page, one, two)
    print(f'      two .geo files at once: {Path(editor.loaded_path).name}, told {told}, status {page.lbl_status.text()!r} / {editor.lbl_status.text()!r}')
    enter(output=work / 'dropped.grim'); solve_now(); quiet()
    result = work / 'dropped.grim'
    rows = window.table.rowCount()
    told.clear()
    editor.open_file(str(two)); drop_on(page, one, result); quiet()
    print(f'      a .geo and a .grim at once: geometry {Path(editor.loaded_path).name}, {window.table.rowCount() - rows} more datasets, told {told}, status {page.lbl_status.text()!r}')
    # unsaved changes: Cancel keeps them, Discard goes on
    editor.open_file(str(two)); editor.table.item(0, 0).setText('changed 2'); pause(.05)
    say(editor.is_dirty() and page.geometry_name.text() == 'two.geo*', f'changed: {page.geometry_name.text()!r}')
    for reply, stays in ((StandardButton.Cancel, True), (StandardButton.Discard, False)):
        answer[0] = reply; told.clear(); drop_on(page, one); answer[0] = None
        say((Path(editor.loaded_path) == two) == stays and editor.is_dirty() == stays, f'unsaved changes, answered {reply.name}: {Path(editor.loaded_path).name}, dirty {editor.is_dirty()}, asked {[text[:80] for _, text in told]}')
    # during a run
    editor._set_dirty(False); editor.open_file(str(one)); pause(.05)
    enter(frequencies=' '.join(f'{.5 + .05 * k:g}' for k in range(12)), output=work / 'during.grim')
    page.btn_run.click(); pause(.15)
    going = page.job_is_running()
    drop_on(page, two); shown = page.geometry_name.text(); idle(); quiet()
    made = (work / 'during.grim').is_file()
    say(going and made and shown == 'two.geo', f'dropped during a run (going {going}): the page shows {shown!r}, the run ends with {page.lbl_status.text()!r}, saved {made}')
    if made:
        with np.load(work / 'during.grim', allow_pickle=False) as archive:
            history = str(archive['history']) if 'history' in archive.files else ''
            source = {key: str(archive[key])[:200] for key in archive.files if 'source' in key or 'geometry' in key}
        print('      the file says', history[:200], source)
    # a result file on the GHOST tab goes to the datasets, on other tabs a .geo does nothing bad
    rows = window.table.rowCount(); drop_on(page, result); quiet()
    say(window.table.rowCount() == rows + 1, 'a .grim dropped on the Solver page becomes a dataset')
    window.main_tabs.setCurrentIndex(0); pause(.1); told.clear()
    done = drop_on(window.plot_canvas, one); quiet()
    print(f'      a .geo dropped on Plotting: {done}, told {told}, the tab {window.main_tabs.currentIndex()}, status {window.statusBar().currentMessage()!r}')
    window.main_tabs.setCurrentWidget(window.ghost_integration); pause(.1)


def in_plotting():
    """What Plotting draws: a list of (x, y)."""
    return [(np.asarray(line.get_xdata(), float), np.asarray(line.get_ydata(), float), str(line.get_label())) for axes in window.plot_figure.axes for line in axes.lines if len(line.get_xdata()) > 1 or True]


def compare_with_plotting(name, along):
    drawn = in_plotting()
    own = {key: value for lines in page._result_curves.values() for key, value in lines.items()}
    missing = []
    if along == 'azimuth':
        for key, (x, y) in own.items():
            if not any(len(b) == len(y) and np.allclose(np.sort(b), np.sort(np.maximum(y, -400)), atol=2e-3, equal_nan=True) for _a, b, _n in drawn):
                missing.append(key)
        extra = len(drawn) - len(own)
    else:
        extra = 0
        for polarization in sorted({key[2] for key in own}):
            levels = np.array([own[key][1][0] for key in sorted(own) if key[2] == polarization])
            if not any(len(b) == len(levels) and np.allclose(b, levels, atol=2e-3) for _a, b, _n in drawn):
                missing.append(polarization)
    say(not missing and extra == 0, f'{name}: Plotting draws {len(drawn)} curves for {len(own)} of GHOST, missing {missing[:3]}, mode {window.last_plot_mode}, {window.table.rowCount()} datasets, {len(window._selected_datasets())} selected')
    return drawn


def press_show():
    page.btn_plotting.click(); quiet()


def back_to_ghost():
    window.main_tabs.setCurrentWidget(window.ghost_integration); pause(.05)


def plotting_():
    say(page.btn_plotting.isVisible() and not page.btn_plotting.isEnabled(), 'Show in Plotting is there, and waits for a result')
    rod, ball = geo('rod', ring()), geo('ball', half_ring())
    cases = {'monostatic, three frequencies': (rod, dict(frequencies='0.5 0.75 1', azimuths='0 30 60 90 120 150 180 210 240 270 300 330 360'), 'azimuth'),
             'frequencies at one azimuth': (rod, dict(frequencies='0.5 0.6 0.7 0.8', azimuths='30'), 'frequency'),
             'bistatic, three incidences': (rod, dict(scattering='bistatic', azimuths='0 30 60', seen_from='0 45 90 135 180 225 270 315'), 'azimuth'),
             'one look': (rod, dict(azimuths='30'), 'azimuth'),
             'azimuths past the full turn': (rod, dict(azimuths='-90 -45 0 45 90 135 180 225 270'), 'azimuth')}
    for name, (geometry, entries, along) in cases.items():
        back_to_ghost()
        editor.open_file(str(geometry)); pause(.05)
        target = work / f"{re.sub(r'[^a-z]', '_', name)}.grim"
        solve(output=target, **entries); quiet()
        rows = window.table.rowCount()
        press_show()
        say(window.main_tabs.currentIndex() == 0 and window.table.rowCount() == rows, f'{name}: the Plotting tab, and no file loaded twice ({rows}, {window.table.rowCount()})')
        compare_with_plotting(name, along)
        picture(f'plotting {name}'.replace(' ', '_').replace(',', ''))
    # a round body: azimuth and elevation of the radar in place of the angle from the nose
    back_to_ghost()
    editor.open_file(str(ball)); pause(.05)
    for name, entries, mode in (('a round body over azimuth', dict(azimuths='0 30 60 90 120 150 180 210 240 270 300 330'), 'azimuth_rect'), ('a round body over elevation', dict(azimuths='90', elevations='-60 -30 0 30 60'), 'elevation_sweep'),
                                ('a round body over both', dict(azimuths='0 45 90', elevations='-30 0 30'), 'azimuth_rect')):
        back_to_ghost()
        solve(solver='bor', frequencies='0.5 0.75', output=work / f"{re.sub(r'[^a-z]', '_', name)}.grim", **entries); quiet()
        press_show()
        drawn = in_plotting()
        levels = np.concatenate([y for _x, y, _n in drawn]) if drawn else np.array([])
        own = np.concatenate([y for lines in page._result_curves.values() for _x, y in lines.values()])
        far = max((np.abs(own - value).min() for value in levels), default=np.inf)
        say(drawn and window.last_plot_mode == mode and far < 2e-3, f'{name}: {len(drawn)} curves, mode {window.last_plot_mode}, each level is one of GHOST\'s ({far:.1e} dB)')
    # the dataset removed, and pressed again
    back_to_ghost()
    editor.open_file(str(rod)); pause(.05)
    solve(frequencies='0.5 0.75', azimuths='0 30 60 90', output=work / 'again.grim'); quiet(); press_show()
    window.table.selectAll()
    window.table.clearSelection(); window.table.setRowCount(0); quiet()
    back_to_ghost(); press_show()
    say(window.table.rowCount() == 1, f'every dataset removed: the file is loaded again, {window.table.rowCount()} dataset')
    compare_with_plotting('after the dataset was removed', 'azimuth')
    # the file gone, and the result still good: saved first
    back_to_ghost()
    (work / 'again.grim').unlink(); told.clear(); press_show()
    say((work / 'again.grim').is_file(), f'the file deleted: saved again; told {told}')
    compare_with_plotting('after the file was deleted', 'azimuth')
    # not saved at all
    back_to_ghost()
    saved = lambda: {each for each in work.rglob('*.grim') if 'Run_Recovery' not in each.parts}        # not what is kept for recovery
    before = saved()
    solve(frequencies='0.55 0.65', azimuths='0 30 60 90', save=False, output=''); quiet()
    say(saved() == before, f'solved without saving: {page.lbl_status.text()!r}')
    press_show()
    new = saved() - before
    say(len(new) == 1, f'      Show in Plotting saves it first: {[str(each.relative_to(work)) for each in new]}')
    compare_with_plotting('a result that was not saved', 'azimuth')
    # stale: the saved files are still those of the result
    back_to_ghost()
    editor.table.item(0, 2).setText('40'); pause(.05)
    say(page.btn_plotting.isEnabled() and not page.btn_export.isEnabled(), f'the geometry edited after it: Show in Plotting {page.btn_plotting.isEnabled()}, export {page.btn_export.isEnabled()}')
    press_show(); compare_with_plotting('a stale result with its saved file', 'azimuth')
    back_to_ghost()
    for path in map(Path, page._saved_files):
        path.unlink()
    told.clear(); rows = window.table.rowCount(); press_show()
    print(f'      stale, and its file deleted: told {told}, tab {window.main_tabs.currentIndex()}, status {page.lbl_status.text()!r}, buttons {page.btn_plotting.isEnabled()} {page.btn_export.isEnabled()}')
    back_to_ghost()
    # with Hold, on the ISAR page before
    editor._set_dirty(False); editor.open_file(str(rod)); pause(.05)
    solve(frequencies='0.5', azimuths='0 30 60 90', output=work / 'hold one.grim'); quiet(); press_show()
    hold = window._plot_controls_by_tab['plotting']['hold']
    hold.setChecked(True); pause(.05)
    back_to_ghost(); solve(frequencies='0.9', azimuths='0 30 60 90', output=work / 'hold two.grim'); quiet(); press_show()
    drawn = in_plotting()
    say(len(drawn) == 4, f'with Hold the curves are added: {[name for *_, name in drawn]}')
    hold.setChecked(False)
    window._show_plot_workspace('isar'); pause(.1)
    back_to_ghost(); press_show()
    compare_with_plotting('from the ISAR page', 'azimuth')
    # pressed at once, while the file is still loading
    back_to_ghost()
    enter(frequencies='0.6', azimuths='0 30 60 90', output=work / 'at once.grim'); page.btn_run.click()
    pause(60, lambda: page.btn_plotting.isEnabled() and not page.job_is_running())
    rows = window.table.rowCount(); page.btn_plotting.click(); page.btn_plotting.click(); quiet()
    compare_with_plotting('pressed twice as soon as it can be', 'azimuth')
    names = [window.table.item(row, 0).text() for row in range(window.table.rowCount())]
    say(len([name for name in names if name.startswith('at once')]) == 1, f'      and the file is loaded once: {names[-3:]}')


def more_():
    menu = {name: getattr(page, name) for name in ('action_report', 'action_densities', 'action_recover')}
    print('      at the start:', {name: action.isEnabled() for name, action in menu.items()})
    told.clear(); menu['action_densities'].trigger(); pause(.1)
    print('      densities without a geometry:', told, page.lbl_status.text()[:100])
    editor.open_file(str(geo('rod', ring()))); pause(.05)
    solve(frequencies='0.5 0.6', output=work / 'more.grim')
    told.clear(); menu['action_report'].trigger(); pause(.05)
    say(len(told) == 1 and len(told[0][1]) > 40, f'the report: {told[0][1][:160]!r}' if told else 'no report')
    menu['action_densities'].trigger(); pause(60, lambda: not page.job_is_running()); pause(.1)
    say(page.cmb_result_view.currentData() == 'density_abs' and len(page.canvas.fig.axes) == 4, f'densities: {page.cmb_result_view.currentText()}, {page.lbl_result_details.text()[:120]!r}')
    picture('densities')
    choose(page.cmb_result_view, 'rcs'); pause(.05)
    say(len(plotted()) == 4 and page.btn_export.isEnabled(), f'back to the curves: {list(plotted())}')
    # a canceled run, its frequencies opened again
    count = 12
    enter(frequencies=' '.join(f'{.5 + .1 * k:g}' for k in range(count)), azimuths=' '.join(str(3 * k) for k in range(121)), mesh='automatic', output=work / 'canceled.grim')
    page.btn_run.click()
    pause(60, lambda: page._completed_frequency_count >= 2)
    page.btn_cancel.click(); idle()
    number = page._completed_frequency_count
    status = page.lbl_status.text()
    say(status.startswith(f'Canceled after {number} of {count} frequencies'), f'canceled: {status!r}, plot {len(plotted())} curves, details {page.lbl_result_details.text()!r}, view {page.cmb_result_view.currentText()!r}')
    live = {label: value[3] for label, value in plotted().items()}
    asked.clear(); files.append(page._interrupted_run)
    menu['action_recover'].trigger(); pause(.2)
    say(asked and asked[0][1][1] == page._interrupted_run and Path(page._interrupted_run).is_file(), f'      Open interrupted run… proposes it: {Path(asked[0][1][1]).parent.name if asked else None}')
    now = {label: value[3] for label, value in plotted().items()}
    say(now.keys() == live.keys() and all(np.allclose(now[label], live[label]) for label in live), f'      the same {len(now)} curves; {page.lbl_status.text()!r}; count {page.lbl_frequency_count.text()!r}')
    page.edit_output.setText(str(work / 'part.grim')); told.clear(); page.btn_export.click(); pause(.1); quiet()
    grid = RcsGrid.load(str(work / 'part.grim')) if (work / 'part.grim').is_file() else None
    say(grid is not None and len(grid.frequencies) == number, f'      exported: {page.lbl_status.text()!r}, {None if grid is None else len(grid.frequencies)} frequencies, told {told}')
    press_show(); compare_with_plotting('the interrupted run', 'azimuth')
    back_to_ghost()
    # a file that is no run
    odd = work / 'odd'; odd.mkdir(exist_ok=True); (odd / 'run.json').write_text('{}'); files.append(str(odd / 'run.json')); told.clear()
    menu['action_recover'].trigger(); pause(.1)
    say(len(told) == 1 and len(plotted()) == len(now), f'      a file that is no run: {told}')


def follow_():
    source = geo('followed', ring())
    editor.open_file(str(source)); pause(.05)
    enter(output=work / 'followed.grim'); solve_now()
    size = page.lbl_run_dimensions.text()
    first = {label: value[3] for label, value in plotted().items()}
    time.sleep(.02); geo('followed', ring(.08))
    solve_now()
    second = {label: value[3] for label, value in plotted().items()}
    say(page.lbl_run_dimensions.text() != size and any(np.abs(second[label] - first[label]).max() > .5 for label in first), f'written anew by another program: the run takes it; {size!r} -> {page.lbl_run_dimensions.text()!r}; {page.lbl_status.text()!r}')
    # edited here and written there: the edits count
    editor.table.item(0, 0).setText('mine 2'); pause(.05)
    time.sleep(.02); geo('followed', ring(.02)); solve_now()
    third = {label: value[3] for label, value in plotted().items()}
    say(all(np.allclose(third[label], second[label]) for label in third) and editor.is_dirty(), f'edited in GHOST, and written anew: the edits stay, {page.lbl_run_dimensions.text()!r}, {page.lbl_status.text()!r}')
    editor._set_dirty(False); editor.open_file(str(source)); pause(.05)
    for what, act in (('damaged', lambda: source.write_text('Title: x\nSegment: a 2\nproperties: 2 0 0 0 0\n0 0 1\n')), ('empty', lambda: source.write_text('')), ('gone', source.unlink)):
        geo('followed', ring(.02)); editor.open_file(str(source)); pause(.05); solve_now()
        kept = page.last_result
        time.sleep(.02); act(); told.clear()
        solve_now()
        print(f'      {what}: told {[(kind, text[:140]) for kind, text in told]}, status {page.lbl_status.text()[:140]!r}, page {page.geometry_name.text()!r}, size {page.lbl_run_dimensions.text()!r}, a new result {page.last_result is not kept}, buttons {page.btn_run.isEnabled()}')
        say(page.btn_run.isEnabled() and not page.job_is_running(), f'      {what}: and the page can go on')
    # titles and paths beyond ASCII
    for coding in ('utf-8', 'cp1252'):
        path = work / f'café {coding}.geo'
        path.write_bytes(geo('plain', ring(), title='Größe ±½°').read_text(encoding='utf-8').encode(coding))
        editor.open_file(str(path)); pause(.05)
        files.append(str(work / f'saved {coding}.geo')); editor._set_dirty(True); editor.btn_save.click(); pause(.05)
        text = (work / f'saved {coding}.geo').read_bytes()
        say('Größe ±½°'.encode('utf-8') in text, f'a title in {coding}: read as {editor.edit_title.text() if hasattr(editor, "edit_title") else ""!r}, saved as {text[:30]!r}')
        editor._set_dirty(False); editor.open_file(str(work / f'saved {coding}.geo')); pause(.05)
        enter(output=work / f'café {coding}.grim'); solve_now()
        say((work / f'café {coding}.grim').is_file(), f'      solved: {page.lbl_status.text()!r}')


def fits():
    """What must hold whenever the page rests."""
    bad = []
    name = page.geometry_name.text()
    source = Path(editor.loaded_path).name if editor.loaded_path else 'Untitled' if editor.is_dirty() else ''
    if name != source + '*' * editor.is_dirty():
        bad.append(f'the page names {name!r}, the editor has {source!r}, dirty {editor.is_dirty()}')
    if page.cmb_units.currentText() != editor.geometry_units() or page.cmb_solver_kind.currentData() != editor.geometry_mode():
        bad.append('units or solver differ between the pages')
    if not page.progress_box.isHidden():
        bad.append('the progress still shows')
    view = page.cmb_result_view.currentData()
    if page.last_result is not None and view == 'rcs':
        shown = plotted()
        own = {f'{f:g} GHz, {pol}' + (f', incident {inc:g}°' if inc is not None else ''): y for lines in page._result_curves.values() for (f, inc, pol), (_x, y) in lines.items()}
        if shown.keys() != own.keys():
            bad.append(f'{len(shown)} curves for {len(own)} of the result')
    if page.btn_export.isEnabled() and (page.last_result is None or page._last_result_stale):
        bad.append('export of a stale result')
    count = page._incident_azimuth_count() if page.cmb_scatter_mode.currentData() == 'bistatic' and page.cmb_solver_kind.currentData() == '2d' else 1
    notice = page.run_output_notice.text() if page.run_output_notice.isVisible() else ''
    if page.chk_export_after_solve.isChecked() and ghost.currentWidget() is page and window.main_tabs.currentWidget() is window.ghost_integration and (notice != '') != (count != 1):
        bad.append(f'notice {notice!r} for {count} incidences')
    return bad


def random_(number):
    rng = np.random.default_rng(int(os.environ.get('SEED', 1)))
    bodies = [geo('r one', ring()), geo('r two', ring(.03, 8)), geo('r half', half_ring()), geo('r strip', [(-.05, 0), (.05, 0)])]
    seen, history = {}, []
    editor.open_file(str(bodies[0])); pause(.05)
    for step in range(number):
        act = str(rng.choice(['load', 'drop', 'edit', 'kind', 'scatter', 'units', 'entries', 'solve', 'solve', 'solve', 'cancel', 'show', 'export', 'view', 'theme', 'size', 'page', 'densities', 'recover', 'touch', 'save']))
        history.append(act); seen[act] = seen.get(act, 0) + 1
        errors_before = len(errors)
        answer[0] = [None, StandardButton.Discard, StandardButton.Discard, StandardButton.Yes][int(rng.integers(4))] if act in ('load', 'drop') else None
        body = bodies[int(rng.integers(len(bodies)))]
        if act == 'load':
            editor.open_file(str(body))
        elif act == 'drop' and window.main_tabs.currentWidget() is window.ghost_integration:
            drop_on(ghost.currentWidget(), body)
        elif act == 'edit' and editor.table.rowCount() and not page.job_is_running():
            editor.table.item(0, 2).setText(str(int(rng.integers(0, 30))))
        elif act == 'kind':
            page.cmb_solver_kind.setCurrentIndex(int(rng.integers(page.cmb_solver_kind.count())))
        elif act == 'scatter' and page.cmb_scatter_mode.isEnabled():
            page.cmb_scatter_mode.setCurrentIndex(int(rng.integers(page.cmb_scatter_mode.count())))
        elif act == 'units':
            editor.cmb_geometry_units.setCurrentText('meters')
        elif act == 'entries':
            page.edit_freq_list.setText(str(rng.choice(['0.5', '0.5 0.6', '0.5 0.6 0.7 0.8', 'x', '']))); page.cmb_freq_mode.setCurrentIndex(0)
            page.edit_elev_list.setText(str(rng.choice(['0', '0 90', '30 60 90', '', '0 0']))); page.cmb_elev_mode.setCurrentIndex(0)
            page.edit_output.setText(str(rng.choice(['', str(work / f'random {step}.grim')])))
        elif act in ('solve', 'cancel'):
            if rng.random() < .8:
                bis = page.cmb_scatter_mode.currentData() == 'bistatic'
                enter(frequencies=str(rng.choice(['0.5', '0.5 0.6', '0.5 0.55 0.6 0.65'])), azimuths=str(rng.choice(['0', '0 90', '30 60 90'])), solver=page.cmb_solver_kind.currentData(),
                      scattering='bistatic' if bis else 'monostatic', output=str(rng.choice(['', str(work / f'random {step}.grim'), str(work / 'the same.grim')])), save=bool(rng.random() < .8))
            page.btn_run.click()
            if act == 'cancel':
                pause(float(rng.random()) * .5); page.btn_cancel.click() if page.btn_cancel.isEnabled() else None
        elif act == 'show':
            if page.btn_plotting.isEnabled() and window.main_tabs.currentWidget() is window.ghost_integration:
                kept = page._saved_files[:]
                page.btn_plotting.click(); idle(); quiet()
                own = {key: value for lines in page._result_curves.values() for key, value in lines.items()}
                if window.main_tabs.currentIndex() == 0 and page._saved_files and 'bor' not in str(page.canvas.ax.get_title()).lower() and page.cmb_result_view.currentData() == 'rcs':
                    drawn = in_plotting()
                    lost = [key for key, (_x, y) in own.items() if len(y) > 1 and not any(len(b) == len(y) and np.allclose(np.sort(b), np.sort(y), atol=2e-3) for _a, b, _n in drawn)]
                    if lost:
                        say(False, f'{step} {history[-6:]}: Plotting lacks {lost[:3]} of {len(own)}; draws {[(len(b), n) for _a, b, n in drawn][:4]}, files {kept}')
        elif act == 'export' and page.btn_export.isEnabled():
            page.btn_export.click()
        elif act == 'view' and page.cmb_result_view.isVisible():
            choices = [k for k in range(page.cmb_result_view.count()) if page.cmb_result_view.model().item(k).isEnabled()]
            page.cmb_result_view.setCurrentIndex(int(rng.choice(choices)))
        elif act == 'theme':
            window._apply_application_palette(str(rng.choice(list(APPLICATION_PALETTES))), persist=False)
        elif act == 'size':
            window.resize(*[(1400, 900), (1366, 700), (1280, 650), (1900, 1000)][int(rng.integers(4))])
        elif act == 'page':
            window.main_tabs.setCurrentWidget(window.ghost_integration); ghost.setCurrentIndex(int(rng.integers(2)))
        elif act == 'densities':
            page.action_densities.trigger() if page.action_densities.isEnabled() else None
        elif act == 'recover' and page.action_recover.isEnabled():
            runs = sorted(work.rglob('run.json'))
            files[:] = [str(runs[int(rng.integers(len(runs)))])] if runs else ['']
            page.action_recover.trigger()
        elif act == 'touch':
            points = {'r one': ring(.05 + .01 * rng.random()), 'r two': ring(.03, 8), 'r half': half_ring(), 'r strip': [(-.05, 0), (.05, 0)]}[body.stem]
            geo(body.stem, points)
        elif act == 'save' and not page.job_is_running():
            files[:] = [str(body)]
            editor.btn_save.click()
        if rng.random() < .75:
            idle(); quiet(); pause(.05)
            bad = fits()
            if bad:
                say(False, f'{step} {history[-6:]}: {bad}')
        else:
            pause(float(rng.random()) * .2)
        files.clear(); answer[0] = None
        if len(errors) > errors_before:
            say(False, f'{step} {history[-8:]}: an error')
    idle(); quiet()
    say(not errors and not fits(), f'{number} steps: {dict(sorted(seen.items()))}; at the end {fits()}; {len(told)} messages')
    print('      the messages:', sorted({(kind, text.replace(str(work), "WORK")[:110]) for kind, text in told})[:20])


start()
ALL = {name.rstrip('_'): each for name, each in list(globals().items()) if name.endswith('_') and not name.startswith('_') and callable(each)}
for part in sys.argv[1:] or ['curves', 'live', 'bistatic', 'half', 'remembered', 'drops', 'plotting', 'more', 'follow', 'random=60']:
    name, _, count = part.partition('=')
    began = time.perf_counter()
    try:
        ALL[name](*([int(count)] if count else []))
    except Exception:
        say(False, f'{part}: ' + traceback.format_exc()[-1500:])
        idle(20); quiet(20); back_to_ghost(); ghost.setCurrentWidget(page)
    print(f'--- {part}: {time.perf_counter() - began:.0f} s', flush=True)
print(f'=== {wrong} WRONG', flush=True)
editor._set_dirty(False)
window.close(); pause(.2)
sys.path.append(str(HERE.parents[1] / 'checks'))
from probe_kit import leave
leave(int(bool(wrong)))
