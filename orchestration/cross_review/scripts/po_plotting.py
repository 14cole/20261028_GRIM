"""Finding 3: two runs at different frequencies, from the PO Solver tab into Plotting."""
import os, sys
from pathlib import Path
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))
import numpy as np
import tests.test_po_solver as t
from tests.test_po_solver import *   # noqa
from tests.test_assembly_features import box
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'po_findings.py')).read().split('class F(')[0].split("C = 299792458.0")[1].join(['C = 299792458.0', '']))


class W(t.MainWindow):
    def runTest(self): pass
    def go(self, order, checked='34'):
        write_stl(self.dir/'a.stl', cuboid(.4,1,.2)); write_stl(self.dir/'b.stl', cuboid(.4,1.5,.2))
        for n, f in (('a', 3.), ('b', 4.)):
            mesh_estimate.estimate_body_from_mesh(mesh=str(self.dir/f'{n}.stl'), units='meters', frequencies_ghz=(f,), azimuths_deg=tuple(range(0,360,30)), elevations_deg=(0.,), output_grim=str(self.dir/f'{n}.grim'), bounces=1)
        w, tab = self.window, self.window.po_solver; w.main_tabs.setCurrentWidget(tab); page = tab.workspace
        for n in order: page.open_result(str(self.dir/f'{n}.grim'))
        found, missing = page.plot.curves()
        print(order, 'PO shows', [(r.name, n, round(float(l[0]),4)) for r,n,s,l in found], 'missing', missing, '| note', page.plot.readout.text(), '| cut', {k: v for k, v in page.plot.cut()['samples'].items() if k != 'azimuths'})
        page.plotting_button.click(); self.until(lambda: not w._po_handover._timer.isActive() and not w._background_job_active())
        for _ in range(30): self.app.processEvents(); time.sleep(.01)
        lines = [(l.get_label(), round(float(np.asarray(l.get_ydata())[0]),4), len(l.get_xdata())) for a in w.plot_figure.axes for l in a.lines]
        print('   Plotting draws', lines, '| frequency chosen', w._selected_values(w.list_freq), '| selected', [n for n,_ in w._selected_datasets()], '| status:', w.status.currentMessage())


for order in ('ab', 'ba'):
    c = W(); c.setUp()
    try: c.go(order)
    finally: c.doCleanups()
os._exit(0)
