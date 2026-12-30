"""The response of a small feature, as it is placed and turned at the points of a CSV.

The feature was solved by itself: around its own origin, with its outside toward +z. A solver
such as SENTRi or the PO Solver writes that as for any body, with the azimuth from +x toward +y.
Those are the feature's own axes. What GHOST needs besides is done here: one cross-pol, and at
90 degrees of elevation one matrix for all azimuths.

GHOST's round-body solver has the axis of the part level, toward azimuth 0. Such a part is stood
up here if the user says so, never by itself.
"""

import numpy as np

from ghost_backend.assembly.fields import (
    _load_grim, _optional_scalar_text, point_pattern_convention_metadata, prepare_point_pattern,
)

from GRIM_Backend.assembly.calculation.body_axes import file_lies_on_its_side
from GRIM_Backend.assembly.calculation.pieces import Piece, cross_pol_note, strongest
from GRIM_Backend.assembly.calculation.workload import RecordNote

_ALIKE = 1.0e-3         # of the strongest field, for what must be the same


def load_placed_response(path, *, delta_sign=1.0, assume_missing_cross_pol_zero=False, stand_up=False, notes=None):
    """The response in ``path`` for ``point_scatterer_amplitude``, or a ValueError in plain words.

    ``stand_up`` turns a round part that GHOST solved lying on its side. ``notes`` is a list that
    gets what there is to say of the file.
    """

    path = str(path)
    file = path.replace("\\", "/").rsplit("/", 1)[-1]
    if stand_up:
        if not path.casefold().endswith(".grim") or not file_lies_on_its_side(path):
            raise ValueError(f"{file} doesn't say that GHOST solved it lying on its side. Uncheck Stand it up.")
        return _stood_up(Piece("", path), file, delta_sign)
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
    _all_around(azimuths, path, file)
    # Its own +y is at this azimuth. Files that don't say have it at 90 degrees.
    azimuths = azimuths - (attitude.get("axis_az_deg", 90.0) - 90.0)
    channels = _channels(held)
    crossed = [channels[name] for name in ("VH", "HV") if name in channels]
    if not crossed and not assume_missing_cross_pol_zero:
        raise ValueError(f"{file} holds VV and HH only. A part that is placed at points is seen turned, so "
                         "it needs the cross-pol (VH or HV) too.")
    most = strongest(held._samples)
    note = cross_pol_note(file, zip(*(np.moveaxis(field, -1, 0) for field in crossed), most), RecordNote) if len(
        crossed) == 2 else None
    if note and notes is not None:
        notes.append(note)
    amplitude = np.stack((channels["VV"], channels["HH"],
                          sum(crossed) / len(crossed) if crossed else np.zeros_like(channels["VV"])), axis=-1)
    for pole in np.flatnonzero(np.isclose(np.abs(elevations), 90.0, rtol=0.0, atol=1.0e-9)):
        amplitude[:, pole] = _straight_down(amplitude[:, pole], azimuths, elevations[pole], file, most, note)
    return _pattern(azimuths, elevations, frequencies, amplitude, delta_sign)


def _channels(held):
    return {name: held._samples[..., index] for index, name in enumerate(held.channels)}


