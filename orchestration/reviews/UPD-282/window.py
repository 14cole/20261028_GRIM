"""window.py CHECKOUT: Coherent - on two selected files in the running window, selected in both orders, and with opposite range-phase signs."""
import os, sys, pathlib
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
T = pathlib.Path(sys.argv[1]).resolve(); sys.path[:0] = [str(T), str(T / "GRIM_Backend" / "tests")]; os.chdir(T)
import numpy as np
from GRIM_Backend.tests import test_plot_window as W
from GRIM_Backend.datasets.grid import RcsGrid
class One(W.WindowTestCase):
    def runTest(self): pass
One.setUpClass(); one = One(); one.setUp(); w = one.window
az, el, f, pol = np.arange(0., 10), np.array([0.]), np.array([9., 10.]), np.array(["VV"])
def grid(value, **extra): return RcsGrid(az, el, f, pol, np.full((10, 1, 2, 1), value, complex), extra=extra)
one.add(grid(3.), "first"); one.add(grid(1.), "second")
one.add(grid(2., range_phase_convention="S~exp(-j*2*k*R)"), "minus"); one.add(grid(5., range_phase_convention="S~exp(+j*2*k*R)"), "plus")
button = next(b for b in w.findChildren(type(w.btn_range_cal)) if b.text() in ("Coherent -", "Coherent −"))
from PySide6.QtCore import QItemSelectionModel
def run(rows):
    w.table.clearSelection()
    for r in rows: w.table.selectionModel().select(w.table.model().index(r, 0), QItemSelectionModel.Select | QItemSelectionModel.Rows)
    n = w.table.rowCount(); button.click(); one.wait(lambda: w.table.rowCount() > n or "refus" in w.status.currentMessage().lower(), 20); one.settle()
    name = w.table.item(w.table.rowCount() - 1, 0).text(); print(rows, "->", name, "| status:", w.status.currentMessage()[:230]); return w.table.rowCount() > n
run([0, 1]); run([1, 0]); run([2, 3])
sys.stdout.flush(); os._exit(0)
