"""The Results page: RCS along azimuth with bounded archive reads, and each part's share."""
from pathlib import Path
from collections import OrderedDict
from html import escape
import csv
import json
import threading
import zipfile
import numpy as np
from PySide6.QtCore import QObject, QSize, Qt, QThread, Signal, Slot
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFrame, QHBoxLayout, QHeaderView, QLabel,
    QPushButton, QSplitter, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg, NavigationToolbar2QT
from matplotlib.colors import to_hex, to_rgb
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from GRIM_Backend.assembly import status_colors
from GRIM_Backend.assembly.model import is_estimate
from GRIM_Backend.assembly.values import in_words, reading, responses_of, writing
from GRIM_Backend.assembly.vehicle_ui import part_label


def response_axes(path):
    with np.load(path, allow_pickle=False) as archive:
        try:
            units = json.loads(str(np.asarray(archive["units"]).item()))
        except (KeyError, ValueError, TypeError) as exc:
            raise ValueError(f"{Path(path).name}: comparison requires declared 3-D RCS units.") from exc
        required = {"azimuth": "deg", "elevation": "deg", "frequency": "GHz", "rcs_linear_quantity": "sigma_3d", "rcs_log_unit": "dBsm"}
        if not isinstance(units, dict) or any(units.get(key) != value for key, value in required.items()):
            raise ValueError(f"{Path(path).name}: comparison requires sigma_3d / dBsm, degree angles and GHz frequencies.")
        axes = tuple(np.asarray(archive[key]) for key in ("azimuths", "elevations", "frequencies", "polarizations"))
    for axis in axes:
        if axis.ndim != 1 or not len(axis) or len(np.unique(axis)) != len(axis):
            raise ValueError("Comparison axes must be nonempty, unique 1-D samples.")
    for axis in axes[:3]:
        if not np.all(np.isfinite(axis.astype(float))) or np.any(np.diff(axis.astype(float)) <= 0):
            raise ValueError("Comparison angular and frequency axes must be finite and increasing.")
    # Looks are compared after rounding, which single precision is too coarse for.
    return (axes[0].astype(float), *axes[1:])


_CUT_CACHE = OrderedDict()
_CUT_CACHE_LOCK = threading.Lock()
_CUT_CACHE_LIMIT = 16*1024**2
_KNOWN_LIMIT = 256*1024**2      # of the fields of the parts, which take the time


def _response_sample_storage(path):
    """Read only framing metadata; sample members remain streamed below."""
    with np.load(path, allow_pickle=False) as archive:
        def scalar(key, default=None):
            if key not in archive:
                return default
            value = np.asarray(archive[key])
            if value.size != 1:
                raise ValueError(f"Response metadata {key} must be scalar.")
            item = value.reshape(()).item()
            return item.decode('utf-8') if isinstance(item, bytes) else item
        version = scalar('grim_format_version', 1)
        if isinstance(version, bool) or not isinstance(version, int) or version not in (1, 2):
            raise ValueError(f"Unsupported response native version {version!r}.")
        if str(scalar('power_domain', 'linear_rcs')).strip() != 'linear_rcs':
            # Not standard native samples (for example an old archive that
            # the native loader converts on load): read through that loader.
            return None
        if version == 1:
            return 'rcs_power.npy', False, 1.
        kind, domain = scalar('storage_kind'), scalar('storage_domain')
        expected = {'complex': {'rcs_complex'}, 'power': {'rcs_power'},
                    'power_phase': {'rcs_power', 'rcs_phase'}}.get(kind)
        if expected is None or set(archive.files) & {'rcs_complex', 'rcs_power', 'rcs_phase'} != expected:
            raise ValueError('Response contains invalid or conflicting native sample arrays.')
        if domain not in ('physical', 'raw_field') or (domain == 'raw_field' and kind != 'complex'):
            raise ValueError('Response contains an invalid native sample domain.')
        if domain == 'raw_field' and set(archive.files) & {'rcs_amp_real', 'rcs_amp_imag'}:
            raise ValueError('Response contains duplicate raw complex sample arrays.')
        if kind != 'complex':
            return 'rcs_power.npy', False, 1.
        # response_axes already established sigma_3d.
        factor = 4. * np.pi if domain == 'raw_field' else 1.
        return 'rcs_complex.npy', True, factor


def read_response_cut(path, *, frequency, elevation, polarization, cancel_check=lambda: False):
    """Bounded display cache. Publication still verifies full source hashes."""
    if cancel_check():
        raise InterruptedError("Response comparison canceled.")
    path = Path(path).resolve()
    def identity():
        st = path.stat()
        return (str(path), st.st_size, st.st_mtime_ns, st.st_ctime_ns, st.st_ino)
    before = identity()
    key = (before, float(frequency), float(elevation), str(polarization))
    with _CUT_CACHE_LOCK:
        cached = _CUT_CACHE.get(key)
        if cached is not None:
            _CUT_CACHE.move_to_end(key)
            return cached
    result = _read_response_cut(path, frequency=frequency, elevation=elevation,
                                polarization=polarization, cancel_check=cancel_check)
    if identity() != before:
        raise ValueError("Response file changed while reading its cut. Reload the comparison.")
    frozen = tuple(np.frombuffer(np.ascontiguousarray(a).tobytes(), dtype=a.dtype).reshape(a.shape) for a in result)
    cost = sum(a.nbytes for a in frozen)
    if cost <= _CUT_CACHE_LIMIT:
        with _CUT_CACHE_LOCK:
            _CUT_CACHE[key] = frozen
            while len(_CUT_CACHE) > 16 or sum(a.nbytes for values in _CUT_CACHE.values() for a in values) > _CUT_CACHE_LIMIT:
                _CUT_CACHE.popitem(last=False)
    return frozen


def _channel(polarizations, wanted):
    """Which stored polarization is this one, by the names that the build goes by.

    A file with one cross-polarized channel holds it for both, VH and HV.
    """
    names = {"V": "VV", "VERTICAL": "VV", "H": "HH", "HORIZONTAL": "HH"}
    stored = [names.get(name, name) for name in (str(each).strip().upper() for each in polarizations)]
    if wanted not in stored and wanted in ("VH", "HV"):
        wanted = "HV" if wanted == "VH" else "VH"
    if stored.count(wanted) != 1:
        raise ValueError(f"polarization {wanted} is not stored exactly once.")
    return stored.index(wanted)


