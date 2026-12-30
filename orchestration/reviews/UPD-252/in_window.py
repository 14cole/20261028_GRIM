"""GHOST 2-D, UPD-252, on GHOST's own pages: what a run with untouched settings does.
in_window.py CHECKOUT entries                 the choices at the first start, after a start with entries of the version before, and at the next start; what the other kinds of runs start with
in_window.py CHECKOUT examples [GHZ ...]      every example drawing opened and run without touching a mesh setting, then with Automatic: what the page says, time, largest difference of the two"""
import json, os, sys, tempfile, time, warnings; warnings.simplefilter('ignore')
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); sys.dont_write_bytecode = True
tree = os.path.abspath(sys.argv[1]); sys.path[:0] = [tree, tree+'/tools/GHOST']
import numpy as np
from pathlib import Path
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication, QMessageBox
from ghost_backend.ui.app import GhostWorkspace
app = QApplication.instance() or QApplication([]); told = []; folder = Path(tempfile.mkdtemp())
for kind in ('question', 'warning', 'information', 'critical'): setattr(QMessageBox, kind, staticmethod(lambda *a, _kind=kind, **k: (told.append(f'{_kind}: {a[2]}'), QMessageBox.Yes if _kind == 'question' else QMessageBox.Ok)[1]))
def pause(seconds, until=None):
    end = time.monotonic()+seconds
    while time.monotonic() < end and not (until and until()): app.processEvents(); time.sleep(.004)
    return until is None or bool(until())
def start(name):
    g = GhostWorkspace(settings=QSettings(str(folder/name), QSettings.IniFormat)); g.resize(1300, 850); g.show(); pause(.2); return g
def choose(combo, data): combo.setCurrentIndex(combo.findData(data)); pause(.05)
def shown(p):
    o = p.twod_options_widget; b = p.bistatic_options_widget; w = o if p.cmb_scatter_mode.currentData() != 'bistatic' else b
    return f"{p.cmb_solver_kind.currentText()}, {p.cmb_scatter_mode.currentText()}: Mesh \"{p.cmb_mesh_workflow.currentText()}\""+('' if p.cmb_solver_kind.currentData() == 'bor' else f", {w.order.currentText()}, {w.mesh.currentText()}, density \"{w.density_mode.currentText()}\", grading {w.grading.isChecked()}, minimum density {w.enforce_mesh_density.isChecked()}")+f'; Advanced open: {p.btn_tools.isChecked()}'
if 'entries' in sys.argv:
    g = start('a.ini'); p = g.solver_tab; print('first start      ', shown(p))
    choose(p.cmb_scatter_mode, 'bistatic'); print('                 ', shown(p)); choose(p.cmb_scatter_mode, 'monostatic'); choose(p.cmb_solver_kind, 'bor'); print('                 ', shown(p)); choose(p.cmb_solver_kind, '2d'); print('back             ', shown(p))
    p.edit_freq_stop.setText('7'); choose(p.cmb_mesh_workflow, 'automatic'); p._remember(); kept = g and QSettings(str(folder/'a.ini'), QSettings.IniFormat); kept.sync(); names = [k for k in kept.allKeys() if 'solver-entries' in k]; print('kept under       ', names); g.close()
    g = start('a.ini'); print('Automatic chosen ', shown(g.solver_tab), '| stop frequency', g.solver_tab.edit_freq_stop.text()); old = json.loads(kept.value(names[0])); g.close()
    before = QSettings(str(folder/'b.ini'), QSettings.IniFormat); before.setValue('ghost/solver-entries-v1', json.dumps(old)); before.sync(); g = start('b.ini'); print('only entries of the version before', shown(g.solver_tab), '| stop frequency', g.solver_tab.edit_freq_stop.text()); g.close()
if 'examples' in sys.argv:
    values = [float(a) for a in sys.argv[3:]] or [3.]; root = Path(tree)/'tools/GHOST/ghost_backend/geometry/geometries'; g = start('c.ini'); p = g.solver_tab; editor = g.geometry_tab
    for path in [root/'body.geo', root/'coating_examples/2d_outer_envelope.geo', *sorted((root/'material_examples').glob('*.geo'))]:
        editor.open_file(str(path)); pause(.1); g.setCurrentWidget(p); p.cmb_units.setCurrentText('inches' if 'units: inches' in path.read_text().lower() else 'meters'); choose(p.cmb_freq_mode, p.cmb_freq_mode.itemData(p.cmb_freq_mode.findText('List')) if p.cmb_freq_mode.findText('List') >= 0 else p.cmb_freq_mode.currentData())
        p.edit_freq_list.setText(' '.join(f'{v:g}' for v in values)); p.edit_output.setText(str(folder/'out.grim')); out = {}
        for way in ('single', 'automatic'):
            choose(p.cmb_mesh_workflow, way); told.clear(); p.last_result = None; t = time.perf_counter(); p.btn_run.click(); done = pause(100, lambda: not p._job_is_active()); t = time.perf_counter()-t; r = p.last_result
            f = None if r is None else {pol: {(round(x['frequency_ghz'], 6), round(x['theta_scat_deg'] if 'theta_scat_deg' in x else x.get('theta_deg', i), 6)): complex(x['rcs_amp_real'], x['rcs_amp_imag']) for i, x in enumerate(r['co_solved_samples'][pol])} for pol in ('VV', 'HH')}
            m = {} if r is None else r['metadata']; out[way] = (t, f, m.get('panel_count'), m.get('polynomial_degree', m.get('basis_order')), p.lbl_status.text().replace('\n', ' ')[:210], '; '.join(told)[:260], done)
        a, b = out['single'][1], out['automatic'][1]; off = '' if not a or not b else '; the two differ by at most '+', '.join(f'{100*max(abs(a[pol][k]-b[pol][k]) for k in a[pol])/max(abs(v) for v in b[pol].values()):.3f}%' for pol in ('VV', 'HH'))+' of the peak (VV, HH)'
        print(f"{path.name}: fixed {out['single'][0]:.1f} s, {out['single'][2]} panels; Automatic {out['automatic'][0]:.1f} s, {out['automatic'][2]} panels{off}", flush=True)
        for way in ('single', 'automatic'):
            if out[way][5] or not out[way][1] or path.name == 'body.geo': print(f'      {way}: {out[way][4]} | {out[way][5]}', flush=True)
os._exit(0)
