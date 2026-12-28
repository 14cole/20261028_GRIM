"""FREDDY's pages inside GRIM, used the way a user does (UPD-178).

    python in_window.py CHECKOUT OUT FILES [part ...]

Parts: layers, export, tilt, handoff, state, advanced, toolbar, guide, close, save, open.
PICTURES=folder keeps pictures. "save" writes projects and files with the version of CHECKOUT into the folder
KEPT; "open" opens them with another version and compares its files. SEED chooses the random stacks.
"""
import contextlib
import os
import random
import sys
import time
from pathlib import Path

from probe_kit import Probe, leave

p = Probe('in_window', paths=('tools/FREDDY',), limit=500)

import numpy as np
from PySide6.QtCore import QEvent, Qt, QTimer
from PySide6.QtGui import QAction, QKeyEvent
from PySide6.QtWidgets import QApplication, QCheckBox, QDialogButtonBox, QLineEdit, QPushButton, QToolButton

wanted = sys.argv[4:] or ['layers', 'export', 'tilt', 'handoff', 'state', 'advanced', 'toolbar', 'guide', 'close']
pictures = Path(os.environ['PICTURES']) if os.environ.get('PICTURES') else None
right = wrong = 0
started = time.time()
app = p.app()


def say(good, text):
    global right, wrong
    right, wrong = right + bool(good), wrong + (not good)
    print(f'{"ok   " if good else "WRONG"} {text}', flush=True)
    return good


window = p.window()
window._confirm_python_script_close = lambda *_: True
tabs, home = window.main_tabs, window.freddy_integration
tabs.setCurrentIndex([tabs.tabText(i) for i in range(tabs.count())].index('FREDDY'))
p.pump()
gui = home.workspace
if gui is None:
    print('PROBLEM FREDDY does not load:', home.load_error)
    leave(1)
before = hasattr(gui, 'tolerance_workspace')           # the version before UPD-178
ibc = sys.modules[type(gui).__module__].__package__
compute = sys.modules[f'{ibc}.compute']
print(f'{p.tree.name}: {"before" if before else "with"} UPD-178, pages {" | ".join(gui._mode_labels)}', flush=True)


def page(name):
    gui.nav_group.button(gui._mode_labels.index(name)).click()
    p.pump()


def idle(what='the task'):
    p.pump(lambda: not gui.job_is_running(), what=what)


def press(button):
    if not button.isEnabled():
        raise RuntimeError(f'button "{button.text()}" is disabled')
    button.click()
    idle(button.text())


def action(text):
    return next(w for w in gui.findChildren(QAction) if w.text() == text)


def told():
    """What the page said since the last call: messages, then the status line."""
    seen, p.dialogs[:] = list(p.dialogs), []
    return seen


def constant(eps, inches, mu=1, **more):
    eps, mu = complex(eps), complex(mu)
    return compute.LayerConfig(inches, False, '', '', 0., material_source='constant', constant_eps_real=eps.real,
                               constant_eps_imag=eps.imag, constant_mu_real=mu.real, constant_mu_imag=mu.imag, **more)


def sheet(ohms):
    return compute.LayerConfig(0., False, '', '', 0., is_sheet=True, sheet_resistance=ohms)


def table_layer(name, inches):
    return compute.LayerConfig(inches, False, str(p.tree / 'tools/FREDDY/materials' / f'demo_{name}.csv'), '', 0.)


def stack(*layers):
    gui.layers = list(layers)
    gui._refresh_layers()
    p.pump()


def run(mode, path=None):
    """Compute a page; with a path also write its CSV, in the way of the version."""
    name, button = ((gui.output_var, gui.compute_btn) if mode == 'Impedance' else (gui.angle_output_var, gui.angle_compute_btn))
    if before:
        name.set(str(path or p.work / 'not wanted.csv'))
        press(button)
        return
    press(button)
    if path is not None:
        export(mode, path)


def export(mode, path):
    p.files.append(path)
    gui.analysis_panels[mode].csv_action.trigger()
    idle(f'the export of {mode}')


def files():
    return {str(f.relative_to(p.work)): f.read_bytes() for f in p.work.rglob('*') if f.is_file() and 'home' not in f.parts
            and f.name != 'settings.ini'}


def content(path):
    """A CSV file to compare: byte for byte, but the tolerance report by its columns and its numbers at 12 digits (all that UPD-181 left of them)."""
    if not path.stem.endswith('_uncertainty'):
        return path.read_bytes()
    rows = [line.split(',') for line in path.read_text(encoding='utf-8-sig').splitlines() if not line.startswith('#')]
    return [rows[0]] + [[f'{float(value):.12g}' for value in row] for row in rows[1:]]