def _places(path, axes, frequencies, elevations, polarization):
    """Where these elevations, frequencies and this polarization are stored."""
    _az, el, stored, pol = axes
    found = []
    for axis, wanted, text in ((el, elevations, "elevation {:g}°"), (stored, frequencies, "{:g} GHz")):
        near = [np.flatnonzero(np.isclose(axis.astype(float), value, rtol=0, atol=1e-10)) for value in wanted]
        missing = next((value for value, places in zip(wanted, near) if len(places) != 1), None)
        if missing is not None:
            raise ValueError(f"{Path(path).name} does not hold {text.format(missing)}.")
        found.append([int(places[0]) for places in near])
    try:
        return (*found, _channel(pol, str(polarization)))
    except ValueError as exc:
        raise ValueError(f"{Path(path).name}: {exc}") from exc


def read_response_cuts(path, *, cuts, polarization, cancel_check=lambda: False):
    """The azimuths of a response, and its RCS in m2 at each (frequency, elevation), as (cut, azimuth)."""
    if len(cuts) == 1:
        (frequency, elevation), = cuts
        az, db = read_response_cut(path, frequency=frequency, elevation=elevation, polarization=polarization,
                                   cancel_check=cancel_check)
        return az, 10**(db[None]/10)
    from GRIM_Backend.datasets.grid import RcsGrid
    axes = response_axes(path)
    ei, fi, pi = _places(path, axes, *zip(*cuts), polarization)
    if cancel_check():
        raise InterruptedError("Response comparison canceled.")
    power = np.asarray(RcsGrid.load(path).power[..., pi], dtype=float)[:, ei, fi].T
    if np.any(np.isinf(power)) or np.any(power < 0):
        raise ValueError("Response cut contains infinite or negative RCS power.")
    return axes[0], power


def _read_response_cut(path, *, frequency, elevation, polarization, cancel_check=lambda: False):
    """Stream only the selected values from compressed NPY, without a grid copy."""
    az, el, frequencies, pol = axes = response_axes(path)
    (ei,), (fi,), pi = _places(path, axes, [frequency], [elevation], polarization)
    storage = _response_sample_storage(path)
    if storage is None:
        from GRIM_Backend.datasets.grid import RcsGrid
        grid = RcsGrid.load(path, selection={
            'elevation': (float(el[ei]), float(el[ei])),
            'frequency': (float(frequencies[fi]), float(frequencies[fi])),
            'polarization': [str(pol[pi])]})
        values = np.asarray(grid.power[:, 0, 0, 0], dtype=float)
        if np.any(np.isinf(values)) or np.any(values < 0):
            raise ValueError("Response cut contains infinite or negative RCS power.")
        with np.errstate(divide="ignore", invalid="ignore"):
            db = 10*np.log10(np.where(values >= 0, values, np.nan))
        return az, db
    member, complex_samples, power_factor = storage
    with zipfile.ZipFile(path) as archive, archive.open(member) as stream:
        version = np.lib.format.read_magic(stream)
        reader = np.lib.format.read_array_header_1_0 if version == (1, 0) else np.lib.format.read_array_header_2_0
        shape, fortran, dtype = reader(stream)
        if tuple(shape) != (len(az), len(el), len(frequencies), len(pol)) or dtype.kind not in ("c" if complex_samples else "fiu"):
            raise ValueError("Response sample array does not match numeric 4-D axes.")
        data_start = stream.tell()
        values = np.empty(len(az), float)
        for ai in range(len(az)):
            if cancel_check():
                raise InterruptedError("Response comparison canceled.")
            index = int(np.ravel_multi_index((ai, ei, fi, pi), shape, order="F" if fortran else "C"))
            offset = data_start+index*dtype.itemsize
            # Explicit small reads avoid allocating the decompressed gap even
            # for long elevation/frequency axes in a C-order response cube.
            while stream.tell() < offset:
                if cancel_check():
                    raise InterruptedError("Response comparison canceled.")
                remaining = offset-stream.tell()
                if not stream.read(min(256*1024, remaining)):
                    raise ValueError("Truncated response power array.")
            raw = stream.read(dtype.itemsize)
            if len(raw) != dtype.itemsize:
                raise ValueError("Truncated response power array.")
            sample = np.frombuffer(raw, dtype=dtype, count=1)[0]
            if complex_samples:
                if not ((np.isfinite(sample.real) and np.isfinite(sample.imag))
                        or (np.isnan(sample.real) and np.isnan(sample.imag))):
                    raise ValueError('Response contains an invalid complex sample.')
                real, imag = float(sample.real), float(sample.imag)
                values[ai] = (real*real + imag*imag) * power_factor
            else:
                values[ai] = sample
    if np.any(np.isinf(values)) or np.any(values < 0):
        raise ValueError("Response cut contains infinite or negative RCS power.")
    with np.errstate(divide="ignore", invalid="ignore"):
        db = 10*np.log10(np.where(values >= 0, values, np.nan))
    return az, db


def _look(azimuths):
    """Azimuths as looks: -180 and 180 are the same one."""
    return np.round(np.mod(azimuths, 360.), 6) % 360.


_HOLE_STEPS = 2.5


def _sweep_holes(ordered) -> np.ndarray:
    """Which intervals of an increasing axis are holes, not a coarse step.

    The two steps on either side set the scale, so a sweep may change from fine
    to coarse. Two of them must be comparable: with one, a lone sample between
    two holes would make each hole look usual beside the other. An end step is
    taken to go on once past the end, so two coarse steps there are enough and
    two samples alone are never a hole.
    """

    steps = np.diff(ordered)
    around = np.concatenate([[0.0], steps[:1], steps, steps[-1:], [0.0]])
    beside = np.stack([around[:-4], around[1:-3], around[3:-1], around[4:]])
    return steps > _HOLE_STEPS * np.sort(beside, axis=0)[-2]


def _around(azimuths):
    """The looks in order around the turn, the gap after each, and which gaps are holes."""
    looks = np.unique(_look(azimuths))
    gaps = np.diff(looks, append=looks[0] + 360.)
    # Three turns, so that each gap has two on either side.
    hole = _sweep_holes(np.append(0., np.cumsum(np.tile(gaps, 3))))[len(gaps):2*len(gaps)]
    # Two looks close together between wide gaps are a sector too, and half a turn is never a step.
    beside = np.maximum(np.roll(gaps, 1), np.roll(gaps, -1))
    return looks, gaps, hole | (gaps > _HOLE_STEPS*beside) | (gaps >= 180.)


def _covered(built, azimuths):
    """Which azimuths lie in the parts of the turn that the built azimuths cover."""
    looks, _gaps, hole = _around(built)
    wanted = _look(azimuths)
    # Before the first look comes the gap after the last one.
    return ~hole[np.searchsorted(looks, wanted, side="right") - 1] | np.isin(wanted, looks)


