"""GHOST round bodies, UPD-264, on GHOST's own pages, with real solves.

in_window.py CHECKOUT OUT [entries] [run] [wrong] [stop] [pictures]

entries   what the page shows for each choice, and what it remembers at the next start
run       the rivet of the cheat sheet from the drawing to the file, checked against the solver called without the page
wrong     a whole body's outline as a fastener, a fastener's as a whole body, elevations that a fastener can't have, a coating that guides a wave
stop      a run with three frequencies that is canceled after the first; what it solved is opened and exported
pictures  both pages, saved in OUT
"""
import os, re, sys, tempfile, time, warnings
warnings.simplefilter('ignore')
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); sys.dont_write_bytecode = True
tree, out = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
sys.path[:0] = [tree, tree + '/tools/GHOST']
import numpy as np
from pathlib import Path
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QLabel, QMessageBox


def main():
    from ghost_backend.ui.app import GhostWorkspace
    os.makedirs(out, exist_ok=True)
    app = QApplication.instance() or QApplication([])
    told, folder, wrong = [], Path(tempfile.mkdtemp(prefix='fastener_')), []
    for kind in ('question', 'warning', 'information', 'critical'):
        setattr(QMessageBox, kind, staticmethod(lambda *a, _kind=kind, **k: (told.append(f'{_kind}: {a[2]}'),
                QMessageBox.Yes if _kind == 'question' else QMessageBox.Ok)[1]))
    sheet = (Path(tree) / 'tools/GHOST/GEOMETRY_INPUT_CHEATSHEET.md').read_text(encoding='utf-8').replace('\r\n', '\n')
    drawings = {re.search(r'Title: (.*)', text)[1]: text for text in re.findall(r'```\n(Title: rivet.*?)```', sheet, re.S)}
    files = {}
    for name, text in drawings.items():
        files[name] = folder / (name.replace(' ', '_') + '.geo')
        files[name].write_text(text)
    files['guides'] = folder / 'guides.geo'; files['guides'].write_text('''Title: rivet in a thick coating without loss
Segment: outline 2
properties: 2 0 0 0 0
0      -0.08  0.1    -0.08
0.1    -0.08  0.1     0
0.1     0     0.1875  0
0.1875  0     0.1875 -0.15
0.1875 -0.15  0.1995 -0.15
0.1995 -0.15  0.1995 -0.1
Segment: coat 3
properties: 3 0 0 1 0
0.1995 -0.1   0.1995  0
0.1995  0     0.35    0
Segment: metal 4
properties: 4 0 0 1 0
0.1995 -0.1   0.35   -0.1
IBCS_Resistances:
Dielectrics:
1 3 0 1 0
''')

    def pause(seconds, until=None):
        end = time.monotonic() + seconds
        while time.monotonic() < end and not (until and until()):
            app.processEvents(); time.sleep(.004)
        return until is None or bool(until())

    def start(name):
        ghost = GhostWorkspace(settings=QSettings(str(folder / name), QSettings.IniFormat))
        ghost.resize(1300, 850); ghost.show(); pause(.3)
        return ghost

    def choose(combo, data):
        combo.setCurrentIndex(combo.findData(data)); pause(.05)

    def check(name, good, more=''):
        print(('right  ' if good else 'WRONG  ') + name + (f': {more}' if more else ''), flush=True)
        if not good: wrong.append(name)

    def entered(tab):
        return dict(outline=tab.cmb_outline.currentData(), shown=[w.isVisible() for w in (tab.cmb_outline, tab.azimuth_line, tab.bor_elev_line)],
                    elevations=(tab.cmb_bor_elev_mode.currentIndex(), tab.edit_bor_elev_list.text(), tab.edit_bor_elev_start.text(),
                                tab.edit_bor_elev_stop.text(), tab.edit_bor_elev_step.text()))

    def solve(ghost, drawing, outline, elevations, ghz, mesh='single', wait=600, cancel_at=None, name='result.grim'):
        tab = ghost.solver_tab
        ghost.geometry_tab.open_file(str(files.get(drawing, drawing))); pause(.2); ghost.setCurrentWidget(tab)
        choose(tab.cmb_solver_kind, 'bor'); choose(tab.cmb_outline, outline); choose(tab.cmb_mesh_workflow, mesh)
        tab.cmb_units.setCurrentText('inches'); tab.cmb_freq_mode.setCurrentIndex(0); tab.edit_freq_list.setText(ghz)
        tab.cmb_bor_elev_mode.setCurrentIndex(0); tab.edit_bor_elev_list.setText(elevations)
        tab.edit_output.setText(str(folder / name))
        told.clear(); tab.last_result = None; begin, seen = time.monotonic(), []
        tab.btn_run.click()

        def over():
            bar = getattr(tab, 'progress', None) or getattr(tab, 'progress_bar', None)
            text = (bar.value(), bar.maximum()) if bar else None
            if text and (not seen or seen[-1] != text): seen.append(text)
            if cancel_at and cancel_at(tab) and tab.btn_cancel.isEnabled(): tab.btn_cancel.click()
            return not tab._job_is_active()
        ended = pause(wait, over); pause(.3)
        return dict(ended=ended, seconds=time.monotonic() - begin, progress=seen, status=tab.lbl_status.text().replace('\n', ' '), told=list(told), result=tab.last_result)

    asked = sys.argv[3:] or ['entries', 'run', 'wrong', 'stop', 'pictures']
    if 'entries' in asked:
        g = start('a.ini'); tab = g.solver_tab; g.setCurrentWidget(tab); pause(.1)
        choose(tab.cmb_solver_kind, '2d'); two = entered(tab); check('2D shows no outline and no elevations', two['shown'] == [False, True, False], two['shown'])
        choose(tab.cmb_solver_kind, 'bor'); body = entered(tab); check('a round body starts as a whole body', body['outline'] == 'body' and body['shown'] == [True] * 3, body)
        choose(tab.cmb_outline, 'fastener'); part = entered(tab); check('a fastener has no azimuths and elevations 0 to 90', part['shown'] == [True, False, True] and part['elevations'][2:] == ('0', '90', '1'), part)
        tab.edit_bor_elev_stop.setText('45'); choose(tab.cmb_outline, 'body'); check('the whole body has its own elevations again', entered(tab) == body, entered(tab)['elevations'])
        choose(tab.cmb_outline, 'fastener'); check('and the fastener its own', tab.edit_bor_elev_stop.text() == '45'); tab._remember(); g.close(); pause(.2)
        g = start('a.ini'); tab = g.solver_tab; g.setCurrentWidget(tab); pause(.2); again = entered(tab)
        check('the next start has the same', again['outline'] == 'fastener' and again['elevations'][3] == '45' and again['shown'] == [True, False, True], again)
        choose(tab.cmb_outline, 'body'); check('also those of the whole body', entered(tab)['elevations'] == body['elevations'], entered(tab)['elevations']); g.close()
    if 'run' in asked:
        from ghost_backend.bor.fastener import solve_fastener_rcs_bor
        from ghost_backend.runs.inputs import load_geometry_snapshot
        from GRIM_Backend.datasets.grid import RcsGrid
        g = start('b.ini'); r = solve(g, 'rivet', 'fastener', '0 20 45 70 90', '6 9')
        print('   ', {k: v for k, v in r.items() if k not in ('result', 'progress')}, 'progress', r['progress'][:4], '…', r['progress'][-3:])
        check('the run ends', r['ended'] and r['result'] is not None and not r['told'], r['told'])
        tab = g.solver_tab; print('    plot:', tab.figure.axes[0].get_xlabel() if getattr(tab, 'figure', None) and tab.figure.axes else '?')
        saved = sorted(folder.glob('result*.grim')); check('one file is saved', len(saved) == 1, [p.name for p in saved])
        if saved:
            grid = RcsGrid.load(str(saved[0])); got = np.asarray(grid.rcs)
            snapshot = load_geometry_snapshot(str(files['rivet']), {})[0]
            wanted = solve_fastener_rcs_bor(snapshot, [6., 9.], [0., 20, 45, 70, 90], geometry_units='inches', mesh_certification=False)
            pols = [str(p) for p in grid.polarizations]
            for pol in ('VV', 'HH'):
                right = np.array([[next(complex(s['rcs_amp_real'], s['rcs_amp_imag']) * np.sqrt(4 * np.pi) for s in wanted['co_solved_samples'][pol]
                                        if abs(s['frequency_ghz'] - f) < 1e-9 and abs(90. - s['theta_deg' if 'theta_deg' in s else 'theta_scat_deg'] - e) < 1e-6)
                                   for f in grid.frequencies] for e in grid.elevations])
                off = np.abs(got[:, :, :, pols.index(pol)] - right).max() / np.abs(right).max()
                check(f'{pol} in the file is that of the solver, straight at the skin at elevation 90', off < 1e-6, f'{off:.1e}')
            print('    file: azimuths', list(map(float, grid.azimuths)), 'elevations', list(map(float, grid.elevations)), 'channels', pols, '; levels in dBsm, VV', np.round(20 * np.log10(np.abs(got[0, :, :, pols.index('VV')])), 1).T.tolist())
        g.close()
    if 'wrong' in asked:
        g = start('c.ini'); tab = g.solver_tab
        def refused(name, *more, words, **k):
            r = solve(g, *more, **k); text = ' '.join(r['told']) + ' ' + r['status']
            check(name, r['result'] is None and all(w.lower() in text.lower() for w in words), text[:420])
        refused('a fastener solved as a whole body is told what to choose', 'rivet', 'body', '0 30', '6', words=['Fastener in a flat skin'])
        problems = [w.text() for w in g.geometry_tab.findChildren(QLabel) if 'Fastener' in w.text()]
        print('    Geometry page says:', [t[:200] for t in problems][:2])
        example = Path(tree) / 'tools/GHOST/ghost_backend/geometry/geometries/body.geo'
        refused('a whole body solved as a fastener', example, 'fastener', '0 30', '1', words=['skin'])
        refused('an elevation below the skin', 'rivet', 'fastener', '-10 0 30', '6', words=['0 (along the skin) to 90'])
        refused('an elevation of more than 90', 'rivet', 'fastener', '0 100', '6', words=['90'])
        refused('a coating that guides a wave', 'guides', 'fastener', '0 30 90', '10', words=['wave'])
        g.close()
    if 'stop' in asked:
        from GRIM_Backend.datasets.grid import RcsGrid
        from PySide6.QtWidgets import QFileDialog
        g = start('d.ini'); tab = g.solver_tab
        r = solve(g, 'rivet', 'fastener', '0 30 90', '4 6 8', cancel_at=lambda tab: tab._completed_frequency_count, name='stopped.grim')
        print('   ', {k: v for k, v in r.items() if k != 'result'})
        kept = tab._interrupted_run; check('a canceled run says how far it got', bool(kept) and 'Canceled after 1 of 3 frequencies' in r['status'], (r['status'], kept and os.path.relpath(kept, folder)))
        check('and leaves no result file', not list(folder.glob('stopped*.grim')))
        if kept:
            QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (kept, '')); told.clear(); tab.action_recover.trigger(); pause(.3)
            check('its frequency is opened', tab.last_result is not None and '1 of 3 frequencies opened' in tab.lbl_status.text(), (tab.lbl_status.text(), told))
            shown = []; tab.show_in_plotting.connect(shown.append); tab.btn_plotting.click(); pause(.5)
            saved = [str(p) for p in folder.glob('stopped*.grim')]; print('    Show in Plotting:', shown, saved, told)
            check('and saved on the way to Plotting', len(saved) == 1 and shown and shown[0]['files'] == saved)
            if saved:
                grid = RcsGrid.load(saved[0]); print('    file: frequencies', list(map(float, grid.frequencies)), 'azimuths', list(map(float, grid.azimuths)), 'elevations', list(map(float, grid.elevations)))
                check('as a fastener, with its elevations', list(map(float, grid.elevations)) == [0., 30., 90.] and len(grid.azimuths) == 5)
        g.close()
    if 'pictures' in asked:
        g = start('e.ini'); tab = g.solver_tab; g.geometry_tab.open_file(str(files['rivet in a coated skin'])); pause(.3)
        g.setCurrentWidget(tab); choose(tab.cmb_solver_kind, 'bor'); choose(tab.cmb_outline, 'fastener'); tab.cmb_units.setCurrentText('inches'); pause(.5)
        g.grab().save(out + '/solver_page.png'); g.setCurrentWidget(g.geometry_tab); pause(1.); g.grab().save(out + '/geometry_page.png')
        print('pictures saved'); g.close()
    print('===', len(wrong), 'WRONG', wrong, flush=True)
    os._exit(1 if wrong else 0)


begun = [time.monotonic()]
if __name__ == '__main__':
    main()