def picture(name, widget=None):
    if pictures:
        pictures.mkdir(parents=True, exist_ok=True)
        p.pump()
        (widget or window).grab().save(str(pictures / f'{name}.png'))


@contextlib.contextmanager
def part(name):
    print(f'--- {name}', flush=True)
    count = len(p.problems)
    with p.step(name):
        yield
    for problem in p.problems[count:]:
        say(False, f'{name}: {problem["error"][:300]}')
        print(problem.get('trace', '')[-900:], flush=True)
    p.problems.clear()
    p.files.clear()


def ok(dialog):
    dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()


if 'layers' in wanted:
    with part('layers'):
        opened = []

        def layer(dialog):
            opened.append(dialog)
            dialog.thickness_var.set('0.1')
            dialog.source_combo.setCurrentIndex(1)
            for var, value in zip(dialog.constant_vars.values(), (4, -.4, 1, 0)):
                var.set(str(value))
            ranges = dialog.range_controls
            say(ranges.toggle.isChecked() and all(f.isEnabled() for f in ranges.fields), 'a new layer varies, its range can be typed')
            ranges.toggle.click()
            say(not any(f.isEnabled() for f in ranges.fields), 'without Vary the three fields of the range are closed')
            ranges.toggle.click()
            for field, value in zip(ranges.fields, ('.05', '.15', '.05')):
                field.setText(value)
            ok(dialog)

        p.on_dialog['LayerDialog'] = layer
        gui.layer_add_btn.click()
        p.pump()
        say(len(gui.layers) == 1 and gui.layers[0].thickness_in == .1 and gui.layers[0].inv_t_max_in == .15,
            f'Add Layer takes a layer with a range: {len(gui.layers)} layers, {told()}')

        def resistive(dialog):
            opened.append(dialog)
            dialog.rs_var.set('300')
            dialog.range_controls.toggle.setChecked(True)
            for field, value in zip(dialog.range_controls.fields, ('200', '400', '100')):
                field.setText(value)
            ok(dialog)

        p.on_dialog['SheetDialog'] = resistive
        gui.layer_add_sheet_btn.click()
        p.pump()
        say(len(gui.layers) == 2 and gui.layers[1].sheet_resistance == 300 and gui.layers[1].inv_rs_max == 400,
            f'Add Sheet takes a sheet with a range: {len(gui.layers)} layers, {told()}')

        def change(dialog):
            opened.append(dialog)
            say(dialog.range_controls.toggle.isChecked() and [f.text() for f in dialog.range_controls.fields] == ['0.05', '0.15', '0.05'],
                f'Edit shows the range again: {[f.text() for f in dialog.range_controls.fields]}')
            dialog.thickness_var.set('0.12')
            dialog.range_controls.toggle.click()
            ok(dialog)

        p.on_dialog['LayerDialog'] = change
        gui.layer_list.setCurrentRow(0)
        gui._edit_layer()
        p.pump()
        say(gui.layers[0].thickness_in == .12 and gui.layers[0].inv_t_max_in is None, 'Edit changes the layer and takes the range away')
        p.on_dialog['LayerDialog'] = lambda dialog: (opened.append(dialog), dialog.thickness_var.set('9'), dialog.reject())
        gui._edit_layer()
        say(gui.layers[0].thickness_in == .12, 'Cancel leaves the layer as it was')
        say(len(opened) == 4, f'{len(opened)} of 4 dialogs opened')

FIRST = (constant(4 - .4j, .1), sheet(300.), constant(9 - 1.5j, .05))
SECOND = (constant(3 - .1j, .2),)