def _nearest(azimuths, azimuth):
    """The one of these azimuths that is nearest to this one, the short way around.

    A closed sweep holds one look at both of its ends: that is the one with the nearer number.
    """
    turn = np.abs((azimuths - azimuth + 180.) % 360. - 180.)
    nearest = azimuths[turn <= turn.min() + 1e-6]
    return float(nearest[np.argmin(np.abs(nearest - azimuth))])


def _angle_weights(azimuths):
    """How much of the turn each stored azimuth stands for: half the gap on either side.

    Equal on an even grid. A look that is stored twice, as at -180 and 180, shares one weight.
    Holes, where nothing is stored, and what lies beyond a sector stand for nothing.
    """
    looks, gaps, hole = _around(azimuths)
    # At a hole, the other side counts twice. A look between two holes counts as most do.
    after = np.where(hole, np.nan, gaps)
    before = np.roll(after, 1)
    after, before = np.where(hole, before, after), np.where(np.roll(hole, 1), after, before)
    usual = 1. if hole.all() else np.median(gaps[~hole])
    weights = np.where(np.isnan(after), usual, (before + after)/2)
    place = np.searchsorted(looks, _look(azimuths))
    return (weights/np.bincount(place))[place]


def within_angles(azimuths, start, stop):
    """Which azimuths lie from start up to stop, through 360 where needed."""
    if stop - start >= 360.:
        return np.ones(len(azimuths), dtype=bool)
    offset = np.mod(np.asarray(azimuths, float) - start + 1e-9, 360.)
    return offset <= np.mod(stop - start, 360.) + 2e-9


def _to_db(power):
    with np.errstate(divide="ignore", invalid="ignore"):
        return 10*np.log10(power)


def range_statistics(azimuths, power, chosen):
    """Peak, average and median of RCS (m2) over the chosen azimuths, in dBsm.

    ``power`` can hold several cuts, as (cut, azimuth); each counts the same. The
    average and median are taken in m2, weighted by angle. Unknown samples are
    left out. None when nothing is left.
    """
    used = np.asarray(chosen) & np.isfinite(power)
    if not np.any(used):
        return None
    weights, angles = (np.broadcast_to(each, power.shape)[used] for each in (_angle_weights(azimuths), azimuths))
    values = power[used]
    order = np.argsort(values)
    running = np.cumsum(weights[order])
    half = running[-1]/2
    middle = int(np.searchsorted(running, half*(1 - 1e-6)))
    median = values[order[middle]]
    if abs(running[middle] - half) <= 1e-6*half and middle + 1 < len(order):
        median = (median + values[order[middle + 1]])/2
    peak = int(np.argmax(values))
    return {"peak": float(_to_db(values[peak])), "peak_azimuth": float(angles[peak]),
            "average": float(_to_db(np.average(values, weights=weights))),
            "median": float(_to_db(median))}


def _over_cuts(power):
    """The average over the cuts at each azimuth, without unknown samples."""
    known = np.isfinite(power)
    with np.errstate(invalid="ignore"):
        return np.where(known, power, 0.).sum(axis=0)/known.sum(axis=0)


def _readable(color, background, contrast=3.):
    """The color, moved toward black or white until it stands out on the background."""
    def luminance(rgb):
        rgb = np.asarray(rgb)
        linear = np.where(rgb <= .04045, rgb/12.92, ((rgb + .055)/1.055)**2.4)
        return float(linear @ (.2126, .7152, .0722))
    rgb, behind = np.array(to_rgb(color)), luminance(to_rgb(background))
    target = np.zeros(3) if behind > .18 else np.ones(3)
    for share in np.arange(0., 1.01, .05):
        mixed = rgb + share*(target - rgb)
        low, high = sorted((luminance(mixed), behind))
        if (high + .05)/(low + .05) >= contrast:
            break
    return to_hex(mixed)


def told_apart(paths):
    """The names of files. Those of one name also tell the nearest folder in which they all differ, or their whole path."""

    paths, names = [Path(path) for path in paths], []
    for path in paths:
        alike = [other.parent.parts[::-1] for other in paths if other.stem.casefold() == path.stem.casefold()]
        own = next((level for level, folders in enumerate(zip(*alike))
                    if len({folder.casefold() for folder in folders}) == len(alike)), None)
        folder = path.parent if own is None else path.parent.parts[::-1][own]
        names.append(path.stem if len(alike) == 1 else f"{path.stem} ({folder})")
    return names


class _CutWorker(QObject):
    """Reads the saved curves, then works out each part's field along the cut."""

    done = Signal(object)
    progress = Signal(int, int)
    finished = Signal()

    def __init__(self, paths, selected, cancel, generation=0, plan=None, known=None):
        super().__init__()
        self.paths, self.selected, self.cancel = paths, selected, cancel
        self.generation, self.plan, self.known = generation, plan, {} if known is None else known

    @Slot()
    def run(self):
        result = {"curves": [], "errors": [], "_generation": self.generation}
        try:
            with reading(self.paths[-1][2]):
                axes = response_axes(self.paths[-1][2])
            selection = self.selected or (float(axes[2][0]), float(axes[1][np.argmin(np.abs(axes[1]))]), str(axes[3][0]))
            # None stands for all of them.
            frequencies, elevations = ([float(each) for each in axis] if chosen is None else [chosen]
                                       for chosen, axis in zip(selection, (axes[2], axes[1])))
            cuts = [(frequency, elevation) for elevation in elevations for frequency in frequencies]
            result.update(axes=axes, selected=selection, cuts=cuts)
            for key, label, path in self.paths:
                if self.cancel.is_set():
                    return
                try:
                    with reading(path):
                        result["curves"].append((key, label, *read_response_cuts(
                            path, cuts=cuts, polarization=selection[2], cancel_check=self.cancel.is_set)))
                except Exception as exc:
                    result["errors"].append(in_words(exc))
            if self.plan is not None:
                self.done.emit(dict(result, working=True))
                try:
                    result["shares"] = self._shares(cuts, selection[2], result["curves"])
                except InterruptedError:
                    return
                except Exception as exc:
                    problem = in_words(exc)
                    if problem not in result["errors"]:
                        result["errors"].append(f"The parts could not be shown one by one: {problem}")
        except Exception as exc:
            result["errors"].append(in_words(exc))
        finally:
            self.done.emit(result)
            self.finished.emit()

    def _shares(self, cuts, polarization, curves):
        """Azimuths, and the complex fields of the body and each part in one channel, as (cut, azimuth)."""
        from GRIM_Backend.assembly.calculation.inspector import part_cut

        saved = {key: (az, power) for key, _label, az, power in curves}.get(WHOLE)
        if saved is None:
            raise ValueError("the saved vehicle could not be read.")
        fields = []
        for place, (cut, stored) in enumerate(zip(cuts, saved[1])):
            parts = self.known.get(cut)
            if parts is None:
                if place:
                    self.progress.emit(place + 1, len(cuts))
                with reading(*responses_of(self.plan)):
                    parts = part_cut(self.plan, *cut, self.cancel.is_set)
                size = sum(field.nbytes for _kind, _name, field in parts["parts"]) + parts["body"].nbytes
                if size*(len(self.known) + 1) <= _KNOWN_LIMIT:
                    self.known[cut] = parts
            channel = parts["channels"].index(polarization)
            azimuths = parts["azimuths_deg"]
            fields.append([field[:, channel].copy() for field in (
                parts["body"], *(field for _kind, _name, field in parts["parts"]))])
            power = 4*np.pi*np.abs(sum(fields[-1]))**2
            if (len(power) != len(stored) or not np.allclose(azimuths, saved[0], rtol=0, atol=1e-9)
                    or not np.allclose(power, stored, rtol=1e-4, atol=1e-5*np.nanmax(stored))):
                raise ValueError("a file behind this result has changed since it was built. Build again.")
        keys = BODY, *((kind, name) for kind, name, _field in parts["parts"])
        return {"azimuths": azimuths, "fields": list(zip(keys, map(np.stack, zip(*fields))))}


