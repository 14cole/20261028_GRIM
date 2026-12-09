"""Plot coordinates for solved fields and axes for summaries and exports."""
import math

import numpy as np

from ghost_backend.execution.recovery import DiskSamples
from ghost_backend.io.grim import compute_dbke_from_linear
from ghost_backend.twod.samples import sample_column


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
