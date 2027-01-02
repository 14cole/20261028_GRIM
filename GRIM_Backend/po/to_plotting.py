"""Shows results of PO Solver, Full Wave and GHOST in Plotting: loads them, selects their cut and plots it."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QItemSelectionModel, QObject, QTimer

from GRIM_Backend.io.batch import _target_path_key
from GRIM_Backend.ui.dataset_actions import DATASET_DIRTY_ROLE, DATASET_PATH_ROLE

_PLOTS = {"azimuths": "_plot_azimuth_rect", "elevations": "_plot_elevation_sweep",
          "frequencies": "_plot_frequency"}
_LISTS = {"azimuths": "azimuth", "elevations": "elevation", "frequencies": "frequency",
          "polarizations": "polarization"}


class PlottingHandover(QObject):
    """Files load in the background, so the plot is drawn once the last of them is there."""

    def __init__(self, window):
        super().__init__(window)
        self._window, self._shown, self._stamps = window, None, {}
        self._timer = QTimer(self)
        self._timer.setInterval(50)
        self._timer.timeout.connect(self._go_on)

    def show(self, shown):
        """``shown`` holds the "files", and the "cut": what it runs "along" and its samples. A "note"
        is told once it is plotted."""
        window = self._window
        window._show_plot_workspace("plotting")
        rows = self._rows()
        stamps = {path: self._stamp(path) for path in shown["files"]}
        # A file that is loaded already is not loaded again, unless it was written anew.
        missing = [path for path, stamp in stamps.items()
                   if _target_path_key(path) not in rows or self._stamps.get(path) != stamp]
        self._stamps.update(stamps)
        self._shown = shown
        if missing:
            window._handle_files_dropped(missing)
        self._go_on()

    def note_loaded(self, files):
        """These files go to the datasets just now, so ``show`` does not load them again."""
        self._stamps.update((path, self._stamp(path)) for path in files)

    @staticmethod
    def _stamp(path):
        try:
            found = Path(path).stat()
        except OSError:
            return None
        return found.st_mtime_ns, found.st_size

    def _rows(self):
        """The last unchanged dataset of each file in the list of datasets."""
        table, rows = self._window.table, {}
        for row in range(table.rowCount()):
            name, file = table.item(row, 0), table.item(row, 1)
            path = str(file.data(DATASET_PATH_ROLE) or "") if file is not None else ""
            if path and not name.data(DATASET_DIRTY_ROLE):
                rows[_target_path_key(path)] = row
        return rows

    def _go_on(self):
        window, keys = self._window, [_target_path_key(path) for path in self._shown["files"]]
        if not {*window._active_import_keys, *window._queued_import_keys}.isdisjoint(keys):
            self._timer.start()
            return
        self._timer.stop()
        rows = self._rows()
        rows = [rows[key] for key in keys if key in rows]
        if not rows or window.main_tabs.currentIndex() != 0:
            return                              # the status line says why a file did not load
        self._plot(rows)

    def _plot(self, rows):
        window, cut = self._window, self._shown["cut"]
        table, flags = window.table, QItemSelectionModel.SelectionFlag
        model = table.selectionModel()
        blocked = model.blockSignals(True)      # one refresh for all the rows
        model.clearSelection()
        model.setCurrentIndex(table.model().index(rows[0], 0), flags.NoUpdate)
        for row in rows:
            model.select(table.model().index(row, 0), flags.Select | flags.Rows)
        model.blockSignals(blocked)
        window._on_dataset_selection_changed()
        window._apply_default_param_selection({
            "units": {"frequency": "GHz", "elevation": "deg", "azimuth": "deg"}, "ranges": set(),
            "selections": {_LISTS[axis]: list(samples) for axis, samples in cut["samples"].items()}})
        table.scrollTo(table.model().index(rows[0], 0))
        table.viewport().update()
        getattr(window, _PLOTS[cut["along"]])()
        if self._shown.get("note"):
            window.status.showMessage(self._shown["note"])