def _stood_up(held, file, delta_sign):
    """The response of a round part whose axis was level, toward azimuth 0, with that end pointing out.

    Only the angle between the look and the axis counts, and the polarizations along and across
    their common plane. One sweep from the axis to 90 degrees off it has all of that.
    """

    if held.moved_m is not None and np.abs(held.moved_m[1:]).max() > 1.0e-6:       # the sweep may not show it
        raise ValueError(f"{file} was moved off the axis of the part with Phase Center. A part that lies on its side "
                         "has its axis along x: enter only x there.")
    azimuths, elevations, frequencies = held._axes
    fields = np.stack([_channels(held)[name] for name in ("VV", "HH")], axis=-1)
    crossed = np.stack([field for name, field in _channels(held).items() if name not in ("VV", "HH")]
                       or [np.zeros(fields.shape[:-1])], axis=-1)
    off_axis = np.abs((azimuths + 180.0) % 360.0 - 180.0)
    level, facing = np.isclose(elevations, 0.0, atol=1.0e-6), np.isclose(off_axis, 0.0, atol=1.0e-6)
    sweeps = []
    if level.any():         # V is across the plane, so the two trade places
        sweeps.append((off_axis, fields[:, level][:, 0, :, ::-1], crossed[:, level][:, 0]))
    if facing.any():
        sweeps.append((np.abs(elevations), fields[facing][0], crossed[facing][0]))
    sweeps = [sweep for sweep in sweeps if sweep[0].min() < 1.0e-6 and sweep[0].max() > 90.0 - 1.0e-6]
    if not sweeps:
        raise ValueError(f"{file} can't be stood up. That takes azimuths 0 to 90 deg at elevation 0 from GHOST.")
    angles, field, crossed = max(sweeps, key=lambda sweep: np.count_nonzero(sweep[0] <= 90.0))
    steps, first, group = np.unique(np.round(angles, 6), return_index=True, return_inverse=True)
    limit = 10.0 * _ALIKE * np.abs(field).max(axis=(0, 2))          # at each frequency
    off_round = (field - field[first][group], crossed, field[first[:1]] - field[first[:1], :, ::-1])
    if any(np.any(np.abs(off).max(axis=(0, 2)) > limit) for off in off_round):
        raise ValueError(f"{file} isn't of a round part, so it can't be stood up. Uncheck Stand it up.")
    around, upward = np.arange(0.0, 361.0, 90.0), first[::-1]       # from the farthest off the axis to the axis
    amplitude = np.zeros((len(around), len(steps), len(frequencies), 3), complex)
    amplitude[..., :2] = field[upward]
    return _pattern(around, 90.0 - steps[::-1], frequencies, amplitude, delta_sign)


def _pattern(azimuths, elevations, frequencies, amplitude, delta_sign):
    return prepare_point_pattern(dict(
        azimuths=azimuths, elevations=elevations, frequencies=frequencies, amp=amplitude,
        polarizations=("VV", "HH", "VH"), time_convention="exp(+jwt)",
        **point_pattern_convention_metadata()), delta_sign=delta_sign)


def _all_around(azimuths, path, file):
    span = float(azimuths[-1] - azimuths[0])
    steps = np.diff(azimuths)
    if abs(span - 360.0) > 1.0e-3 and not (
            len(azimuths) > 2 and np.ptp(steps) < 1.0e-3 and abs(span + steps[0] - 360.0) < 1.0e-3):
        held = f"{file} holds azimuths {azimuths[0]:g} to {azimuths[-1]:g} deg"
        raise ValueError(
            f"{held}. For a part that lies on its side that isn't enough: check Stand it up, or solve 0 to 360 deg in "
            "even steps." if file_lies_on_its_side(path) else
            f"{held}. A part that is placed at points is seen turned, so it needs all azimuths, 0 to 360 deg in even "
            "steps.")


def _straight_down(rows, azimuths, elevation, file, most, note=None):
    """The matrix of the one look along the outward direction, in the feature's own x and y.

    A solver writes that look once for every azimuth, each time with V and H turned along.
    ``most`` is the strongest field of the file at each frequency.
    """

    apart = lambda fields: np.abs(fields - fields.mean(axis=0)).max(axis=(0, 2))        # at each frequency
    cos, sin = np.cos(np.radians(azimuths))[:, None], np.sin(np.radians(azimuths))[:, None]
    vv, hh, vh = np.moveaxis(rows, -1, 0)
    vh = vh if elevation > 0.0 else -vh
    turned = np.stack((cos * cos * vv + sin * sin * hh - 2.0 * cos * sin * vh,
                       sin * sin * vv + cos * cos * hh + 2.0 * cos * sin * vh,
                       cos * sin * (vv - hh) + (cos * cos - sin * sin) * vh), axis=-1)
    # Some files hold it with V and H in the same place for all azimuths.
    rows = np.where((apart(rows) <= apart(turned))[:, None], rows, turned)
    if np.any(apart(rows) > 10.0 * _ALIKE * most):
        raise ValueError(f"{file}: at an elevation of {elevation:g} deg all azimuths are the same look, but the "
                         f"file holds different fields for them.{f' {note}' if note else ''}")
    return np.broadcast_to(rows.mean(axis=0), rows.shape)
