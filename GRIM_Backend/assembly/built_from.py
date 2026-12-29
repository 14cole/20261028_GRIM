"""What the result of a vehicle depends on, to tell whether the vehicle has changed since it was built.

Names, folders, the tolerances of the checks and the place of the result change no number, so they are left out.
"""
from __future__ import annotations

from collections import Counter
import csv
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any, Mapping

from .model import _path_key, _resolved_user_path
from .values import normalize_response_settings


@dataclass(frozen=True)
class BuiltFrom:
    """Equal for two vehicles that give the same result."""

    body: tuple
    parts: Counter
    files: Mapping[str, Any] = field(compare=False)     # {path: (time, size)} of what it was read from


@lru_cache(maxsize=8)
def _placements(source, _stamp):
    """((dataset_id, ID, its rows) of each point or line) in a placement CSV."""

    found = {}
    with open(source, encoding="utf-8-sig", newline="") as stream:
        for own, dataset_id, *rest in filter(None, list(csv.reader(stream))[1:]):
            found.setdefault((dataset_id, own), []).append(tuple(rest))
    return tuple((*key, tuple(sorted(rows))) for key, rows in found.items())


def built_from(model, before: BuiltFrom | None = None) -> BuiltFrom:
    """What the vehicle would be built from now. A file counts by its place, time and size, as reading it takes long.

    One that can't be found counts as it was ``before``: that it is gone changes no result.
    """

    values, files = model.values, {}

    @lru_cache(maxsize=None)            # many points have one response
    def file(path):
        if not path:
            return ""
        source = _resolved_user_path(path, base_dir=values.base_dir)
        key = _path_key(source)
        try:
            found = source.stat()
            files[key] = found.st_mtime_ns, found.st_size
        except OSError:
            files[key] = before.files.get(key) if before else None
        return key, files[key]

    parts = Counter(("part", file(piece["response"])) for piece in model.active_pieces())
    parts.update(("gap", file(ring["with_gap"]), file(ring["without_gap"])) for ring in model.active_rings())
    for kind, enabled in (("point", model.enabled_point_placement_ids), ("line", model.enabled_line_ids)):
        if not enabled:
            continue
        datasets = getattr(values, f"{kind}_datasets")
        given = getattr(values, f"{kind}_response_settings")
        settings = normalize_response_settings({name: given.get(name, {}) for name in datasets}, kind)
        enabled, mirrored = set(enabled), set(model.mirrored_instance_ids(kind))
        for name, own, rows in _placements(*file(getattr(values, f"{kind}_locations_csv"))):
            if own in enabled:
                chosen = dict(settings[name])
                axis = chosen.pop("mirror")
                parts[kind, file(datasets[name]), rows, own in mirrored and axis, *sorted(chosen.items())] += 1
        parts["where", values.coordinate_units, bool(values.shadow), values.shadow and values.shadow_bias_m] = 1
    mesh = values.surface_mesh and (
        file(values.surface_mesh), values.surface_units, bool(values.flip_surface_normals))
    return BuiltFrom((file(values.base_grim), values.body_turn_deg, mesh, values.study_frequencies_ghz,
                      values.study_azimuths_deg, values.study_elevations_deg), parts, files)
