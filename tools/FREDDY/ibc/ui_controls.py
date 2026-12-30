"""Shared Qt variable bindings, widget factories, and native dialogs."""
from __future__ import annotations

import os
from typing import Callable
from .plot import fixed_color_limits, format_readout

try:
    from PySide6.QtCore import QObject, QPointF, QRectF, QSignalBlocker, QSize, Qt, QTimer, Signal
    from PySide6.QtGui import QAction, QColor, QFont, QPainter, QPen
    from PySide6.QtWidgets import (
        QApplication,
        QButtonGroup,
        QCheckBox,
        QComboBox,
        QDialog,
        QDialogButtonBox,
        QFileDialog,
        QFrame,
        QGridLayout,
        QGroupBox,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QListWidget,
        QMainWindow,
        QMessageBox,
        QProgressBar,
        QPushButton,
        QScrollArea,
        QSizePolicy,
        QStackedWidget,
        QSplitter,
        QToolButton,
        QVBoxLayout,
        QWidget,
    )

    QT_AVAILABLE = True
except Exception:  # pragma: no cover - lets the module import without a GUI toolkit
    QT_AVAILABLE = False
    # Minimal fallbacks so module-level class definitions still import; main() raises
    # a friendly error and any GUI use fails loudly at call time.
    QObject = QWidget = QMainWindow = QDialog = QToolButton = QLabel = object  # type: ignore[assignment,misc]

    def Signal(*_args: object, **_kwargs: object) -> None:  # type: ignore[misc]
        return None


def accept_as_copy(event) -> None:
    """Take dragged files as a copy, so that the originals stay in their folder.

    With Shift held, Windows Explorer proposes to move files, and it removes
    the originals once a program accepts that. If a source allows nothing but
    a move, Qt keeps the move, and the files are refused.
    """
    event.setDropAction(Qt.DropAction.CopyAction)
    event.setAccepted(event.dropAction() != Qt.DropAction.MoveAction)


class ElidedLabel(QLabel):
    """One-line label that leaves out its middle, keeping the trailing values,
    instead of widening its row. Its tooltip then has the whole text."""

    def minimumSizeHint(self):
        return QSize(0, super().minimumSizeHint().height())

    def paintEvent(self, _event):
        rect = self.contentsRect()
        text = self.fontMetrics().elidedText(self.text(), Qt.ElideMiddle, rect.width())
        self.setToolTip(self.text() if text != self.text() else '')
        painter = QPainter(self)
        self.style().drawItemText(painter, rect, self.alignment(), self.palette(), self.isEnabled(), text, self.foregroundRole())
        painter.end()


class StringVar(QObject):
    """Lightweight ``tk.StringVar`` work-alike backed by a Qt signal."""

    valueChanged = Signal(str)

    def __init__(self, value: object = "") -> None:
        super().__init__()
        self._value = self.default = str(value)
        self.combo = None  # its list of choices, if it has one

    def get(self) -> str:
        return self._value

    def set(self, value: object) -> None:
        new = str(value)
        if new == self._value:
            return  # idempotent guard breaks bidirectional signal recursion
        self._value = new
        if self.valueChanged is not None:
            self.valueChanged.emit(new)

class BooleanVar(QObject):
    """Lightweight ``tk.BooleanVar`` work-alike backed by a Qt signal."""

    valueChanged = Signal(bool)

    def __init__(self, value: object = False) -> None:
        super().__init__()
        self._value = self.default = bool(value)

    def get(self) -> bool:
        return self._value

    def set(self, value: object) -> None:
        new = bool(value)
        if new == self._value:
            return
        self._value = new
        if self.valueChanged is not None:
            self.valueChanged.emit(new)

def bind_line_edit(var: StringVar, edit: QLineEdit) -> None:
    """Two-way bind a StringVar to a QLineEdit (with re-entrancy guard)."""
    edit.setText(var.get())
    guard = {"on": False}

    def from_widget(text: str) -> None:
        if guard["on"]:
            return
        guard["on"] = True
        var.set(text)
        guard["on"] = False

    def from_var(value: str) -> None:
        if guard["on"]:
            return
        guard["on"] = True
        if edit.text() != value:
            edit.setText(value)
        guard["on"] = False

    edit.textChanged.connect(from_widget)
    var.valueChanged.connect(from_var)

def bind_check_box(var: BooleanVar, box: QCheckBox) -> None:
    """Two-way bind a BooleanVar to a QCheckBox."""
    box.setChecked(var.get())
    guard = {"on": False}

    def from_widget(_state: object) -> None:
        if guard["on"]:
            return
        guard["on"] = True
        var.set(box.isChecked())
        guard["on"] = False

    def from_var(value: bool) -> None:
        if guard["on"]:
            return
        guard["on"] = True
        if box.isChecked() != value:
            box.setChecked(value)
        guard["on"] = False

    box.toggled.connect(from_widget)
    var.valueChanged.connect(from_var)

