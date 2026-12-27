"""Explicit adapters from producer coordinates to the imaging phase law.

GHOST 2-D B and vehicle-frame 3-D fields (Assembly, SENTRi, BoR, and any
dataset moved by Phase Center) use +j 2k (X cos(a) + Y sin(a)), where a is the
direction toward the radar. The canonical imager uses
-j 2k (x sin(b) + y cos(b)); b=270-a preserves native body X/Y.
Only an identified producer declaration (or explicit versioned declaration)
enables this adapter. Unspecified third-party data is never guessed.
"""
from __future__ import annotations

import json
from types import SimpleNamespace

import numpy as np

from GRIM_Backend.datasets.constants import (
    COMING_FROM_DIRECTION_CONVENTION, GHOST_2D_FIELD_DOMAIN, SENTRI_FAR_FIELD_METADATA, SWAPPED_AXES_NOTE,
)

GHOST_FRAME = "ghost_2d_positive_cos_sin_v1"
VEHICLE_FRAME = "vehicle_coming_from_cos_sin_v1"
BODY_XY_FRAMES = (GHOST_FRAME, VEHICLE_FRAME)
_FRAME_NOTES = {
    GHOST_FRAME: 'GHOST native body X/Y preserved',
    VEHICLE_FRAME: 'Declared vehicle-frame body X/Y preserved (X toward azimuth 0°, Y toward azimuth 90°)',
}

# Exact producer texts. Assembly, 3-D references, and SENTRi share the first.
# The body-mode total-field export differs: its azimuth axis is roll.
_VEHICLE_PHASE_REFERENCES = (
    SENTRI_FAR_FIELD_METADATA["phase_reference"],
    "drawing origin (0,0,0), exp(+jwt), monostatic exp(+2jk d.r)",
)


def _text(value):
    array = np.asarray(value)
    return " ".join(str(array.reshape(-1)[0]).split()) if array.size == 1 else ""


def is_vehicle_reference(text):
    """Whether a phase reference is an exact producer text that declares the body axes.

    Phase Center adds "; moved by ..." and keeps the angle definition. Any other
    addition, such as that of Swap El/Az, ends the declaration.
    """
    reference, *notes = (part.strip() for part in _text(text).split(";"))
    return reference in _VEHICLE_PHASE_REFERENCES and all(note.startswith("moved by ") for note in notes)


def _declares_vehicle_frame(dataset):
    references = [_text(container["phase_reference"])
                  for container in (dataset.units or {}, dataset.extra or {})
                  if container.get("phase_reference") is not None]
    if references and all(map(is_vehicle_reference, references)):
        return True
    translation = (dataset.extra or {}).get("phase_center_translation_json")
    if translation is None:
        return False
    try:
        record = json.loads(_text(translation))
    except ValueError:
        return False
    return isinstance(record, dict) and record.get("direction_convention") == COMING_FROM_DIRECTION_CONVENTION


def source_frame(dataset):
    """Return the declared body X/Y frame of a dataset, or None if undeclared."""
    explicit = (dataset.extra or {}).get("imaging_coordinate_convention")
    if explicit is not None:
        return str(explicit) if str(explicit) in BODY_XY_FRAMES else None
    if is_ghost_frame(dataset):
        return GHOST_FRAME
    if not _declares_vehicle_frame(dataset):
        return None
    from GRIM_Backend.datasets.phase_conventions import declared_range_phase_sign, declared_time_sign
    try:
        time_sign, range_sign = declared_time_sign(dataset), declared_range_phase_sign(dataset)
    except ValueError:
        return None
    # The vehicle law recedes as exp(-j2kR) under exp(+jwt). A dataset that
    # explicitly declares the opposite range phase contradicts it.
    receding = 1 if time_sign == "-jwt" else -1
    return VEHICLE_FRAME if range_sign in (None, receding) else None


def frame_before_swap(dataset):
    """The body frame that a dataset declares again once Swap El/Az is undone, or None."""
    units, extra = dict(dataset.units or {}), dict(dataset.extra or {})
    if not any(SWAPPED_AXES_NOTE in _text(container.get(key, "")) for container in (units, extra)
               for key in ("phase_reference", "complex_field_domain", "phase_center_translation_json")):
        return None
    for container in (units, extra):
        dataset._note_swapped_axes(container)
    return source_frame(SimpleNamespace(units=units, extra=extra))


def is_ghost_frame(dataset):
    extra = dataset.extra or {}
    explicit = extra.get("imaging_coordinate_convention")
    if explicit is not None:
        return str(explicit) == GHOST_FRAME
    from GRIM_Backend.datasets.phase_conventions import declared_time_sign
    try:
        return (str(extra.get("complex_field_domain", "")) == GHOST_2D_FIELD_DOMAIN
                and declared_time_sign(dataset) == "+jwt")
    except ValueError:
        return False


class _ImagingView:
    def __init__(self, source, frame):
        from GRIM_Backend.plotting.modes.isar_mode import _angle_values_to_degrees
        self.source = source
        self.azimuths = 270. - _angle_values_to_degrees(source, "azimuth", source.azimuths)
        self.units = dict(source.units, azimuth="deg")
        self.extra = dict(source.extra, imaging_coordinate_convention=frame)

    def __getattr__(self, name):
        return getattr(self.source, name)


def processing_params(params):
    frame = source_frame(params["dataset"])
    if frame is None:
        return params
    result = dict(params, dataset=_ImagingView(params["dataset"], frame))
    if params.get("az_center_deg") is not None:
        result["az_center_deg"] = 270. - params["az_center_deg"]
    if params.get("band_centers"):
        result["band_centers"] = [None if center is None else 270. - center for center in params["band_centers"]]
    if params.get("az_target_deg") is not None:
        result["az_target_deg"] = np.sort(270. - np.asarray(params["az_target_deg"]))
    return result


def restore_source_contract(result, source):
    frame = None if isinstance(result, str) else source_frame(source)
    if frame is None:
        return result
    from .masking import reconstruction_extra
    for band in result[0]:
        band["az_values"] = np.sort(270. - band["az_values"])
        band["image_contract"].update(source_coordinate_convention=frame,
            source_to_processing_azimuth="270 - native azimuth (degrees)",
            body_coordinate_frame="native_geometry_xy")
        band.setdefault('isar_metadata_notes', []).append(
            f'{_FRAME_NOTES[frame]} using processing azimuth 270° − native azimuth; coherent axes use the declared look-frame basis.')
        inverse = band.get("mask_inverse")
        if inverse is not None:
            native = 270. - np.asarray(inverse["azimuths"])
            if str(source.units.get("azimuth", "deg")).lower() in {"rad", "radian", "radians"}:
                native = np.deg2rad(native)
            inverse["azimuths"] = native
            inverse["units"] = dict(source.units)
            inverse["extra"] = reconstruction_extra(source)
            inverse["extra"]["imaging_coordinate_convention"] = frame
    return result
