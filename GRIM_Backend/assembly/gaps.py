"""Gaps and seams of a vehicle, each from a solve with it and one without it.

A straight gap becomes a line part: its two 2-D files are subtracted, and its line is
laid on the skin of the body from a start and an end. A gap all the way around a round
body is a plain JSON-ready record, so recipes store it as it is:

    name, enabled, with_gap, without_gap

The physics lives in ``ghost_backend.assembly.ring_gaps``.
"""
from __future__ import annotations

from functools import lru_cache
import io
import json
from pathlib import Path
import re
import tempfile
from typing import Any, Iterable, Mapping
import zipfile

import numpy as np

RING_FILES = {"with_gap": "with the gap", "without_gap": "without the gap"}
_CLEAN_WORDS = {"no", "not", "without", "wo", "clean", "smooth", "plain", "base", "baseline", "closed", "nogap"}
_GAP_WORDS = {"with", "gap", "gaps", "gapped", "seam", "slot", "groove", "notch", "step", "joint"}


# ---- what a response file holds ---------------------------------------------

@lru_cache(maxsize=64)
def _response_traits_cached(path, size, modified):
    from GRIM_Backend.integrations.ghost import load_ghost_module

    kept = ("units", "history", "assembly_response_role", "coherent_sample_qa_json", "frequencies")
    with zipfile.ZipFile(path) as archive:
        held = {name.removesuffix(".npy") for name in archive.namelist()}
        fields = {key: np.load(io.BytesIO(archive.read(key + ".npy")), allow_pickle=False)
                  for key in kept if key in held}
    text = lambda key: str(fields.get(key, ""))
    traits = {word for word, quantity in (("2-D", "sigma_2d"), ("3-D", "sigma_3d")) if quantity in text("units")}
    if {"body_model_aspects_deg", "body_profile_rho_m"} <= held:
        traits.add("round body")
    if load_ghost_module("ghost_backend.assembly.fields").is_whole_2d_solution(
            {**fields, **({"solver_metadata_json": True} if "solver_metadata_json" in held else {})}):
        traits.add("whole")
    if text("assembly_response_role") == "features_only_delta":
        traits.add("parts only")
    if '"coherent-subtract"' in text("coherent_sample_qa_json"):
        traits.add("difference")
    highest = float(np.max(fields["frequencies"])) if np.size(fields.get("frequencies", ())) else 0.0
    return frozenset(traits), highest


def _traits(path, base_dir):
    from GRIM_Backend.assembly.model import _resolved_user_path

    try:
        source = _resolved_user_path(path, base_dir=base_dir)
        stat = source.stat()
        return _response_traits_cached(str(source), stat.st_size, stat.st_mtime_ns)
    except (OSError, ValueError, KeyError, zipfile.BadZipFile):
        return frozenset(), 0.0


def response_traits(path, *, base_dir=None) -> frozenset[str]:
    """What sets a response apart: "2-D" or "3-D", "round body" for one that GHOST solved,
    "whole" for a 2-D solution with nothing subtracted, "difference" and "parts only"."""

    return _traits(path, base_dir)[0]


def highest_frequency_ghz(path, *, base_dir=None) -> float:
    """The highest frequency in a response, or 0 if it can't be read."""

    return _traits(path, base_dir)[1] if path else 0.0


def is_ring_pair(paths) -> bool:
    """Whether two responses are round bodies from GHOST that differ by a gap."""

    if len(paths) != 2 or not all("round body" in response_traits(path) for path in paths):
        return False
    try:
        return bool(_ring_module().RingGap("", *map(str, paths)).gaps)
    except (ValueError, KeyError):
        return False


def sort_pair(paths) -> tuple[str, str]:
    """Two responses as (with the gap, without it), by their outlines or else by their names."""

    first, second = map(str, paths)
    if is_ring_pair(paths):
        return (first, second) if _ring_module().RingGap("", first, second).is_cut_in() else (second, first)
    words = [set(re.split(r"[^a-z]+", Path(path).stem.casefold())) for path in (first, second)]
    # Only the words that tell them apart count: "door seam" and "door seam with gap".
    own = [words[0] - words[1], words[1] - words[0]]
    gapped = [0 if each & _CLEAN_WORDS else 2 if each & _GAP_WORDS else 1 for each in own]
    return (second, first) if gapped[0] < gapped[1] else (first, second)