def bind_combo_box(var: StringVar, combo: QComboBox) -> None:
    """Two-way bind a StringVar to a (populated) QComboBox."""
    var.combo = combo
    idx = combo.findText(var.get())
    if idx >= 0:
        combo.setCurrentIndex(idx)
    elif combo.isEditable():
        combo.setCurrentText(var.get())
    guard = {"on": False}

    def from_widget(text: str) -> None:
        if guard["on"]:
            return
        guard["on"] = True
        var.set(text)
        guard["on"] = False

    def from_var(value: str) -> None:
        if guard["on"]:
            return
        guard["on"] = True
        if combo.currentText() != value:
            j = combo.findText(value)
            if j >= 0:
                combo.setCurrentIndex(j)
            elif combo.isEditable():
                combo.setCurrentText(value)
        guard["on"] = False

    combo.currentTextChanged.connect(from_widget)
    var.valueChanged.connect(from_var)

def make_combo(
    values: object,
    var: StringVar,
    *,
    width: int | None = None,
    on_change: Callable[[], None] | None = None,
) -> QComboBox:
    """Build a non-editable QComboBox bound to ``var``."""
    combo = QComboBox()
    combo.addItems([str(v) for v in values])
    bind_combo_box(var, combo)
    if width is not None:
        combo.setMinimumWidth(width)
    if on_change is not None:
        combo.currentTextChanged.connect(lambda _t: on_change())
    return combo

def _qt_filter(filetypes: object) -> str:
    """Convert a tkinter ``filetypes`` list into a Qt name filter string."""
    if not filetypes:
        return ""
    parts = []
    for name, patterns in filetypes:  # type: ignore[misc]
        pats = " ".join(
            "*" if tok in ("*.*", "*", "") else tok
            for tok in str(patterns).replace(",", " ").replace(";", " ").split()
        )
        parts.append(f"{name} ({pats or '*'})")
    return ";;".join(parts)

class _MessageBox:
    """tkinter ``messagebox`` work-alike backed by QMessageBox."""

    @staticmethod
    def _parent(kw: dict) -> QWidget | None:
        """The window that the message belongs to and takes its colors from: the main window in use, if none is given."""
        if kw.get("parent"):
            return kw["parent"]
        window = QApplication.activeWindow()
        # A progress window closes by itself and would destroy the message with it.
        while window is not None and not isinstance(window, QMainWindow) and window.parentWidget() is not None:
            window = window.parentWidget().window()
        # No window is active if a long run ends while the user works in another program.
        return window or next((w for w in QApplication.topLevelWidgets()
                               if isinstance(w, QMainWindow) and w.isVisible()), None)

    @staticmethod
    def showwarning(title: str = "", message: str = "", **kw: object) -> None:
        QMessageBox.warning(_MessageBox._parent(kw), str(title), str(message))

    @staticmethod
    def showerror(title: str = "", message: str = "", **kw: object) -> None:
        QMessageBox.critical(_MessageBox._parent(kw), str(title), str(message))

    @staticmethod
    def askyesno(title: str = "", message: str = "", **kw: object) -> bool:
        buttons = getattr(QMessageBox, "StandardButton", QMessageBox)
        answer = QMessageBox.question(
            _MessageBox._parent(kw),
            str(title),
            str(message),
            buttons.Yes | buttons.No,
            buttons.No,
        )
        return answer == buttons.Yes

class _FileDialog:
    """tkinter ``filedialog`` work-alike backed by QFileDialog."""

    @staticmethod
    def askopenfilename(**kw: object) -> str:
        path, _ = QFileDialog.getOpenFileName(
            kw.get("parent"), str(kw.get("title", "")), "", _qt_filter(kw.get("filetypes"))
        )
        return path

    @staticmethod
    def asksaveasfilename(**kw: object) -> str:
        path, _ = QFileDialog.getSaveFileName(
            kw.get("parent"), str(kw.get("title", "")), str(kw.get("initialfile", "")),
            _qt_filter(kw.get("filetypes"))
        )
        ext = str(kw.get("defaultextension", ""))
        if path and ext and not os.path.splitext(path)[1]:
            path = path + ext
            # The window has asked about the name without its ending.
            if os.path.exists(path) and not _MessageBox.askyesno(
                    "Replace file?", f"{path} already exists. Replace it?", parent=kw.get("parent")):
                return ""
        return path

    @staticmethod
    def askdirectory(**kw: object) -> str:
        return QFileDialog.getExistingDirectory(
            kw.get("parent"), str(kw.get("title", "")), str(kw.get("initialdir", ""))
        )

messagebox = _MessageBox()

filedialog = _FileDialog()


