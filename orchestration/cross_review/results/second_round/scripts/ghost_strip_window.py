"""The strip of t77 through the Solver page, all entries as the page has them except the sweep: what does the engineer see?   ghost_strip_window.py CHECKOUT automatic|single START STOP STEP"""
from ghost_kit import *
import json, shutil, sys, tempfile
from pathlib import Path
HERE = Path(__file__).resolve().parent; TREE = sys.argv[1]
work = Path(tempfile.mkdtemp(prefix='window_', dir=os.getcwd())); how, sweep = sys.argv[2], sys.argv[3:6]
sys.argv = [sys.argv[0], TREE, str(work / 'out')]
from probe_kit import Probe, leave
p = Probe('ghost_window', limit=105); p.app()
from ghost_backend.ui.app import GhostWorkspace
W, T = .150, .0005
(work / 'strip.geo').write_text('Title: strip\nSegment: strip 1\nproperties: 1 0 10 0 0\n-0.075 0 0.075 0\nIBCS_Resistances:\n10 thin_dielectric 0.0005 1\nDielectrics:\n1 4.2 -0.04 1 0\n')
try:
    page = GhostWorkspace(settings=None); page.resize(1300, 850); page.show(); s, g = page.solver_tab, page.geometry_tab
    s.cmb_units.setCurrentText('meters'); assert g.open_file(str(work / 'strip.geo'))
    i = s.cmb_mesh_workflow.findData(how); assert i >= 0, [s.cmb_mesh_workflow.itemData(k) for k in range(s.cmb_mesh_workflow.count())]
    s.cmb_mesh_workflow.setCurrentIndex(i); print('mesh:', s.cmb_mesh_workflow.currentText())
    s.cmb_freq_mode.setCurrentIndex(1); s.edit_freq_start.setText(sweep[0]); s.edit_freq_stop.setText(sweep[1]); s.edit_freq_step.setText(sweep[2])
    s.cmb_elev_mode.setCurrentIndex(0); s.edit_elev_list.setText('0, 30, 60, 90')
    s.btn_run.click(); p.pump(lambda: not s._job_is_active(), 95, 'the solver')
    print('status line:', s.lbl_status.text()[:700]); print('dialogs:', p.dialogs)
    files = sorted(work.glob('*.grim')); print('saved files:', [f.name for f in files])
    for path in files:
        d = np.load(path); field = d['rcs_complex']; bulk = snapshot([('3 -40 0 1 0', np.array([[-W / 2, -T / 2], [-W / 2, T / 2], [W / 2, T / 2], [W / 2, -T / 2]]), True)], '', '1 4.2 -0.04 1 0')
        pol = [str(v) for v in d['polarizations']]
        for i, f in enumerate(d['frequencies']):
            ref = mono(bulk, float(f), d['azimuths'], 'dense', 2)
            print('  %.3f GHz VV saved' % f, width_db(field[:, 0, i, pol.index('VV')], f).round(1), 'real slab', width_db(ref['VV'], f).round(1))
finally:
    os.chdir(HERE); shutil.rmtree(work, ignore_errors=True)
leave(0)
