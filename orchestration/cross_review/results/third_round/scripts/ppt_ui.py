"""Drives GRIM's window: load my files, draw in Plotting, hand over to PPT, read both back."""
import sys, os
from probe_kit import Probe, leave
import numpy as np, math, collections


class Ui:
    def __init__(self, name='x', limit=105):
        self.p = Probe(name, limit=limit)
        self.w = self.p.window()
        self.ppt = self.w.ppt_workspace
        self.ids, self.grids, self.names = {}, {}, {}
        from PySide6.QtCore import QItemSelectionModel, Qt
        self.flags, self.Qt = QItemSelectionModel.SelectionFlag, Qt

    def add(self, name, grid):
        i = self.w._add_dataset_row(grid, name, 'made', file_name=f'{name}.grim', dirty=False)
        self.ids[name], self.grids[name], self.names[i] = i, grid, name
        return i

    def row(self, name):
        w = self.w
        return [w.table.item(r, 0).text() for r in range(w.table.rowCount())].index(name)

    def tab(self, label):
        t = self.w.main_tabs
        t.setCurrentIndex([t.tabText(i) for i in range(t.count())].index(label)); self.p.pump()

    def select(self, *names):
        """The last one becomes the active dataset."""
        w = self.w; w.table.clearSelection()
        for n in names:
            w.table.selectionModel().setCurrentIndex(w.table.model().index(self.row(n), 0), self.flags.Select | self.flags.Rows)
        self.p.pump()

    def choose(self, **wanted):
        w = self.w; lists = {'pol': w.list_pol, 'f': w.list_freq, 'el': w.list_elev, 'az': w.list_az}
        for name, values in wanted.items():
            shown = lists[name].coordinate_values()
            if isinstance(values, str) and values == 'all': rows = list(range(len(shown)))
            else:
                values = np.atleast_1d(values)
                rows = [i for i, v in enumerate(shown) if (str(v) in values if name == 'pol' else np.isclose(float(v), np.asarray(values, float), atol=1e-6, rtol=1e-12).any())]
            lists[name].select_rows(rows, clear=True)
        self.p.pump()

    def draw(self, mode, page='plotting'):
        self.w.status.showMessage('')
        self.w._plot_controls_by_tab[page][mode].click()
        self.p.pump(lambda: not getattr(self.w, '_ordinary_plot_pending', False), what='the plot')
        return self.w.status.currentMessage()

    def curves(self):
        out = []
        for line in self.w.plot_ax.lines:
            key = getattr(line, '_grim_dataset_key', None)
            if key in self.names:
                out.append((self.names[key], np.asarray(line.get_xdata(), float), np.asarray(line.get_ydata(), float), line.get_label()))
        return out

    def handover(self):
        """'Use current Plotting setup', then Build Preview. Returns the refusal or None."""
        self.tab('PPT')
        self.ppt._last_error = ''
        self.ppt._use_current_plot_setup(); self.p.pump()
        if self.ppt._last_error: return self.ppt._last_error
        return self.build()

    def build(self):
        self.ppt._last_error = ''
        ok = self.ppt.build_preview(); self.p.pump()
        return None if ok else (self.ppt._last_error or self.ppt.status_label.text())

    def plots(self):
        return [s.plot for slide in self.ppt.preview_plan.slides for s in slide.plots]

    def used(self):
        return [self.names[i] for i in self.ppt.selected_dataset_ids()]


def points(x, y, limits=None, polar=False, scale=1.0):
    x, y = np.asarray(x, float) * scale, np.asarray(y, float)
    keep = np.isfinite(x) & np.isfinite(y)
    if limits is not None: keep &= (x >= min(limits) - 1e-6) & (x <= max(limits) + 1e-6)
    x = np.mod(x[keep] + 1e-6, 360) if polar else x[keep]
    return {(round(float(a), 3), round(float(b), 3)) for a, b in zip(x, y[keep])}


def segments(x, y, limits=None, scale=1.0):
    x, y = np.asarray(x, float) * scale, np.asarray(y, float)
    keep = np.isfinite(x) & np.isfinite(y)
    if limits is not None: keep &= (x >= min(limits) - 1e-6) & (x <= max(limits) + 1e-6)
    both = np.flatnonzero(keep[:-1] & keep[1:])
    return {(round(float(x[j]), 3), round(float(x[j + 1]), 3)) for j in both}
