"""The response of a small feature, as it is placed and turned at the points of a CSV.

The feature was solved by itself: around its own origin, with its outside toward +z. A solver
such as SENTRi or the PO Solver writes that as for any body, with the azimuth from +x toward +y.
Those are the feature's own axes. What GHOST needs besides is done here: one cross-pol, and at
90 degrees of elevation one matrix for all azimuths.
"""
import numpy as np

from ghost_backend.assembly.fields import (
    _load_grim, _optional_scalar_text, point_pattern_convention_metadata, prepare_point_pattern,
)

from GRIM_Backend.assembly.calculation.pieces import Piece

_ALIKE = 1.0e-3         # of the strongest field, for what must be the same


def load_placed_response(path, *, delta_sign=1.0, assume_missing_cross_pol_zero=False):
    """The response in ``path`` for ``point_scatterer_amplitude``, or a ValueError in plain words."""

    path = str(path)
    file = path.replace("\\", "/").rsplit("/", 1)[-1]
    if not path.casefold().endswith(".grim") or "cavity frame" in (
            _optional_scalar_text(_load_grim(path), "phase_reference", file) or ""):
        return prepare_point_pattern(path, delta_sign=delta_sign,
                                     assume_missing_cross_pol_zero=assume_missing_cross_pol_zero)
    held = Piece("", path)
    attitude = held.attitude or {}
    if any(abs(attitude.get(key, 0.0)) > 1.0e-9 for key in ("axis_el_deg", "roll_deg")):
        raise ValueError(f"{file} was solved with a pitch or roll. For a part that is placed at points, "
                         "solve it without.")
    azimuths, elevations, frequencies = held._axes
    # Its own +y is where the file has the nose. Files that don't say have it at 90 degrees.
    azimuths = azimuths - (attitude.get("axis_az_deg", 90.0) - 90.0)
    _all_around(azimuths, file)
    channels = {name: held._samples[..., index] for index, name in enumerate(held.channels)}
    crossed = [channels[name] for name in ("VH", "HV") if name in channels]
    if not crossed and not assume_missing_cross_pol_zero:
        raise ValueError(f"{file} holds VV and HH only. A part that is placed at points is seen turned, so "
                         "it needs the cross-pol (VH or HV) too.")
    amplitude = np.stack((channels["VV"], channels["HH"],
                          sum(crossed) / len(crossed) if crossed else np.zeros_like(channels["VV"])), axis=-1)
    for pole in np.flatnonzero(np.isclose(np.abs(elevations), 90.0, rtol=0.0, atol=1.0e-9)):
        amplitude[:, pole] = _straight_down(amplitude[:, pole], azimuths, elevations[pole], file)
    return prepare_point_pattern(dict(
        azimuths=azimuths, elevations=elevations, frequencies=frequencies, amp=amplitude,
        polarizations=("VV", "HH", "VH"), time_convention="exp(+jwt)",
        **point_pattern_convention_metadata()), delta_sign=delta_sign)


def _all_around(azimuths, file):
    span = float(azimuths[-1] - azimuths[0])
    steps = np.diff(azimuths)
    if abs(span - 360.0) > 1.0e-3 and not (
            len(azimuths) > 2 and np.ptp(steps) < 1.0e-3 and abs(span + steps[0] - 360.0) < 1.0e-3):
        raise ValueError(f"{file} holds azimuths {azimuths[0]:g} to {azimuths[-1]:g} deg. A part that is placed at "
                         "points is seen turned, so it needs all azimuths, 0 to 360 deg in even steps.")


def _straight_down(rows, azimuths, elevation, file):
    """The matrix of the one look along the outward direction, in the feature's own x and y.

    A solver writes that look once for every azimuth, each time with V and H turned along.
    """

    strongest = max(float(np.abs(rows).max()), 1.0e-300)
    if np.abs(rows - rows[:1]).max() <= _ALIKE * strongest:
        return np.broadcast_to(rows[:1], rows.shape)
    cos, sin = np.cos(np.radians(azimuths))[:, None], np.sin(np.radians(azimuths))[:, None]
    vv, hh, vh = np.moveaxis(rows, -1, 0)
    vh = vh if elevation > 0.0 else -vh
    turned = np.stack((cos * cos * vv + sin * sin * hh - 2.0 * cos * sin * vh,
                       sin * sin * vv + cos * cos * hh + 2.0 * cos * sin * vh,
                       cos * sin * (vv - hh) + (cos * cos - sin * sin) * vh), axis=-1)
    mean = turned.mean(axis=0, keepdims=True)
    if np.abs(turned - mean).max() > 10.0 * _ALIKE * strongest:
        raise ValueError(f"{file}: at an elevation of {elevation:g} deg all azimuths are the same look, but the "
                         "file holds different fields for them.")
    return np.broadcast_to(mean, rows.shape)