# (kind, name) of the curves that every build has.
BODY, ADDED, WHOLE = ("body", ""), ("added", ""), ("total", "")
# A second cue next to the color, because parts of two kinds can look alike.
LINE_STYLES = {"point": (0, (1.6, 1.2)), "line": (0, (6, 1.6)), "ring": (0, (3, 1.6)), "piece": (0, (9, 1.6)),
               "variant": (0, (7, 1.6, 1.6, 1.6)),
               "added": (0, (3.5, 1.6))}
VARIANT_COLORS = ("#e24d8b", "#d28e05", "#0aac23", "#9887ef", "#338ced", "#e76624", "#00a888", "#eb6263")
# Which way each axis of the mesh lies, counted from its +y in the azimuth of the result.
SECTORS = (("+x", 270.), ("+y", 0.), ("\u2212x", 90.), ("\u2212y", 180.))
SECTOR_HALF_WIDTH_DEG = 45.
TEXT_SIZE = 9
START_TEXT = "Build the vehicle to see its RCS here, and how much each part adds to it."
COLUMNS = (
    ("Part", "Check a part to draw its curve."),
    ("Peak (dBsm)", "The highest stored RCS within the chosen angles."),
    ("at (°)", "The azimuth of the peak."),
    ("Average (dBsm)", "Average of the RCS in m² over the chosen angles. Parts are ranked by it."),
    ("Median (dBsm)", "Half of the chosen angles lie below this RCS."),
    ("If removed (dB)", "How the average of the whole vehicle changes when this part is left out.\n"
                        "Negative: the average goes down without it.\n"
                        "Parts add up as waves, so these numbers do not add up to a total."),
)


class _AngleBox(QDoubleSpinBox):
    def textFromValue(self, value):
        return f"{value:.7g}"


class _PlotToolbar(NavigationToolbar2QT):
    toolitems = [item for item in NavigationToolbar2QT.toolitems if item[0] != "Subplots"]

    def __init__(self, canvas, parent):
        super().__init__(canvas, parent, coordinates=False)
        self._black_icons = {action: action.icon() for action in self.actions()}

    def tint(self, color):
        """Draw the icons, which are black, in this color."""
        ratio = self.devicePixelRatioF()
        for action, icon in self._black_icons.items():
            if icon.isNull():
                continue
            tinted = QIcon()
            for mode, strength in ((QIcon.Normal, 1.), (QIcon.Disabled, .3)):
                pixmap = QPixmap(self.iconSize()*ratio)
                pixmap.fill(Qt.transparent)
                painter = QPainter(pixmap)
                icon.paint(painter, pixmap.rect())
                ink = QColor(color)
                ink.setAlphaF(strength)
                painter.setCompositionMode(QPainter.CompositionMode_SourceIn)
                painter.fillRect(pixmap.rect(), ink)
                painter.end()
                pixmap.setDevicePixelRatio(ratio)
                tinted.addPixmap(pixmap, mode)
            action.setIcon(tinted)