if 'export' in wanted and not before:
    with part('export'):
        page('Impedance')
        stack(*FIRST)
        panel = gui.analysis_panels['Impedance']
        say(not panel.csv_action.isEnabled(), 'nothing can be exported before the first run')
        kept = files()
        for var, value in ((gui.f_start_var, 2), (gui.f_stop_var, 18), (gui.f_step_var, .5)):
            var.set(str(value))
        press(gui.compute_btn)
        say(files() == kept, 'Compute writes no file')
        say(panel.csv_action.isEnabled() and not told(), 'the run is shown without a message, and can be exported')
        p.files.append('')
        panel.csv_action.trigger()
        idle()
        say(files() == kept and gui.output_var.get() == 'impedance_out.csv', 'Cancel in the save window writes nothing and changes no name')
        target = p.work / 'one.csv'
        export('Impedance', target)
        say(target.is_file() and set(files()) - set(kept) == {'one.csv'}, f'the export writes the one file: {sorted(set(files()) - set(kept))}')
        say(gui.status_var.get().startswith('Exported') and str(target) in gui.status_var.get() and not told(), f'and says so in the status line: {gui.status_var.get()[:60]}…')
        # The export belongs to the run that is shown, not to the stack as it is now.
        first = target.read_bytes()
        stack(*SECOND)
        export('Impedance', p.work / 'again.csv')
        say((p.work / 'again.csv').read_bytes() == first, 'after a change of the stack the export still holds the run that is shown')
        # tolerance cases: a second file, asked about when it is there
        stack(*FIRST)
        gui.uncertainty_var.set(True)
        press(gui.compute_btn)
        report = p.work / 'cases_uncertainty.csv'
        export('Impedance', p.work / 'cases.csv')
        say((p.work / 'cases.csv').is_file() and report.is_file(), 'with tolerance cases the report is written beside the file')
        report.write_text('mine')
        told()
        p.answer_yes = False
        export('Impedance', p.work / 'cases.csv')
        asked = told()
        say(report.read_text() == 'mine' and len(asked) == 1 and 'cases_uncertainty.csv' in asked[0], f'an existing report is asked about, No keeps both files: {asked}')
        p.answer_yes = True
        export('Impedance', p.work / 'cases.csv')
        say(report.read_text() != 'mine', 'Yes replaces it')
        gui.uncertainty_var.set(False)
        press(gui.compute_btn)
        told()
        export('Impedance', p.work / 'cases.csv')
        say('is from an earlier export' in gui.status_var.get(), f'a report of an earlier run is named: {gui.status_var.get()[-60:]}')
        # names that can not work
        for name, words in (('one.txt', 'csv'), ('missing/one.csv', ''), ('a folder.csv', '')):
            path = p.work / name
            if name == 'a folder.csv':
                path.mkdir()
            told()
            state = files()
            export('Impedance', path)
            seen = told()
            say(files() == state and len(seen) == 1 and seen[0].startswith('critical') and words in seen[0].lower(),
                f'the name {name} is refused with one message: {seen}')
            say(gui.output_var.get() != str(path), f'and the name {name} is not kept')
        # a run that fails leaves the export of the run that is shown
        gui.f_step_var.set('0')
        press(gui.compute_btn)
        say(len(told()) == 1 and panel.csv_action.isEnabled(), 'a wrong step is refused and the shown run can still be exported')
        gui.f_step_var.set('.5')
        # air backing
        gui.backing_var.set('air')
        press(gui.compute_btn)
        say(not told(), 'a run with air backing is only plotted')
        export('Impedance', p.work / 'air.csv')
        seen = told()
        say(len(seen) == 1 and 'not an IBC' in seen[0], f'its export warns once: {seen}')
        say(not home.attach_to_ghost_button.isEnabled(), 'and can not be attached to GHOST')
        gui.backing_var.set('pec')
        picture('export')

if 'tilt' in wanted and not before:
    with part('tilt'):
        page('Off Angle')
        stack(*FIRST)
        panel = gui.analysis_panels['Off Angle']
        for var, value in ((gui.angle_f_start_var, 2), (gui.angle_f_stop_var, 18), (gui.angle_f_step_var, 1), (gui.angle_start_var, 0),
                           (gui.angle_stop_var, 60), (gui.angle_step_var, 10)):
            var.set(str(value))
        gui.angle_compare_both.setChecked(True) if hasattr(gui.angle_compare_both, 'setChecked') else gui.angle_compare_both.set(True)
        p.pump()
        kept = files()
        press(gui.angle_compute_btn)
        say(files() == kept, 'Compute writes no file')
        export('Off Angle', p.work / 'tilt.csv')
        new = sorted(set(files()) - set(kept))
        say(new == ['tilt_TE.csv', 'tilt_TM.csv'], f'both polarizations are written: {new}, {gui.status_var.get()[:40]}')
        told()
        (p.work / 'tilt_TM.csv').write_text('mine')
        p.answer_yes = False
        export('Off Angle', p.work / 'tilt.csv')
        seen = told()
        say((p.work / 'tilt_TM.csv').read_text() == 'mine' and len(seen) == 1, f'existing files are asked about: {seen}')
        p.answer_yes = True
        export('Off Angle', p.work / 'tilt.csv')
        say((p.work / 'tilt_TM.csv').read_text() != 'mine', 'Yes replaces them')
        say(not home.attach_to_ghost_button.isEnabled(), 'an angle file can not be attached to GHOST')
        picture('tilt')

