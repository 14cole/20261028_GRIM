"""Around finding 3: does Plotting draw what the PO Solver tab draws, for two runs with other samples?"""
import os, sys
from pathlib import Path
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))
import numpy as np
import tests.test_po_solver as t
from tests.test_po_solver import *   # noqa
A, F, E = (lambda a, b, s: tuple(np.arange(a, b, float(s)))), None, None
CASES = {
    'other frequencies, along azimuth': ((A(0,360,30), (0.,), (3.,)), (A(0,360,30), (0.,), (4.,)), 'azimuths'),
    'coarse and fine azimuths': ((A(0,360,30), (0.,), (3.,)), (A(0,360,10), (0.,), (3.,)), 'azimuths'),
    'left and right half': ((A(0,181,30), (0.,), (3.,)), (A(180,360,30), (0.,), (3.,)), 'azimuths'),
    'azimuths that lie between': ((A(0,360,30), (0.,), (3.,)), (A(15,360,30), (0.,), (3.,)), 'azimuths'),
    'two bands, along frequency': (((0., 30.), (0.,), (2.,3.,4.)), ((0., 30.), (0.,), (5.,6.,7.)), 'frequencies'),
    'bands that overlap': (((0., 30.), (0.,), (2.,3.,4.)), ((0., 30.), (0.,), (3.,4.,5.)), 'frequencies'),
    'other elevations': ((A(0,360,30), (0.,), (3.,)), (A(0,360,30), (10.,), (3.,)), 'azimuths'),
    'only one elevation in common': ((A(0,360,30), (0.,5.), (3.,)), (A(0,360,30), (5.,10.), (3.,)), 'azimuths'),
}


class W(t.MainWindow):
    def runTest(self): pass
    def go(self, name, swap):
        one, two, along = CASES[name]; rng = np.random.default_rng(2)
        for n, (az, el, fr) in (('one', one), ('two', two)):
            field = rng.uniform(.1, 9, (len(az), len(el), len(fr), 3)).astype(complex)
            RcsGrid(np.array(az), np.array(el), np.array(fr), np.array(['VV','HH','VH']), field, rcs_domain='complex_amplitude').save(str(self.dir/f'{n}.grim'))
        w, tab = self.window, self.window.po_solver; w.main_tabs.setCurrentWidget(tab); plot = tab.workspace.plot
        def run(slot, n):
            g = RcsGrid.load(str(self.dir/f'{n}.grim'))
            return SimpleNamespace(name=n, slot=slot, samples={a: getattr(g, a) for a in ('azimuths','elevations','frequencies')}, levels={str(k): 10*np.log10(g.rcs_power[..., i]) for i, k in enumerate(g.polarizations)})
        order = ('two','one') if swap else ('one','two')
        plot.show_runs([run(i, n) for i, n in enumerate(order)]); plot.along.setCurrentIndex(max(0, plot.along.findData(along))); plot._along_changed()
        found, missing = plot.curves(); want = {r.name: dict(zip(np.round(s,6).tolist(), np.round(l,3).tolist())) for r, n, s, l in found}
        if os.environ.get('TRY'): files = [r.name for r in {id(r): r for r, *_ in found}.values()]
        else: files = list(order)
        tab.show_in_plotting.emit({'files': [str(self.dir/f'{n}.grim') for n in files], 'cut': plot.cut()})
        self.until(lambda: not w._po_handover._timer.isActive() and not w._background_job_active())
        for _ in range(20): self.app.processEvents(); time.sleep(.005)
        got = {}
        for a in w.plot_figure.axes:
            for l in a.lines:
                x, y = np.asarray(l.get_xdata(), float), np.asarray(l.get_ydata(), float); ok = np.isfinite(y)
                if str(l.get_label()).split(' ')[0] in ('one','two') and len(x): got[str(l.get_label()).split(' ')[0]] = dict(zip(np.round(x[ok],6).tolist(), np.round(y[ok],3).tolist()))
        def words(d): return {k: len(v) for k, v in d.items()}
        same = want == got
        print(f'{"same   " if same else "DIFFERS"} {name}, {" then ".join(order)}: PO draws {words(want)}, left out {missing}; Plotting draws {words(got)}' + ('' if same else f' | {w.status.currentMessage()[:150]}'))


for name in CASES:
    for swap in (0, 1):
        c = W(); c.setUp()
        try: c.go(name, swap)
        finally: c.doCleanups()
os._exit(0)