# ---- a gap all the way around -----------------------------------------------

def _ring_module():
    from GRIM_Backend.integrations.ghost import load_ghost_module

    return load_ghost_module("ghost_backend.assembly.ring_gaps")


def normalize_rings(rings: Any) -> list[dict[str, Any]]:
    """Checked copies with every field present; a file that is not chosen yet is ""."""

    if not isinstance(rings, (list, tuple)):
        raise ValueError("Gaps around the body must be a list.")
    result: list[dict[str, Any]] = []
    for index, ring in enumerate(rings, 1):
        if not isinstance(ring, Mapping):
            raise ValueError(f"Gap {index} around the body must be an object.")
        name = str(ring.get("name", "")).strip()
        if not name:
            raise ValueError(f"Gap {index} around the body needs a name.")
        if name.casefold() in {other["name"].casefold() for other in result}:
            raise ValueError(f"Two gaps are named {name!r}; give each its own name.")
        enabled = ring.get("enabled", True)
        if not isinstance(enabled, bool):
            raise ValueError(f"{name}: enabled must be true or false.")
        result.append({"name": name, "enabled": enabled,
                       **{key: str(ring.get(key) or "").strip() for key in RING_FILES}})
    return result


@lru_cache(maxsize=64)
def _pair_problem(name, *stamps):
    try:
        _ring_module().RingGap(name, *(path for path, _size, _modified in stamps))
    except (OSError, ValueError, KeyError, zipfile.BadZipFile) as exc:
        return str(exc).removeprefix(f"Gap {name!r}: ").rstrip(".")
    return ""


def ring_problem(ring: Mapping[str, Any], *, base_dir: str | None = None) -> str:
    """What still has to be done for this gap, or an empty string."""

    from GRIM_Backend.assembly.model import _resolved_user_path

    stamps = []
    for key, which in RING_FILES.items():
        if not ring[key]:
            return f"choose the round body {which}, for {ring['name']}"
        source = _resolved_user_path(ring[key], base_dir=base_dir)
        if not source.is_file():
            return f"find the missing file {source.name} of {ring['name']}"
        stat = source.stat()
        stamps.append((str(source), stat.st_size, stat.st_mtime_ns))
    return _pair_problem(ring["name"], *stamps)


def ring_files(rings: Iterable[Mapping[str, Any]]):
    """(role key, path) of every file chosen so far."""

    for ring in rings:
        for key, which in RING_FILES.items():
            if ring[key]:
                yield f"{ring['name']} / {which}", ring[key]


# ---- a gap along a line -----------------------------------------------------

def _arrays(path):
    with np.load(path, allow_pickle=False) as held:
        return {key: held[key] for key in held.files}


def subtract_gap(with_gap, without_gap) -> str:
    """The file of what a gap adds: its 2-D response less that of the skin without it.

    It is saved beside the first file and named after both. One that is there already and
    holds the same is used again.
    """

    from GRIM_Backend.integrations.ghost import load_ghost_module

    featured, clean = Path(with_gap).resolve(), Path(without_gap).resolve()
    if featured == clean:
        raise ValueError("The same file was chosen twice. Choose one with the gap and one without it.")
    grids = []
    for path in (featured, clean):
        if "2-D" not in response_traits(path):
            raise ValueError(f"{path.name} is not a 2-D response. For a gap along a line, solve the skin "
                             "with the gap and without it in GHOST's 2-D page.")
        held = _arrays(path)
        grids.append((held["azimuths"], held["frequencies"]))
    for one, other, what in zip(*grids, ("angles", "frequencies")):
        if not np.array_equal(one, other):
            raise ValueError(f"{featured.name} and {clean.name} were solved at different {what}. "
                             "Solve both with the same settings.")
    with tempfile.TemporaryDirectory(prefix="grim_gap_") as folder:
        made = Path(load_ghost_module("ghost_backend.assembly.fields").make_delta_grim(
            str(clean), str(featured), str(Path(folder) / "gap.grim"),
            history=f"make_delta_grim: {featured.name} - {clean.name}"))
        new = _arrays(made)
        if not np.any(new["rcs_complex"]):
            raise ValueError(f"{featured.name} and {clean.name} hold the same response, so the gap adds nothing.")
        number = 1
        while True:
            target = featured.with_name(
                f"{featured.stem}_minus_{clean.stem}{f'_{number}' if number > 1 else ''}.grim")
            if not target.exists():
                try:
                    target.write_bytes(made.read_bytes())
                except OSError as exc:
                    raise ValueError(f"The difference can't be saved in {featured.parent}: "
                                     f"{exc.strerror or exc}. Copy the two files to another folder.") from exc
                return str(target)
            try:
                old = _arrays(target)
                if old.keys() == new.keys() and all(np.array_equal(old[key], new[key]) for key in new):
                    return str(target)
            except (OSError, ValueError, zipfile.BadZipFile):
                pass
            number += 1