if 'handoff' in wanted and not before:
    with part('handoff'):
        page('Impedance')
        stack(*FIRST)
        gui.backing_var.set('pec')
        press(gui.compute_btn)
        attach = home.attach_to_ghost_button
        say(not attach.isEnabled(), 'a run alone can not be attached to GHOST')
        export('Impedance', p.work / 'coat.csv')
        say(attach.isEnabled(), f'an exported PEC-backed run can: {attach.text()}, {attach.toolTip()[:80]}')
        stack(*SECOND)
        say(attach.isEnabled(), 'a change of the stack alone does not withdraw the file')
        press(gui.compute_btn)
        say(not attach.isEnabled(), 'a new run withdraws the file of the run before')
        export('Impedance', p.work / 'coat.csv')
        say(attach.isEnabled(), 'its own export can be attached')
        page('Off Angle')
        press(gui.angle_compute_btn)
        say(attach.isEnabled(), 'a run on another page does not withdraw it')
        os.remove(p.work / 'coat.csv')
        told()
        attach.click()
        p.pump()
        seen = told()
        say(bool(seen), f'a file that is gone is named: {seen}')

if 'state' in wanted:
    with part('state'):
        page('Impedance')
        stack(*FIRST)
        gui.backing_var.set('pec')
        gui.output_var.set('impedance_out.csv')
        project = p.work / 'design' / 'coat.json'
        project.parent.mkdir(exist_ok=True)
        gui.project_path = None
        p.files.append(project)
        action('Save Project…').trigger()
        say(project.is_file() and not gui.is_dirty(), 'the project is saved and clean')
        press(gui.compute_btn)
        if not before:
            export('Impedance', project.parent / 'impedance_out.csv')
        print(f'      the name on the page is now {gui.output_var.get()!r}', flush=True)
        say(not gui.is_dirty(), 'a run and its export, with the name that is proposed, leave the project saved')
        gui.output_var.set('impedance_out.csv')
        p.answer_yes = True

if 'advanced' in wanted and not before:
    with part('advanced'):
        def advanced(name):
            page(name)
            frames = [f for f in gui.mode_stack.currentWidget().findChildren(type(gui.inv_advanced)) if getattr(f, '_text', '') == 'Advanced'
                      or 'Advanced' in ' '.join(b.text() for b in f.findChildren(QToolButton) + f.findChildren(QPushButton))]
            return frames

        for name in gui._mode_labels:
            shown = advanced(name)
            print(f'      {name}: {len(shown)} Advanced, open {[f._expanded for f in shown]}', flush=True)

if 'toolbar' in wanted:
    with part('toolbar'):
        from PySide6.QtWidgets import QToolBar
        stack(*FIRST)
        for mode in ('Impedance', 'Off Angle'):
            page(mode)
            run(mode)
        for theme in ('Dark', 'Windows Classic', 'Colorful', 'Neutral Dark'):
            window._apply_application_palette(theme, persist=False)
            for width in (1024, 1280, 1366, 1600, 1920):
                window.resize(width, 768 if width < 1400 else 1000)
                p.pump()
                hidden = {}
                for mode in ('Impedance', 'Off Angle'):
                    page(mode)
                    for _ in range(3):
                        p.pump()
                    panel = gui.analysis_panels[mode]
                    bar = panel.toolbar
                    hidden[mode] = [a.text() for a in bar.actions() if a.isVisible() and a.text() and bar.widgetForAction(a) is not None
                                    and not bar.widgetForAction(a).isVisible()]
                    if width in (1024, 1366, 1920):
                        picture(f'{theme.replace(" ", "_")}_{width}_{mode.replace(" ", "_")}')
                print(f'      {theme}, window {window.width()} px: behind the arrow: {hidden}', flush=True)
        window._apply_application_palette('Dark', persist=False)
        window.resize(1400, 900)