class ResponseComparison(QWidget):
    """RCS of the built vehicle along azimuth, and what each part adds to it."""

    ready = Signal()
    parts_changed = Signal(object, str)     # each part's field at one angle, or None and why

    def __init__(self, parent=None):
        super().__init__(parent)
        self.plan_provider = lambda: None
        self.color_provider = lambda kind, name: "#94a3b8"
        self.changed_provider = lambda: False
        self._paths, self._thread, self._pending = [], None, None
        self._cancel = threading.Event()
        self._generation = 0
        self._plan = self._last_result = self._home = None
        self._known = {}        # the fields of the parts at the cuts that were shown
        # The angle for the Interference page: a click sets it, before that it is the vehicle's peak.
        self._angle = self._down = None
        # Check marks set by the user, and the curves left out where the user set none.
        self._checks, self._unchecked = {}, {ADDED}
        self._colors, self._rows = {}, []
        self._palette = {"panel_bg": "#ffffff", "text": "#1f2937", "grid": "#cbd5e1", "border": "#cbd5e1", "muted": "#64748b"}
        layout = QVBoxLayout(self)
        controls = QHBoxLayout()
        self.frequency, self.elevation, self.polarization = QComboBox(), QComboBox(), QComboBox()
        for name, combo in (("GHz", self.frequency), ("Elevation", self.elevation), ("Pol", self.polarization)):
            controls.addWidget(QLabel(name))
            controls.addWidget(combo)
            combo.currentIndexChanged.connect(self.refresh)
        controls.addStretch()
        self.add_result = QPushButton("Compare with a saved result…")
        self.add_result.setToolTip("Draw another saved vehicle or variant with this one.")
        self.add_result.clicked.connect(self.add_variant)
        controls.addWidget(self.add_result)
        layout.addLayout(controls)
        angles = QHBoxLayout()
        self.sector = QComboBox()
        self.sector.setToolTip("The angles that the numbers in the table are taken over.")
        self.range_from, self.range_to = _AngleBox(), _AngleBox()
        angles.addWidget(QLabel("Angles"))
        angles.addWidget(self.sector)
        for name, box in (("from", self.range_from), ("to", self.range_to)):
            box.setRange(-720., 720.)
            box.setDecimals(2)
            box.setSuffix("°")
            box.setKeyboardTracking(False)
            box.setToolTip("Azimuth as in the result file. A range may run through 0.")
            box.valueChanged.connect(self._range_edited)
            angles.addWidget(QLabel(name))
            angles.addWidget(box)
        angles.addStretch()
        self.show_difference = QCheckBox("Show the change from the body alone")
        self.show_difference.setToolTip("Draw how many dB the added parts raise or lower the RCS at each angle.\n"
                                        "There is no curve where the body alone returns nothing.")
        self.show_difference.toggled.connect(lambda: self._draw(new_scale=True))
        angles.addWidget(self.show_difference)
        layout.addLayout(angles)
        self.changed_note = QLabel("The vehicle has changed since this build.")
        self.changed_note.hide()
        layout.addWidget(self.changed_note)
        self._fill_sectors()
        self.sector.currentIndexChanged.connect(self._sector_chosen)
        self.figure = Figure(figsize=(8, 4), dpi=100, layout="constrained")
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.canvas.setMinimumHeight(180)
        self.axes = self.figure.add_subplot(111)
        plot = QWidget()
        plot_layout = QVBoxLayout(plot)
        plot_layout.setContentsMargins(0, 0, 0, 0)
        self.toolbar = _PlotToolbar(self.canvas, plot)
        plot_layout.addWidget(self.toolbar)
        plot_layout.addWidget(self.canvas, 1)
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels([name for name, _tip in COLUMNS])
        for column, (_name, tip) in enumerate(COLUMNS):
            self.table.horizontalHeaderItem(column).setToolTip(tip)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(25)
        self.table.setMinimumHeight(110)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionMode(QTableWidget.NoSelection)
        self.table.setIconSize(QSize(26, 12))
        self.table.itemChanged.connect(self._check_changed)
        splitter = QSplitter(Qt.Vertical)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(plot)
        splitter.addWidget(self.table)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([360, 240])
        layout.addWidget(splitter, 1)
        self.status = QLabel(START_TEXT)
        self.status.setWordWrap(True)
        self.save_table = QPushButton("Save table…")
        self.save_table.clicked.connect(self._save_table)
        below = QHBoxLayout()
        below.addWidget(self.status, 1)
        below.addWidget(self.save_table)
        layout.addLayout(below)
        # Laid over the canvas, so that following the pointer draws nothing again.
        self._crosshair, self._readout = QFrame(self.canvas), QLabel(self.canvas)
        for overlay in (self._crosshair, self._readout):
            overlay.setAttribute(Qt.WA_TransparentForMouseEvents)
            overlay.hide()
        self.canvas.mpl_connect("motion_notify_event", self._pointer_moved)
        self.canvas.mpl_connect("button_press_event", self._pressed)
        self.canvas.mpl_connect("button_release_event", self._released)
        for event in ("axes_leave_event", "figure_leave_event", "button_press_event"):
            self.canvas.mpl_connect(event, lambda _event: self._hide_readout())
        self.apply_application_palette(self._palette)

    # What is shown

    def set_outputs(self, body, features, total):
        plan = self.plan_provider()
        built_here = Path(getattr(plan, "output_path", "")) == Path(total)
        self._plan, self._known, self._colors = plan if built_here else None, {}, {}
        self._paths = [(key, label, str(path)) for key, label, path in (
            (BODY, "Body (estimate)" if is_estimate(body) else "Body", body), (ADDED, "All added parts", features), (WHOLE, "Whole vehicle", total)) if path]
        self._fill_sectors()
        self._queue(None)
        self.tell_if_changed()

    def clear_outputs(self):
        """Reset this vehicle's plots and safely discard in-flight archive reads."""
        self._generation += 1
        self._cancel.set()
        self._paths, self._pending = [], None
        self._plan = self._last_result = self._angle = None
        self._known = {}
        self._checks, self._unchecked, self._colors = {}, {ADDED}, {}
        for combo in (self.frequency, self.elevation, self.polarization):
            blocked = combo.blockSignals(True)
            combo.clear()
            combo.blockSignals(blocked)
        self._fill_sectors()
        self._update()
        self.status.setText(START_TEXT)

    def tell_if_changed(self):
        """Say so while the open vehicle is not the one of this result. Only looked up while the page is shown."""
        if self.isVisible():
            self.changed_note.setVisible(self.changed_provider())

    def showEvent(self, event):
        super().showEvent(event)
        self.tell_if_changed()

    def refresh(self, *_):
        if self._paths and all(combo.count() for combo in (self.frequency, self.elevation, self.polarization)):
            self._queue((self.frequency.currentData(), self.elevation.currentData(), str(self.polarization.currentData())))

    def _queue(self, selection):
        self._pending = (list(self._paths), selection)
        if self._thread is not None:
            self._cancel.set()
            return
        paths, selection = self._pending
        self._pending = None
        self._cancel = threading.Event()
        self._thread = QThread(self)
        self._worker = _CutWorker(paths, selection, self._cancel, self._generation, self._plan, self._known)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.done.connect(self._show)
        self._worker.progress.connect(self._tell_progress)
        self._worker.finished.connect(self._thread.quit)
        self._thread.finished.connect(self._stopped)
        self.status.setText("Reading the saved result…")
        self._thread.start()

    def _show(self, result):
        if self._cancel.is_set() or result.get("_generation", self._generation) != self._generation:
            return
        self._last_result = result
        if "axes" in result:
            az, el, frequencies, pol = result["axes"]
            for combo, values, selected in zip((self.frequency, self.elevation, self.polarization), (frequencies, el, pol), result["selected"]):
                combo.blockSignals(True)
                combo.clear()
                if combo is not self.polarization and len(values) > 1:
                    combo.addItem("All")
                for value in values:
                    item = value.item() if isinstance(value, np.generic) else value
                    combo.addItem(str(item), item)
                combo.setCurrentIndex(0 if selected is None else max(0, combo.findData(selected)))
                combo.blockSignals(False)
        self._place_sector()
        self._update(new_cut=True)
        # Once per result, so the page does not come back after the user left it.
        if result.get("working") or self._plan is None:
            self.ready.emit()

    def _tell_progress(self, done, total):
        if not self._cancel.is_set():
            self.status.setText(f"Working out what each part adds… {done} of {total}")

    def _stopped(self):
        self._thread.deleteLater()
        self._thread = self._worker = None
        if self._pending is not None:
            paths, selection = self._pending
            self._paths = paths
            self._queue(selection)

    def add_variant(self):
        path, _ = QFileDialog.getOpenFileName(self, "Compare with a saved result", "", "GRIM response (*.grim)")
        if path and all(path != other for _key, _label, other in self._paths):
            if len(self._paths) >= 3 + len(VARIANT_COLORS):
                self.status.setText(f"Up to {len(VARIANT_COLORS)} saved results can be compared. Build again to start over.")
                return
            self._paths.insert(max(0, len(self._paths)-1), (("variant", path), "", path))
            names = iter(told_apart([file for key, _label, file in self._paths if key[0] == "variant"]))
            self._paths = [(key, next(names) if key[0] == "variant" else label, file) for key, label, file in self._paths]
            self.refresh() if self.frequency.count() else self._queue(None)

    def can_close(self):
        if self._thread is not None:
            self._pending = None
            self._cancel.set()
            return False
        return True

    # Angles

    def _azimuth_of_y(self):
        """Azimuth of the mesh's +y in the result, or None when the vehicle is tilted in it."""
        grid = getattr(self._plan, "radar_grid", None)
        if grid is None or abs(grid.get("roll_deg", 0.) or 0.) > 1e-6 or abs(grid["axis_el_deg"]) > 45.:
            return None
        return float(grid["axis_az_deg"])

    def _fill_sectors(self):
        blocked, current = self.sector.blockSignals(True), self.sector.currentText()
        self.sector.clear()
        self.sector.addItem("All angles", "all")
        if self._azimuth_of_y() is not None:
            for name, offset in SECTORS:
                self.sector.addItem(f"{name}, ±{SECTOR_HALF_WIDTH_DEG:g}°", offset)
        self.sector.addItem("Custom", "custom")
        self.sector.setCurrentIndex(max(0, self.sector.findText(current)))
        self.sector.blockSignals(blocked)

    def _place_sector(self):
        """Write the chosen sector into the from and to boxes."""
        choice = self.sector.currentData()
        if self._last_result is None or "axes" not in self._last_result or choice == "custom":
            return
        azimuths = np.asarray(self._last_result["axes"][0], float)
        start, stop = azimuths[0], azimuths[-1]
        if choice != "all":
            middle = self._azimuth_of_y() + choice
            start, stop = (azimuths[0] + np.mod(middle + side*SECTOR_HALF_WIDTH_DEG - azimuths[0], 360.) for side in (-1, 1))
        for box, value in ((self.range_from, start), (self.range_to, stop)):
            blocked = box.blockSignals(True)
            box.setValue(float(value))
            box.blockSignals(blocked)

    def _sector_chosen(self, *_):
        self._place_sector()
        self._update()

    def _range_edited(self, *_):
        blocked = self.sector.blockSignals(True)
        self.sector.setCurrentIndex(self.sector.findData("custom"))
        self.sector.blockSignals(blocked)
        self._update()

    def _statistics(self, azimuths, power):
        """Peak, average and median over the chosen range, or over what the built vehicle covers.

        With all angles, a file that has every azimuth of the vehicle counts at just those.
        """
        if self.sector.currentData() != "all":
            return range_statistics(azimuths, power, within_angles(azimuths, self.range_from.value(), self.range_to.value()))
        built, own = _look(self._last_result["axes"][0]), _look(azimuths)
        same = np.all(np.isin(built, own))
        # Left out before the weights are worked out: the others must not take angle from their neighbors.
        chosen = np.isin(own, built) if same else _covered(built, own)
        return range_statistics(azimuths[chosen], power[..., chosen], np.ones(np.count_nonzero(chosen), dtype=bool))

    # Table

    def _color(self, key):
        if key in (WHOLE, ADDED):
            return self._palette["text"]
        if key not in self._colors:
            taken = sum(other[0] == "variant" for other in self._colors)
            self._colors[key] = VARIANT_COLORS[taken % len(VARIANT_COLORS)] if key[0] == "variant" else self.color_provider(*key)
        return _readable(self._colors[key], self._palette["panel_bg"])

    def _collect(self, new_cut):
        """One row per curve: the whole vehicle, its parts from strong to weak, the rest."""
        result = self._last_result or {"curves": [], "errors": []}
        rows = {}
        for key, label, az, power in result["curves"]:
            azimuths = np.asarray(az, float)
            if key == BODY:
                # The body file may hold more azimuths than the vehicle was built at.
                built = np.isin(np.round(azimuths, 9), np.round(result["axes"][0], 9))
                azimuths, power = azimuths[built], power[:, built]
            rows[key] = dict(key=key, label=label, azimuths=azimuths, power=power, removed=None)
        parts = []
        shares = result.get("shares")
        if shares:
            total = sum(field for _key, field in shares["fields"])
            azimuths = shares["azimuths"]
            whole = self._statistics(azimuths, np.abs(total)**2)
            for key, field in shares["fields"]:
                left = self._statistics(azimuths, np.abs(total - field)**2)
                change = left["average"] - whole["average"] if whole and np.isfinite(whole["average"]) else None
                if key == BODY:
                    if ADDED in rows and change is not None:
                        alone = self._statistics(azimuths, np.abs(field)**2)
                        rows[ADDED]["removed"] = alone["average"] - whole["average"]
                    continue
                parts.append(dict(key=key, label=key[1] if key[0] in ("ring", "piece") else part_label(key[1]),
                                  azimuths=azimuths, power=4*np.pi*np.abs(field)**2, removed=change))
        for row in (*rows.values(), *parts):
            power = row.pop("power")
            row["statistics"], row["db"] = self._statistics(row["azimuths"], power), _to_db(_over_cuts(power))

        def strength(row):
            return -(row["statistics"] or {"average": -np.inf})["average"]
        whole, body, added = (rows.pop(key, None) for key in (WHOLE, BODY, ADDED))
        ranked = sorted(parts + [body] if body else parts, key=strength)
        self._rows = [row for row in (whole, *ranked, added, *rows.values()) if row]
        if new_cut and not result.get("working"):
            # The strongest parts are drawn, or their sum where they could not be worked out.
            self._unchecked = {row["key"] for row in sorted(parts, key=strength)[3:]} | ({ADDED} if parts else set())
        for row in self._rows:
            row["shown"] = self._checks.get(row["key"], row["key"] not in self._unchecked)

    def _update(self, new_cut=False):
        self._collect(new_cut)
        if self._angle is not None and "axes" in (self._last_result or {}):
            azimuths = self._last_result["axes"][0]             # a new body can have others
            self._angle = _nearest(azimuths, self._angle) if _covered(azimuths, [self._angle])[0] else None
        self.save_table.setEnabled(bool(self._rows) and not self._last_result.get("working"))
        self.show_difference.setEnabled(any(
            row["key"] == BODY and np.any(np.isfinite(row["db"])) for row in self._rows))
        self._fill_table()
        self._draw(new_scale=new_cut)
        self._say()
        self._tell_parts()

    def _fill_table(self):
        self.table.blockSignals(True)
        self.table.setRowCount(len(self._rows))
        for index, row in enumerate(self._rows):
            values = row["statistics"]
            def number(name, pattern="{:.1f}"):
                if values is None:
                    return "–"
                return pattern.format(values[name]) if np.isfinite(values["peak"]) else "none"
            change = row["removed"]
            texts = [row["label"], number("peak"),
                     number("peak_azimuth", "{:g}").replace("none", ""), number("average"), number("median"),
                     "" if change is None else "none left" if np.isneginf(change) else f"{change:+.1f}" if abs(change) >= .05 else "0.0"]
            if values is not None and np.isfinite(values["peak"]) and np.isneginf(values["median"]):
                texts[4] = "none"
            for column, text in enumerate(texts):
                item = QTableWidgetItem(text)
                item.setFlags(Qt.ItemIsEnabled | (Qt.ItemIsUserCheckable if column == 0 else Qt.NoItemFlags))
                if column:
                    item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.table.setItem(index, column, item)
            name = self.table.item(index, 0)
            name.setCheckState(Qt.Checked if row["shown"] else Qt.Unchecked)
            name.setIcon(self._line_icon(row["key"]))
            if row["key"] == WHOLE:
                font = name.font()
                font.setBold(True)
                for column in range(self.table.columnCount()):
                    self.table.item(index, column).setFont(font)
        self.table.blockSignals(False)

    def _save_table(self):
        total = Path(self._paths[-1][2])
        path, _ = QFileDialog.getSaveFileName(
            self, "Save the table", str(total.with_name(f"{total.stem}_results.csv")), "CSV file (*.csv)")
        if not path:
            return
        shown = ["All" if each is None else str(each) for each in self._last_result["selected"]]
        shown += [f"{box.value():g}" for box in (self.range_from, self.range_to)]
        rows = [[name for name, _tip in COLUMNS] + ["GHz", "Elevation (°)", "Pol", "Angles from (°)", "Angles to (°)"]]
        for row in range(self.table.rowCount()):
            texts = [self.table.item(row, column).text() for column in range(len(COLUMNS))]
            rows.append(["" if text == "–" else text for text in texts] + shown)
        try:
            # With the mark at its start, Excel reads the degree signs.
            with writing(path), open(path, "w", encoding="utf-8-sig", newline="") as file:
                csv.writer(file).writerows(rows)
        except OSError as exc:
            self.status.setText(in_words(exc))
        else:
            self.status.setText(f"Saved {Path(path).name}.")

    def _line_icon(self, key):
        size, ratio = self.table.iconSize(), 2
        pixmap = QPixmap(size*ratio)
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        pen = QPen(QColor(self._color(key)), self._width(key) + .6)
        pen.setCapStyle(Qt.FlatCap)
        style = LINE_STYLES.get(key[0])
        if style is not None:
            pen.setDashPattern(list(style[1]))
        painter.setPen(pen)
        painter.drawLine(0, size.height()//2, size.width(), size.height()//2)
        painter.end()
        return QIcon(pixmap)

    def _check_changed(self, item):
        if item.column() == 0:
            row = self._rows[item.row()]
            row["shown"] = self._checks[row["key"]] = item.checkState() == Qt.Checked
            self._draw()

    def _say(self):
        """One line under the table when there is no result to show, or not yet."""
        result = self._last_result
        if result is None:
            return
        if result["errors"]:
            self.status.setText(" | ".join(result["errors"]))
            return
        if result.get("working"):
            self.status.setText("Working out what each part adds…")
            return
        if self._rows and all(row["statistics"] is None for row in self._rows):
            self.status.setText("The result holds no angle within this range.")
            return
        self.status.setText("")

    # One angle, for the Interference page

    def choose_angle(self, azimuth):
        """Take the stored angle next to this one."""
        if self._last_result is None or "axes" not in self._last_result:
            return
        self._angle = _nearest(self._last_result["axes"][0], azimuth)
        self._draw()
        self._tell_parts()

    def _tell_parts(self):
        """Pass on what each part returns at the chosen angle, or at the vehicle's peak."""
        result = self._last_result
        shares = (result or {}).get("shares")
        if not shares:
            self.parts_changed.emit(None, "" if result is None else self.status.text())
            return
        fields, azimuths = dict(shares["fields"]), shares["azimuths"]
        whole = sum(fields.values())
        strengths = np.nan_to_num(np.abs(whole), nan=-1.)
        if self._angle is not None:
            strengths[:, np.arange(len(azimuths)) != np.argmin(np.abs(azimuths - self._angle))] = -2.
        # Of several cuts, the one where the vehicle returns the most.
        cut, index = np.unravel_index(np.argmax(strengths), strengths.shape)
        rows = [dict(label=row["label"], icon=self._line_icon(row["key"]), color=self._color(row["key"]),
                     style=LINE_STYLES.get(row["key"][0], "-"),
                     field=complex((whole if row["key"] == WHOLE else fields[row["key"]])[cut, index]))
                for row in self._rows if row["key"] == WHOLE or row["key"] in fields]
        frequency, elevation = result["cuts"][cut]
        self.parts_changed.emit(dict(
            azimuths=azimuths, azimuth=float(azimuths[index]), frequency=frequency,
            elevation=elevation, polarization=str(result["selected"][2]),
            rows=[rows[0], *sorted(rows[1:], key=lambda row: -abs(row["field"]))]), "")

    # Plot

    def apply_application_palette(self, palette):
        self._palette = dict(self._palette, **palette)
        text, border = self._palette["text"], self._palette["border"]
        self.toolbar.tint(text)
        self.setStyleSheet("QLabel { border: none; background: transparent; }"
                           f"QToolBar::separator {{ background: {border}; width: 1px; margin: 5px 4px; }}")
        self.changed_note.setStyleSheet(f"color: {status_colors.todo()};")
        self._crosshair.setStyleSheet(f"background: {self._palette['muted']}; border: none; border-radius: 0;")
        self._readout.setStyleSheet(
            f"background: {self._palette['panel_bg']}; color: {text}; border: 1px solid {border}; border-radius: 4px; padding: 4px;")
        self._update()

    @staticmethod
    def _width(key):
        return 1.9 if key == WHOLE else 1.3

    def _shows_change(self):
        return self.show_difference.isChecked() and self.show_difference.isEnabled()

    def _curves(self):
        """The checked curves as (key, label, azimuths, dB)."""
        shown = [row for row in self._rows if row["shown"]]
        if not self._shows_change():
            return [(row["key"], row["label"], row["azimuths"], row["db"]) for row in shown]
        body = next((row for row in self._rows if row["key"] == BODY), None)
        curves = []
        for row in shown if body is not None else ():
            if row["key"][0] in ("total", "variant"):
                looks, bodys = np.unique(_look(body["azimuths"]), return_index=True)
                ours = np.isin(_look(row["azimuths"]), looks)
                azimuths = row["azimuths"][ours]
                with np.errstate(invalid="ignore"):
                    change = row["db"][ours] - body["db"][bodys[np.searchsorted(looks, _look(azimuths))]]
                curves.append((row["key"], row["label"], azimuths, np.where(np.isfinite(change), change, np.nan)))
        return curves

    def _draw(self, new_scale=False):
        self._hide_readout()
        palette, axes = self._palette, self.axes
        view = axes.get_xlim(), axes.get_ylim()
        zoomed = not new_scale and self._home is not None and view != self._home
        background, text = palette["panel_bg"], palette["text"]
        self.figure.clear()
        axes = self.axes = self.figure.add_subplot(111)
        self.figure.set_facecolor(background)
        axes.set_facecolor(background)
        curves, change = self._curves(), self._shows_change()
        if change:
            axes.axhline(0, color=palette["muted"], linewidth=1)
        for key, label, azimuths, db in curves:
            axes.plot(azimuths, np.where(np.isfinite(db), db, np.nan), label=label, color=self._color(key),
                      linestyle=LINE_STYLES.get(key[0], "-"), linewidth=self._width(key),
                      solid_joinstyle="round", zorder=3 if key == WHOLE else 2)
        axes.set_xlabel("Azimuth (°)", color=text, fontsize=TEXT_SIZE)
        several = len((self._last_result or {}).get("cuts", ())) > 1
        axes.set_ylabel("Change from the body alone (dB)" if change else "Average RCS (dBsm)" if several else "RCS (dBsm)",
                        color=text, fontsize=TEXT_SIZE)
        axes.grid(color=palette["grid"], linewidth=.6, alpha=.5)
        axes.set_axisbelow(True)
        axes.xaxis.set_major_locator(MaxNLocator(nbins=9, steps=[1, 1.5, 3, 4.5, 9, 10]))
        axes.tick_params(colors=text, length=0, labelsize=TEXT_SIZE)
        for side, spine in axes.spines.items():
            spine.set_color(palette["border"])
            spine.set_visible(side in ("left", "bottom"))
        if curves:
            start, stop = min(c[2][0] for c in curves), max(c[2][-1] for c in curves)
            if stop > start:
                axes.set_xlim(start, stop)
            if self._angle is not None:
                axes.axvline(self._angle, color=palette["muted"], linewidth=1.2, linestyle=(0, (4, 3)), zorder=1)
            self._scale(axes, [c[3][np.isfinite(c[3])] for c in curves], change)
            self._shade(axes)
            self._name_sides(axes, start, stop)
            if len(curves) > 1:
                legend = self.figure.legend(loc="outside upper center", ncols=min(6, len(curves)), frameon=False,
                                            labelcolor=text, fontsize=TEXT_SIZE, handlelength=2.6)
                legend.set_in_layout(True)
        self._home = axes.get_xlim(), axes.get_ylim()
        self.toolbar.update()
        if zoomed:
            self.toolbar.push_current()
            axes.set(xlim=view[0], ylim=view[1])
            self.toolbar.push_current()
        self.canvas.draw_idle()

    @staticmethod
    def _scale(axes, values, change):
        """Leave deep nulls out of the scale, so the rest stays readable."""
        values = [v for v in values if len(v)]
        if not values:
            return
        top = max(v.max() for v in values)
        low = min(np.percentile(v, 2) for v in values)
        if not change:
            low = max(low, top - 80.)
        margin = max(1., .06*(top - low))
        axes.set_ylim(low - margin, top + margin)

    def _shade(self, axes):
        """Mark the angles that the table is about."""
        if self.sector.currentData() == "all":
            return
        start, stop = self.range_from.value(), self.range_to.value()
        width = 360. if stop - start >= 360. else np.mod(stop - start, 360.)
        for turn in (-720., -360., 0., 360., 720.):
            axes.axvspan(start + turn, start + turn + width, color=self._palette["muted"], alpha=.16, linewidth=0, zorder=0)
        axes.set_xlim(*axes.get_xlim())

    def _name_sides(self, axes, start, stop):
        at_y = self._azimuth_of_y()
        if at_y is None:
            return
        marks = {turn + at_y + offset: name for turn in (-720., -360., 0., 360.) for name, offset in SECTORS}
        marks = {angle: name for angle, name in marks.items() if start - 1e-9 <= angle <= stop + 1e-9}
        top = axes.secondary_xaxis("top")
        top.set_xticks(list(marks), list(marks.values()))
        top.tick_params(colors=self._palette["muted"], length=0, labelsize=TEXT_SIZE)
        top.spines["top"].set_visible(False)

    # Reading values off the plot

    def _hide_readout(self):
        self._crosshair.hide()
        self._readout.hide()

    def _pressed(self, event):
        self._down = (event.x, event.y) if event.button == 1 and not self.toolbar.mode else None

    def _released(self, event):
        """A click, but not a drag, chooses the angle for the Interference page."""
        down, self._down = self._down, None
        if (down and event.inaxes is not None and event.xdata is not None
                and np.hypot(event.x - down[0], event.y - down[1]) <= 4*self.canvas.device_pixel_ratio):
            self.choose_angle(event.xdata)

    def _pointer_moved(self, event):
        curves = self._curves()
        if event.inaxes is None or not curves or self.toolbar.mode or event.xdata is None:
            self._hide_readout()
            return
        azimuths = curves[0][2]
        angle = float(azimuths[np.argmin(np.abs(azimuths - event.xdata))])
        ratio, box = self.canvas.device_pixel_ratio, self.axes.bbox
        x = self.axes.transData.transform((angle, 0))[0]
        if not box.x0 - 1 <= x <= box.x1 + 1:
            self._hide_readout()
            return
        lines = [f"<b>{angle:g}°</b>"]
        for key, label, own, db in curves:
            index = int(np.argmin(np.abs(own - angle)))
            if abs(own[index] - angle) < 1e-6:
                value = f"{db[index]:.1f}" if np.isfinite(db[index]) else "–" if self._shows_change() else "none"
                lines.append(f"<span style='color:{self._color(key)}'>━</span> <b>{value}</b> {escape(label)}")
        self._readout.setText("<br>".join(lines))
        self._readout.adjustSize()
        left, height = int(x/ratio), self.canvas.height()
        self._crosshair.setGeometry(left, int(height - box.y1/ratio), 1, int(box.height/ratio))
        beside = left + 12 if left + 12 + self._readout.width() < self.canvas.width() else left - 12 - self._readout.width()
        self._readout.move(max(0, beside), int(height - box.y1/ratio) + 6)
        self._crosshair.show()
        self._readout.show()
