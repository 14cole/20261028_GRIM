"""Plot coordinates and colors for solved fields, and axes for summaries and exports."""
import math

from matplotlib import colormaps
from matplotlib.cm import ScalarMappable
from matplotlib.colors import ListedColormap, Normalize
import numpy as np

from ghost_backend.execution.recovery import DiskSamples
from ghost_backend.io.grim import compute_dbke_from_linear
from ghost_backend.twod.samples import sample_column

# On a dark and on a light background, as in the plot of the PO solver. Color-blind people can
# tell neighbors apart.
CURVE_COLORS = {True: ("#338ced", "#e76624", "#00a888", "#d28e05", "#9887ef", "#e24d8b"),
                False: ("#1b64be", "#c2410c", "#6a4ce2", "#8a5a00", "#b0186a", "#007a1a")}
# For more curves: the part of a color map whose contrast to every theme's background is at least 3.
_RAMP = {True: ("viridis", 0.42, 1.0), False: ("inferno", 0.0, 0.55)}
LINE_STYLES = {"VV": "-", "HH": "--"}
_LEGEND_ROWS = 12


class CurveColors:
    """One color for each frequency, or for each incident azimuth where only that one changes.

    ``names`` are the rows of a legend, in order. Without them there are too many, and
    ``color_bar`` tells the values instead.
    """

    def __init__(self, frequencies, incidences, *, dark):
        frequencies = sorted(set(frequencies))
        incidences = sorted({value for value in incidences if value is not None})
        self.color_bar = None
        if len(incidences) < 2 or len(frequencies) > 1 and len(frequencies) * len(incidences) > _LEGEND_ROWS:
            self._group, groups, values = (lambda frequency, _: frequency), frequencies, frequencies
            names, title = [f"{value:g} GHz" for value in frequencies], "Frequency (GHz)"
            if len(incidences) > 1:
                names = [f"{name}, {len(incidences)} incident azimuths" for name in names]
        elif len(frequencies) == 1:
            self._group, groups, values = (lambda _, incidence: incidence), incidences, incidences
            names, title = [f"Incident {value:g}\u00b0" for value in incidences], "Incident azimuth (\u00b0)"
        else:
            self._group = lambda frequency, incidence: (frequency, incidence)
            groups = [(frequency, incidence) for frequency in frequencies for incidence in incidences]
            values, title = range(len(groups)), None
            names = [f"{frequency:g} GHz, incident {incidence:g}\u00b0" for frequency, incidence in groups]
        if len(groups) <= len(CURVE_COLORS[dark]):
            colors = CURVE_COLORS[dark]
        else:
            name, first, last = _RAMP[dark]
            ramp = ListedColormap(colormaps[name](np.linspace(first, last, 256)))
            scale = Normalize(values[0], values[-1])
            colors = [ramp(float(scale(value))) for value in values]
            if len(groups) > _LEGEND_ROWS:
                self.color_bar = ScalarMappable(scale, ramp), title
        self._colors = dict(zip(groups, colors))
        self.names = {} if self.color_bar else dict(zip(groups, names))

    def group(self, frequency, incidence):
        return self._group(frequency, incidence)

    def __getitem__(self, group):
        return self._colors[group]


def _column(rows, key, default, dtype=float):
    values = sample_column(rows, key)
    if values is not None:
        return values
    return np.fromiter((row.get(key, default) for row in rows), dtype=dtype, count=len(rows))


def frequency_curves(result, kind, axes=None, *, include_curves=True):
    """Prepare sorted chart series, collecting distinct axes if requested."""
    channels = result.get("co_solved_samples") or {}
    sources = [(pol, channels[pol]) for pol in ("VV", "HH") if channels.get(pol) is not None and len(channels[pol])]
    curves = {}
    for pol, rows in sources or [(None, result.get("samples", ()))]:
        if rows is None or not len(rows):
            continue
        freq = _column(rows, "frequency_ghz", math.nan)
        angle = _column(rows, "theta_scat_deg", math.nan)
        incidence = _column(rows, "theta_inc_deg", math.nan) if axes is not None or kind == "2d_bistatic" else None
        if axes is not None:
            for key, values in (("frequency_ghz", freq), ("theta_scat_deg", angle), ("theta_inc_deg", incidence)):
                axes[key].update(np.unique(values[np.isfinite(values)]))
        if not include_curves:
            continue
        linear = _column(rows, "rcs_linear", 0.0)
        labels = None
        keys = [freq]
        if pol is None:
            default = result.get("polarization_export") or result.get("polarization") or ""
            labels = _column(rows, "polarization", default, object)
            keys.insert(0, labels)
        if kind == "2d_bistatic":
            keys.insert(0, incidence)
        order = np.lexsort((angle, *keys))
        changes = np.zeros(len(order) - 1, dtype=bool)
        for values in keys:
            changes |= values[order[1:]] != values[order[:-1]]
        for indices in np.split(order, np.flatnonzero(changes) + 1):
            i = indices[0]
            frequency = float(freq[i])
            cut = float(incidence[i]) if kind == "2d_bistatic" else None
            values = linear[indices]
            if kind == "bor":
                db = 10 * np.log10(np.where(np.isfinite(values) & (values > 0), values, 1e-12))
            else:
                db = np.fromiter((compute_dbke_from_linear(value, frequency) for value in values),
                                 dtype=float, count=len(indices))
            curves[frequency, cut, pol if pol is not None else str(labels[i])] = angle[indices], db
    # Match the legend order and colors in the live and completed plots.
    return dict(sorted(curves.items(), key=lambda item: (item[0][0], item[0][2], item[0][1])))


def result_plot_data(result, kind, *, include_curves=True):
    """Read each stored frequency once. Retain plot coordinates and distinct axis values."""
    samples = result.get("samples")
    if isinstance(samples, DiskSamples):
        records = (samples.reader.run.load(frequency) for frequency in samples.frequencies)
    else:
        records = (result,)
    axes = {key: set() for key in ("frequency_ghz", "theta_scat_deg", "theta_inc_deg")}
    frequencies = {}
    for record in records:
        for key, coordinates in frequency_curves(record, kind, axes, include_curves=include_curves).items():
            frequencies.setdefault(key[0], {})[key] = coordinates
        del record
    return frequencies, axes


def plotting_cut(curves, axes, radar_grid=None):
    """What GRIM's Plotting page draws of a result: the axis it runs ``along``, and its samples of every axis.

    ``curves`` and ``axes`` come from ``result_plot_data``. A round body has a ``radar_grid``.
    """
    grid = radar_grid or dict(azimuths_deg=axes["theta_scat_deg"], elevations_deg=[0.0])
    samples = dict(polarizations=sorted({key[2] for lines in curves.values() for key in lines}, reverse=True),
                   azimuths=sorted(grid["azimuths_deg"]), elevations=sorted(grid["elevations_deg"]),
                   frequencies=sorted(axes["frequency_ghz"]))
    along = next((axis for axis in ("azimuths", "elevations", "frequencies") if len(samples[axis]) > 1), "azimuths")
    if along != "elevations":
        samples["elevations"] = [min(samples["elevations"], key=abs)]
    return dict(along=along, samples=samples)