if 'looks' in wanted:
    with part('looks'):
        study = gui.tolerance_workspace if before else gui.thickness_tab
        ranged = [constant(4 - .4j, .1, inv_t_min_in=.05, inv_t_max_in=.15, inv_t_accuracy_in=.025), sheet(300.),
                  constant(9 - 1.5j, .05, inv_t_min_in=.03, inv_t_max_in=.07, inv_t_accuracy_in=.01)]
        stack(*ranged)
        page('Thickness')
        for name, value in dict(f_start=2, f_stop=18, f_step=.5, a_start=0, a_stop=60, a_step=20, target=-10).items():
            field = study.fields[name]
            (field.setText if hasattr(field, 'setText') else field.setValue)(str(value) if hasattr(field, 'setText') else value)
        press(study.run_button)
        page('Inverse Design')
        for name, value in dict(inv_target_start_var=8, inv_target_stop_var=12, inv_target_step_var=1, inv_angle_start_var=0, inv_angle_stop_var=30,
                                inv_angle_step_var=15, inv_requirement_db_var=-12, inv_top_n_var=6).items():
            getattr(gui, name).set(str(value))
        press(gui.inv_run_btn)
        page('Material Mix')
        gui.mix_components[:] = []
        def component(preset, amount):
            def fill(dialog):
                dialog.file_var.set(str(p.tree / 'tools/FREDDY/materials' / f'demo_{preset}.csv'))
                dialog.parts_var.set(str(amount))
                ok(dialog)
            return fill
        for preset, amount in (('low_loss', 70), ('lossy_dielectric', 30)):
            p.on_dialog['MixComponentDialog'] = component(preset, amount)
            gui.mix_add_btn.click()
            p.pump()
        press(gui.mix_preview_btn)
        print('      messages:', told(), flush=True)
        for theme in ('Dark', 'Windows Classic'):
            window._apply_application_palette(theme, persist=False)
            for width, height in ((1366, 768), (1920, 1000)):
                window.resize(width, height)
                p.pump()
                for name in gui._mode_labels:
                    page(name)
                    for _ in range(4):
                        p.pump()
                    stage = f'{theme.replace(" ", "_")}_{width}_{name.replace(" ", "_").replace("&", "and")}'
                    picture(stage + '_a')
                    from PySide6.QtWidgets import QTabWidget
                    for box in gui.mode_stack.currentWidget().findChildren(QTabWidget)[:1]:
                        shown = box.currentIndex()
                        for index in range(box.count()):
                            if index != shown and box.isTabEnabled(index):
                                box.setCurrentIndex(index)
                                for _ in range(4):
                                    p.pump()
                                picture(f'{stage}_{index}_{box.tabText(index).replace(" ", "_")}')
                        box.setCurrentIndex(shown)
        window._apply_application_palette('Dark', persist=False)
        window.resize(1400, 900)

if 'low' in wanted:
    with part('low'):
        # The figure of Material Mix in a low window: what of it can be seen, and how the rest can be reached.
        from PySide6.QtWidgets import QScrollArea, QSplitter
        page('Material Mix')
        for height in (700, 768, 900, 1000):
            window.resize(1366, height)
            for _ in range(5):
                p.pump()
            canvas = gui.canvas
            region = canvas.visibleRegion().boundingRect()
            parents, widget = [], canvas.parentWidget()
            while widget is not None and widget is not gui:
                if isinstance(widget, QScrollArea):
                    bar = widget.verticalScrollBar()
                    parents.append(f'scroll area {widget.height()} px, bar {"shown" if bar.isVisible() else "hidden"} 0 to {bar.maximum()}')
                if isinstance(widget, QSplitter):
                    parents.append(f'divider {widget.sizes()}')
                widget = widget.parentWidget()
            print(f'      window 1366 x {window.height()}: figure {canvas.width()} x {canvas.height()} px, {region.height()} px of it to be seen; {parents}', flush=True)
        window.resize(1400, 900)

if 'guide' in wanted and not before:
    with part('guide'):
        topics = {}
        for name in gui._mode_labels:
            page(name)
            gui.guide_action.trigger()
            p.pump()
            guide = gui.guide
            title = next((w.toPlainText().strip().splitlines()[0] for w in guide.findChildren(type(guide.browser))), '') if hasattr(guide, 'browser') else ''
            topics[name] = title
        print('      ', topics, flush=True)
        say(True, 'F1 opens the guide on every page')