_DEEPEST = 9            # at most 2**9 pieces
_NEARBY = 0.02          # share of the body's size up to which a rough place is moved onto the skin
_FACING = 0.1           # cosine between the skin and the way a gap faces, at least
_HALF_AROUND = 0.42     # rise of the skin over the middle of a chord, as a share of it


def lay_on_skin(start, end, *, surface=None, profile=None, faces=None, closeness=2.5e-4):
    """A path on the skin from the point nearest to ``start`` to the one nearest to ``end``.

    All in meters and CAD axes. Returns its vertices, the outward direction at each, and how
    far the two ends were from the skin. The path has as many vertices as it takes to stay
    within ``closeness`` of the skin. ``faces`` is a rough outward direction: only skin that
    faces that way is used, which tells the two sides of a thin part apart. Without any skin
    it is the direction itself.
    """

    from GRIM_Backend.assembly.placement_editor import project_to_surface

    ends = np.array([start, end], float)
    length = float(np.linalg.norm(ends[1] - ends[0]))
    if surface is None and profile is None:
        if faces is None:
            raise ValueError("Say which way the gap faces, or choose the body's surface mesh first.")
        return ends, np.tile(np.asarray(faces, float), (2, 1)), np.zeros(2)

    if surface is not None and faces is not None:
        facing = surface.face_normals @ (np.asarray(faces, float) / np.linalg.norm(faces)) > _FACING
        if not facing.any():
            raise ValueError("No skin of the body faces that way.")
        surface = type(surface)(surface.triangles[facing])
    on_skin = lambda points: project_to_surface(points, surface=surface, profile=profile)

    points, normals = on_skin(ends)
    moved = np.linalg.norm(points - ends, axis=1)
    size = np.ptp(profile if surface is None else surface.triangles.reshape(-1, 3), axis=0).max()
    for which, off in zip(("start", "end"), moved):
        if off > max(min(0.5 * length, _NEARBY * size), closeness):
            raise ValueError(f"The {which} is {off / 0.0254:.3g} in away from the skin of the body. "
                             "Enter a place on the skin.")
    if np.linalg.norm(points[1] - points[0]) <= closeness:
        raise ValueError("The gap starts and ends at the same place on the skin.")
    for _depth in range(_DEEPEST):
        chords = np.linalg.norm(np.diff(points, axis=0), axis=1)
        tries = (points[:-1, None] + np.array([0.25, 0.5, 0.75])[:, None] * np.diff(points, axis=0)[:, None])
        nearest, outward = (each.reshape(-1, 3, 3) for each in on_skin(tries.reshape(-1, 3)))
        rise = np.linalg.norm(nearest - tries, axis=-1)
        if np.any(rise.max(axis=1) > np.maximum(_HALF_AROUND * chords, closeness)):
            raise ValueError("The start and the end are nearly on opposite sides of the body, so there "
                             "is more than one way between them. Add the gap in two pieces, or as one "
                             "that goes all the way around.")
        split = np.flatnonzero(rise.max(axis=1) > closeness)
        if not len(split):
            break
        points = np.insert(points, split + 1, nearest[split, 1], axis=0)
        normals = np.insert(normals, split + 1, outward[split, 1], axis=0)
    return points, normals, moved
