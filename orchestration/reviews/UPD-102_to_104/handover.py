"""Does Plotting draw what the PO Solver tab draws, and does the note say so when it can't? handover.py [PART OF A NAME]"""
import os, sys, time
from pathlib import Path
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))
import numpy as np
import tests.test_po_solver as t
from tests.test_po_solver import *   # noqa
A = lambda a, b, s: tuple(np.arange(a, b, float(s)))
CASES = {
    'other frequencies': (((A(0,360,30), (0.,), (3.,)), (A(0,360,30), (0.,), (4.,))), 'azimuths'),
    'coarse and fine': (((A(0,360,30), (0.,), (3.,)), (A(0,360,10), (0.,), (3.,))), 'azimuths'),
    'two halves': (((A(0,181,30), (0.,), (3.,)), (A(180,360,30), (0.,), (3.,))), 'azimuths'),
    'in between': (((A(0,360,30), (0.,), (3.,)), (A(15,360,30), (0.,), (3.,))), 'azimuths'),
    'two bands': ((((0., 30.), (0.,), (2.,3.,4.)), ((0., 30.), (0.,), (5.,6.,7.))), 'frequencies'),
    'three bands': ((((0., 30.), (0.,), (2.,3.,4.)), ((0., 30.), (0.,), (3.,4.,5.)), ((0., 30.), (0.,), (2.5, 6.))), 'frequencies'),
    'one inside the other two': (((A(0,360,30), (0.,), (3.,)), (A(30,100,30), (0.,), (3.,)), (A(60,300,20), (0.,), (3.,))), 'azimuths'),
    'one look and a sweep': (((A(0,360,30), (0.,), (3.,)), ((95.,), (0.,), (3.,))), 'azimuths'),
    'signed and unsigned': (((A(0,360,30), (0.,), (3.,)), (A(-180,180,30), (0.,), (3.,))), 'azimuths'),
    'closed and open sweep': (((A(0,361,30), (0.,), (3.,)), (A(0,360,30), (0.,), (3.,))), 'azimuths'),
    'elevations': ((((0., 90.), (-10., 0., 10.), (3.,)), ((0., 90.), (0., 5., 10., 20.), (3.,))), 'elevations'),
    'only one elevation in common': (((A(0,360,30), (0.,5.), (3.,)), (A(0,360,30), (5.,10.), (3.,))), 'azimuths'),
    'one not at the chosen elevation': (((A(0,360,30), (0.,), (3.,)), (A(0,360,30), (10.,), (3.,)), (A(0,360,15), (10.,), (3.,))), 'azimuths'),
}


class W(t.MainWindow):
    def runTest(self): pass
    def go(self, name, order):
        sets, along = CASES[name]; rng = np.random.default_rng(2); names = 'one two three'.split()[:len(sets)]
        w, tab = self.window, self.window.po_solver; w.main_tabs.setCurrentWidget(tab); page, plot = tab.workspace, tab.workspace.plot; page.show()
        for n, axes in zip(names, sets): self.write_run(self.dir/f'{n}.grim', float(rng.uniform(.2, 5)), *axes)
        for k in order: page.open_result(str(self.dir/f'{names[k]}.grim'))
        plot.along.setCurrentIndex(max(0, plot.along.findData(along))); plot._along_changed()
        found, missing = plot.curves(); numbers = (lambda s: np.round(np.asarray(s) % 360, 6).tolist()) if along == 'azimuths' else (lambda s: np.round(s, 6).tolist())   # 350 and -10 are one direction
        want = {r.name: dict(zip(numbers(s), np.round(l, 3).tolist())) for r, n, s, l in found}
        page.plotting_button.click()
        self.until(lambda: not w._po_handover._timer.isActive() and not w._background_job_active())
        for _ in range(20): self.app.processEvents(); time.sleep(.005)
        got = {}
        for a in w.plot_figure.axes:
            for l in a.lines:
                x, y = np.asarray(l.get_xdata(), float), np.asarray(l.get_ydata(), float); ok = np.isfinite(y); label = str(l.get_label()).split(' ')[0]
                if label in names and len(x) and ok.any(): got[label] = dict(zip(numbers(x[ok]), np.round(y[ok], 3).tolist()))
        short = sorted(n for n in want if want[n] != got.get(n)); note = '' if page.error.isHidden() else page.error.text()
        told = sorted(n for n in want if note and n in note.split('. It draws')[0].split('all of ')[-1].split(' and '))
        size = lambda d: {k: len(v) for k, v in d.items()}
        print(f'{"right" if short == told else "WRONG"} {name}, {" ".join(names[k] for k in order)}: PO {size(want)}{", left out " + str(missing) if missing else ""}; Plotting {size(got)}; cut short {short}; note: {note!r}', flush=True)


for name in CASES:
    if len(sys.argv) > 1 and not any(a in name for a in sys.argv[1:]): continue
    n = len(CASES[name][0])
    for order in ((0, 1), (1, 0)) if n == 2 else ((0, 1, 2), (2, 0, 1)):
        c = W(); c.setUp()
        try: c.go(name, order)
        finally: c.doCleanups()
sys.stdout.flush(); os._exit(0)