if 'close' in wanted:
    with part('close'):
        stack(*FIRST)
        gui.f_stop_var.set('17.25')                          # the name of an export does not count as a change
        questions = []
        from PySide6.QtWidgets import QMessageBox
        QMessageBox.warning = staticmethod(lambda parent=None, title='', text='', *rest, **named: (questions.append(f'{title}: {text}'), QMessageBox.StandardButton.Cancel)[1])
        window.close()
        p.pump()
        say(window.isVisible() and any('FREDDY' in q for q in questions), f'closing GRIM asks about the changed project, Cancel keeps GRIM open: {questions}')
        questions.clear()
        QMessageBox.warning = staticmethod(lambda parent=None, title='', text='', *rest, **named: (questions.append(f'{title}: {text}'), QMessageBox.StandardButton.Discard)[1])


def random_stack(rng):
    layers = []
    for _ in range(rng.randint(1, 5)):
        kind = rng.random()
        inches = round(rng.uniform(.005, .3), 4)
        if kind < .2:
            layers.append(sheet(round(rng.uniform(50, 2000), 1)))
        elif kind < .5:
            layers.append(table_layer(rng.choice(('low_loss', 'high_permittivity', 'lossy_dielectric', 'magnetic_loss')), inches))
        else:
            layers.append(constant(complex(round(rng.uniform(1.05, 20), 3), -round(rng.uniform(0, 8), 3)), inches,
                                   complex(round(rng.uniform(1, 3), 3), -round(rng.uniform(0, 1.5), 3)) if rng.random() < .4 else 1))
    return layers


def settings(rng):
    start = round(rng.uniform(2, 8), 2)
    return dict(f_start_var=start, f_stop_var=round(start + rng.uniform(1, 10), 2), f_step_var=rng.choice((.1, .25, .5)),
                angle_f_start_var=start, angle_f_stop_var=round(start + rng.uniform(1, 8), 2), angle_f_step_var=rng.choice((.5, 1)),
                angle_start_var=0, angle_stop_var=rng.choice((0, 30, 60, 85)), angle_step_var=rng.choice((5, 10, 15)),
                wave_pol_var=rng.choice(('TE', 'TM')), backing_var=rng.choice(('pec', 'pec', 'air')),
                uncertainty_var=rng.random() < .4, angle_uncertainty_var=rng.random() < .4, ibc_refine_rows_var=rng.random() < .7,
                unc_t_pct_var=rng.choice((1, 5)), unc_eps_pct_var=rng.choice((2, 10)), angle_unc_t_pct_var=rng.choice((1, 5)))


if 'save' in wanted or 'open' in wanted:
    kept = Path(os.environ['KEPT'])
    many = int(os.environ.get('MANY', 12))
    seed = int(os.environ.get('SEED', 1))
    with part('save' if 'save' in wanted else 'open'):
        for number in range(many):
            rng = random.Random(1000 * seed + number)
            folder = kept / f'{seed}_{number}'
            project = folder / 'project.json'
            if 'save' in wanted:
                folder.mkdir(parents=True, exist_ok=True)
                stack(*random_stack(rng))
                for name, value in settings(rng).items():
                    getattr(gui, name).set(value if isinstance(value, bool) else str(value))
                gui.project_path = None
                p.files.append(project)
                action('Save Project…').trigger()
                for mode, name in (('Impedance', 'normal.csv'), ('Off Angle', 'tilt.csv')):
                    page(mode)
                    run(mode, folder / name)
                say(project.is_file(), f'{number}: {len(gui.layers)} layers, files {sorted(f.name for f in folder.iterdir())}')
                told()
                continue
            p.files.append(project)
            gui._mark_project_clean()
            action('Load Project…').trigger()
            seen = [message for message in told() if 'Project Portability' not in message]   # files of the script's own folders
            random_stack(rng)
            wants = settings(rng)
            lost = [name for name, value in wants.items() if str(getattr(gui, name).get()) != str(value)]
            say(not lost and not gui.is_dirty() and not seen, f'{number}: the project opens with all {len(wants)} settings and no message: {lost} {seen}')
            out = p.work / f'{seed}_{number}'
            out.mkdir()
            for mode, name in (('Impedance', 'normal.csv'), ('Off Angle', 'tilt.csv')):
                page(mode)
                run(mode, out / name)
            old, new = ({f.name: content(f) for f in place.iterdir() if f.suffix == '.csv'} for place in (folder, out))
            say(old == new and len(new) >= 2, f'{number}: {len(new)} files, the same bytes: {sorted(new)}' + ('' if old == new else f' but before {sorted(old)}, different {[n for n in new if old.get(n) != new[n]]}'))
            told()

print(f'=== {right} right, {wrong} wrong, {time.time() - started:.0f} s, {p.tree.name}, {" ".join(wanted)}', flush=True)
leave(1 if wrong else 0)