class ColorScaleControls(QWidget):
    """Automatic or fixed color-map limits for one results workspace.

    Fixed limits are remembered per plotted quantity, so a dB scale is never
    applied to phase, and they survive new runs: maps of different stacks
    keep one scale for side-by-side comparison.
    """

    changed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.limits: dict[str, tuple[float, float]] = {}
        self._key: str | None = None
        self._auto: tuple[float, float] | None = None
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.label = QLabel("Color scale")
        self.auto = QCheckBox("Auto")
        self.auto.setToolTip("Clear to fix the limits for later runs too")
        self.low = QLineEdit()
        self.high = QLineEdit()
        layout.addWidget(self.label)
        layout.addWidget(self.auto)
        for name, edit in (("Min", self.low), ("Max", self.high)):
            edit.setMaximumWidth(90)
            edit.editingFinished.connect(self._edited)
            layout.addWidget(QLabel(name))
            layout.addWidget(edit)
        layout.addStretch(1)
        self.auto.toggled.connect(self._auto_toggled)
        self.clear()

    @property
    def extend(self) -> str:
        """Colorbar ends: fixed limits can clip data, so both ends get arrows."""
        return "both" if self._key in self.limits else "neither"

    def clear(self) -> None:
        """No map is drawn, so there is nothing to scale."""
        self._key = self._auto = None
        self._title = "Color scale"
        self._show((None, None))

    def limits_for(
        self, key: str, label: str, auto: tuple[float, float] | None
    ) -> tuple[float | None, float | None]:
        """Activate the map quantity ``key``; return its fixed limits, else ``auto``."""
        self._key, self._auto = key, auto
        self._title = f"Color scale · {label}"
        limits = self.limits.get(key) or auto or (None, None)
        self._show(limits)
        return limits

    def _show(self, limits: tuple[float | None, float | None]) -> None:
        fixed = self._key in self.limits
        self.label.setText(self._title)
        blocker = QSignalBlocker(self.auto)
        self.auto.setChecked(not fixed)
        del blocker
        self.auto.setEnabled(fixed or self._auto is not None)
        for edit, value in zip((self.low, self.high), limits):
            edit.setText("" if value is None else format_readout(value))
            edit.setEnabled(fixed)

    def _auto_toggled(self, auto: bool) -> None:
        if self._key is None:
            return
        if auto:
            self.limits.pop(self._key, None)
        elif self._auto is not None:
            # Lock the scale on screen; the user then types round limits.
            low, high = self._auto
            if high <= low:  # a flat map needs a nonzero interval
                pad = abs(low) * 0.05 or 1.0
                low, high = low - pad, high + pad
            self.limits[self._key] = (low, high)
        self.changed.emit()

    def _edited(self) -> None:
        stored = self.limits.get(self._key) if self._key is not None else None
        if stored is None:
            return
        try:
            limits = fixed_color_limits(self.low.text(), self.high.text())
        except ValueError as exc:
            # Often half an edit, e.g. a new Min above the old Max: keep the
            # typed text and the drawn scale until the pair is valid.
            self.label.setText(f"{self._title} · {exc}")
            return
        self.label.setText(self._title)
        # Compare what is displayed so an untouched, rounded field is a no-op.
        if [format_readout(v) for v in limits] != [format_readout(v) for v in stored]:
            self.limits[self._key] = limits
            self.changed.emit()


class CollapsibleFrame(QWidget):
    """A section with a clickable header that shows/hides its body."""

    def __init__(
        self,
        text: str,
        *,
        expanded: bool = True,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._text = text
        self._expanded = expanded

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._header = QToolButton()
        self._header.setObjectName("CollapsibleHeader")
        self._header.setCursor(Qt.PointingHandCursor)
        self._header.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self._header.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._header.clicked.connect(self.toggle)
        outer.addWidget(self._header)

        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setFrameShadow(QFrame.Sunken)
        outer.addWidget(separator)

        self.body = QWidget()
        outer.addWidget(self.body)

        self._refresh_label()
        self.body.setVisible(expanded)

    def _refresh_label(self) -> None:
        arrow = "▾" if self._expanded else "▸"
        self._header.setText(f"{arrow}  {self._text}")

    def toggle(self) -> None:
        if self._expanded:
            self.collapse()
        else:
            self.expand()

    def expand(self) -> None:
        if self._expanded:
            return
        self._expanded = True
        self._refresh_label()
        self.body.setVisible(True)

    def collapse(self) -> None:
        if not self._expanded:
            return
        self._expanded = False
        self._refresh_label()
        self.body.setVisible(False)


class AdvancedButton(QToolButton):
    """Shows the rarely used settings of a results page; closed at first."""

    def __init__(self, panel: QWidget) -> None:
        super().__init__()
        self.setObjectName("CollapsibleHeader")
        self.setCheckable(True)
        self.toggled.connect(panel.setVisible)
        self.toggled.connect(self._label)
        panel.hide()
        self._label(False)

    def _label(self, shown: bool) -> None:
        self.setText(("▾" if shown else "▸") + "  Advanced")
