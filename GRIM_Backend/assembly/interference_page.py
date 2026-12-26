"""The Interference page: how the waves of the vehicle's parts add up at one angle."""
import numpy as np
from PySide6.QtCore import QSignalBlocker, QSize, Qt, Signal
from PySide6.QtWidgets import (
    QDoubleSpinBox, QHBoxLayout, QHeaderView, QLabel, QPushButton, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

START_TEXT = "Build the vehicle to see here how its parts add up at one angle."
COLUMNS = (
    ("Part", "Each part is an arrow below: its length is the strength of its wave, its direction the phase."),
    ("Alone (dBsm)", "The RCS of this part on its own at this angle."),
    ("Phase to the rest (°)", "0: it adds fully to the rest of the vehicle.\n±180: it works against the rest."),
    ("If removed (dB)", "How the whole vehicle changes at this angle when this part is left out.\n"
                        "Negative: the RCS goes down without it."),
)


class _StoredAngle(QDoubleSpinBox):
    """An azimuth that steps from one stored angle to the next."""

    angles = np.zeros(1)

    def textFromValue(self, value):
        return f"{value:g}"

    def stepBy(self, steps):
        place = int(np.argmin(np.abs(self.angles - self.value()))) + steps
        self.setValue(float(self.angles[min(max(place, 0), len(self.angles) - 1)]))


def _decibels(power):
    with np.errstate(divide="ignore", invalid="ignore"):
        return float(10*np.log10(power))


def _number(value, decimals, sign=""):
    if not np.isfinite(value):
        return "–" if np.isnan(value) else "none"
    return f"{round(value, decimals) + 0.:{sign}.{decimals}f}"          # + 0. for no "-0"


class InterferencePage(QWidget):
    angle_chosen = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.parts = None
        self._palette = {"panel_bg": "#ffffff", "text": "#1f2937", "border": "#cbd5e1", "muted": "#64748b"}
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.azimuth = _StoredAngle(self)
        self.azimuth.setDecimals(4)
        self.azimuth.setRange(-720., 720.)
        self.azimuth.setSuffix("°")
        self.azimuth.setKeyboardTracking(False)
        self.azimuth.setToolTip("Or click an angle in the plot under Results.")
        self.azimuth.valueChanged.connect(self.angle_chosen)
        self.sample = QLabel(self)
        self.sample.setToolTip("As chosen under Results.")
        self.single = QPushButton("Single points and lines…", self)
        self.single.setToolTip("Every placement at this angle, and what another strength or phase would do.")
        row.addWidget(QLabel("Azimuth", self))
        row.addWidget(self.azimuth)
        row.addWidget(self.sample)
        row.addStretch(1)
        row.addWidget(self.single)
        layout.addLayout(row)
        self.table = QTableWidget(0, len(COLUMNS), self)
        self.table.setHorizontalHeaderLabels([name for name, _tip in COLUMNS])
        for column, (_name, tip) in enumerate(COLUMNS):
            self.table.horizontalHeaderItem(column).setToolTip(tip)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeToContents)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(25)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.NoSelection)
        self.table.setIconSize(QSize(26, 12))
        layout.addWidget(self.table)
        self.figure = Figure(figsize=(5, 4), dpi=100)
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setMinimumHeight(180)
        self.axes = self.figure.add_axes((0, 0, 1, 1))
        layout.addWidget(self.canvas, 1)
        self.message = QLabel(self)
        self.message.setWordWrap(True)
        self.message.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.message, 1)
        self.show_parts(None)

    def apply_application_palette(self, palette):
        self._palette = dict(self._palette, **palette)
        self.setStyleSheet("QLabel { border: none; background: transparent; }")
        self._draw()

    def show_parts(self, parts, message=""):
        """Show the parts at one angle, or say why there are none.

        ``parts`` holds the stored ``azimuths``, the ``azimuth``, ``frequency``, ``elevation`` and
        ``polarization``, and the ``rows`` with the label, icon, color, line style and complex field
        of each part. The first row is the whole vehicle.
        """

        self.parts = parts
        for widget in (self.azimuth, self.table, self.canvas):
            widget.setVisible(parts is not None)
        self.single.setEnabled(parts is not None)
        self.message.setVisible(parts is None)
        self.message.setText(message or START_TEXT)
        self.sample.setText("" if parts is None else
                            f"{parts['frequency']:g} GHz, elevation {parts['elevation']:g}°, {parts['polarization']}")
        if parts is not None:
            self.azimuth.angles = parts["azimuths"]
            with QSignalBlocker(self.azimuth):
                self.azimuth.setValue(parts["azimuth"])
            self._fill_table(parts["rows"])
        self._draw()

    def _fill_table(self, rows):
        self.table.setRowCount(len(rows))
        whole = rows[0]["field"]
        for index, row in enumerate(rows):
            field, texts = row["field"], [row["label"]]
            texts.append(_number(_decibels(4*np.pi*abs(field)**2), 1))
            if index:
                rest = whole - field
                turned = np.degrees(np.angle(field*np.conj(rest))) if field and rest else np.nan
                change = _decibels(abs(rest)**2) - _decibels(abs(whole)**2) if whole else np.nan
                texts += [_number(turned, 0), "none left" if np.isneginf(change) else
                          "0.0" if abs(change) < .05 else _number(change, 1, "+")]
            else:
                texts += ["", ""]
            for column, text in enumerate(texts):
                item = QTableWidgetItem(text)
                item.setFlags(Qt.ItemIsEnabled)
                if column:
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                else:
                    item.setIcon(row["icon"])
                font = item.font()
                font.setBold(index == 0)
                item.setFont(font)
                self.table.setItem(index, column, item)
        # Every part shows when there is room; many scroll.
        shown = min(len(rows), 9)
        self.table.setFixedHeight(self.table.horizontalHeader().sizeHint().height() + 2*self.table.frameWidth()
                                  + 2 + shown*self.table.verticalHeader().defaultSectionSize())

    def _draw(self):
        """The waves as arrows, tip to tail, and that of the whole vehicle from the start to the end."""
        axes = self.axes
        axes.clear()
        axes.set_axis_off()
        self.figure.set_facecolor(self._palette["panel_bg"])
        rows = [] if self.parts is None else self.parts["rows"]
        fields = np.array([row["field"] for row in rows], dtype=complex)
        if len(rows) and np.all(np.isfinite(fields)):
            corners = np.append(0., np.cumsum(fields[1:]))
            size = max(np.ptp(corners.real), np.ptp(corners.imag))
            if size > 0:
                self._arrow(0., fields[0], rows[0], size, width=7.)
                for start, field, row in zip(corners, fields[1:], rows[1:]):
                    self._arrow(start, field, row, size, width=2.4)
                axes.plot(0., 0., "o", color=self._palette["muted"], markersize=8, zorder=4)
                axes.set_aspect("equal", adjustable="datalim")
                axes.margins(.12)
        self.canvas.draw_idle()

    def _arrow(self, start, field, row, size, *, width):
        if abs(field) < .004*size:
            return                              # shorter than its line is wide
        end = start + field
        self.axes.plot([start.real, end.real], [start.imag, end.imag], color=row["color"],
                       linewidth=width, linestyle=row["style"], solid_capstyle="butt", zorder=2)
        if abs(field) > .03*size:
            self.axes.plot(end.real, end.imag, marker=(3, 0, np.degrees(np.angle(field)) - 90.),
                           markersize=9. + 1.8*width, color=row["color"], zorder=3 if width < 5 else 2)
