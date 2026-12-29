"""Read the plotted B minus A trace in the real offscreen Qt window."""
import unittest

import numpy as np
from GRIM_Backend.tests.test_plot_window import WindowTestCase
from GRIM_Backend.datasets.grid import RcsGrid
from compare import AZ, db, scenarios, save


class Readback(WindowTestCase):
    def test_compare(self):
        w = self.window
        self.set_auto_plot(False)
        w.combo_plot_scale.setCurrentIndex(w.combo_plot_scale.findData("dbsm"))
        rows = []
        for name, a, b in scenarios(81):
            if name not in ("turn", "local5", "zero", "gain+5", "wider_null"):
                continue
            for label, values in (("B", b), ("A", a)):
                self.add(RcsGrid(AZ, [0.], [10.], ["VV"],
                                 rcs=values.astype(complex)[:, None, None, None],
                                 units=dict(azimuth="deg", elevation="deg", frequency="GHz")),
                         name + label)
            self.select(2*len(rows), 2*len(rows)+1)
            for listing in (w.list_az, w.list_freq, w.list_pol, w.list_elev):
                listing.selectAll()
            self.click("compare")
            w.plot_canvas.draw()
            top, residual = w.plot_figure._grim_compare_axes
            line, = [line for line in residual.lines if len(line.get_xdata()) > 2]
            x, y = np.asarray(line.get_xdata()), np.asarray(line.get_ydata())
            expected = db(b)-db(a)
            np.testing.assert_allclose(x, AZ, atol=1e-9)
            ok = np.isfinite(expected)
            error = np.max(np.abs(y[ok]-expected[ok]))
            print(name, len(x), error, line.get_label(), top.get_title(),
                  np.isfinite(y[~ok]).sum(), w.status.currentMessage())
            self.assertLess(error, 1e-4)
            rows.append(dict(case=name, n=len(x), valid=ok.sum(), max_error_db=error,
                             drawn_finite_at_zero=np.isfinite(y[~ok]).sum(),
                             label=line.get_label(), title=top.get_title().replace("\n"," | ")))
        save("window.csv",rows)


if __name__ == "__main__":
    unittest.main()
