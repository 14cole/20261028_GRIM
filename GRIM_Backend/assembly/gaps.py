"""What a response file holds, and gaps from a solve with them and one without them.

The 2-D response of a line part is one that is subtracted already, or made here from two. A gap
all the way around a round body is a plain JSON-ready record, so recipes store it as it is:

    name, enabled, with_gap, without_gap

The physics lives in ``GRIM_Backend.assembly.calculation.ring_gaps``.
"""
from __future__ import annotations

from functools import lru_cache
import io
from pathlib import Path
import re
import tempfile
from typing import Any, Iterable, Mapping
import zipfile

import numpy as np

from .values import is_there, reading, refuse_damaged, remembered

RING_FILES = {"with_gap": "with the gap", "without_gap": "without the gap"}
_CLEAN_WORDS = {"no", "not", "without", "wo", "clean", "smooth", "plain", "base", "baseline", "closed", "nogap"}
_GAP_WORDS = {"with", "gap", "gaps", "gapped", "seam", "slot", "groove", "notch", "step", "joint"}


# ---- what a response file holds ---------------------------------------------

@lru_cache(maxsize=64)
def _response_traits_cached(path, size, modified):
    from GRIM_Backend.assembly.calculation.body_axes import file_lies_on_its_side
    from GRIM_Backend.integrations.ghost import load_ghost_module

    kept = ("units", "history", "assembly_response_role", "coherent_sample_qa_json", "phase_reference",
            "frequencies", "operation_provenance_json")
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
    if "feature_sum radar-frame" in text("history") and file_lies_on_its_side(path):
        traits.add("on its side")
    if text("assembly_response_role") == "features_only_delta":
        traits.add("parts only")
    if '"coherent-subtract"' in text("coherent_sample_qa_json"):
        traits.add("difference")
    if "vehicle frame" in text("phase_reference"):
        traits.add("vehicle axes")
    if "cavity frame" in text("phase_reference"):
        traits.add("own axes")
    return frozenset(traits), tuple(np.ravel(fields.get("frequencies", ())).astype(float).tolist())


def _traits(path, base_dir):
    from GRIM_Backend.assembly.model import _resolved_user_path

    try:
        source = _resolved_user_path(path, base_dir=base_dir)
        stat = source.stat()
        return _response_traits_cached(str(source), stat.st_size, stat.st_mtime_ns)
    except Exception:       # that of a damaged file is told where the file is needed
        return frozenset(), ()


def as_sentence(problem) -> str:
    """What is wrong, with a capital letter and a period. The name of a file stays as it is."""

    return (problem if "." in problem.split(" ")[0] else problem[:1].upper() + problem[1:]) + "."


def response_traits(path, *, base_dir=None) -> frozenset[str]:
    """What sets a response apart: "2-D" or "3-D", "round body" for one that GHOST solved,
    "whole" for a 2-D solution with nothing subtracted, "difference" and "parts only", and
    "vehicle axes" for one that was solved in the axes of its mesh, "own axes" for one of GHOST
    that is for points only, and "on its side" for a round part that GHOST solved lying down."""

    return _traits(path, base_dir)[0]


def frequencies_ghz(path, *, base_dir=None) -> tuple[float, ...]:
    """The frequencies in a response; none if it can't be read."""

    return _traits(path, base_dir)[1] if path else ()


def frequency_problem(response, wanted, *, base_dir=None) -> str:
    """What to do about a response that lacks some of the ``wanted`` frequencies, or an empty string."""

    held, wanted = np.array(frequencies_ghz(response, base_dir=base_dir)), np.array(wanted, dtype=float)
    if not held.size or not wanted.size:
        return ""
    missing = wanted[np.abs(wanted[:, None] - held).min(axis=1) > 1.0e-6]
    if not missing.size:
        return ""
    more = f" and {len(missing) - 1} more of the body's frequencies" if len(missing) > 1 else ""
    return (f"solve {Path(response).name} at {missing[0]:g} GHz{more} too, or enter only the frequencies that both "
            "have under Checks and options")


def is_ring_pair(paths) -> bool:
    """Whether two responses are round bodies from GHOST that differ by a gap."""

    if len(paths) != 2 or not all("round body" in response_traits(path) for path in paths):
        return False
    try:
        with reading(*paths):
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
    from GRIM_Backend.assembly.calculation import ring_gaps

    return ring_gaps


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


@remembered
def _pair_problem(name, *stamps):
    files = [path for path, _size, _modified in stamps]
    try:
        with reading(*files):
            _ring_module().RingGap(name, *files)
    except PermissionError:
        raise
    except (OSError, ValueError, KeyError) as exc:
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
        if not is_there(source):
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
    with reading(path), np.load(path, allow_pickle=False) as held:
        return {key: held[key] for key in held.files}


def _made_of(featured, clean) -> str:
    """What the file of a difference says about where it is from."""

    return f"make_delta_grim: {featured.name} - {clean.name}"


def made_from(difference, responses) -> tuple:
    """The (with the gap, without it) in ``responses`` that ``subtract_gap`` made this file from, or ().

    The file says so itself. If it is gone its name tells, where a number at the end can belong to the
    second response or count the differences.
    """

    difference, places = Path(difference).resolve(), {path: Path(path).resolve() for path in responses}
    pairs = [(with_gap, without_gap) for with_gap, featured in places.items()
             if featured.parent == difference.parent and difference.stem.startswith(f"{featured.stem}_minus_")
             for without_gap, clean in places.items() if clean != featured]
    try:
        with np.load(difference, allow_pickle=False) as held:
            history = str(held["history"])
    except Exception:       # it is gone, damaged or says nothing
        history = ""
    if history.startswith("make_delta_grim: "):
        return next((pair for pair in pairs if history == _made_of(*map(places.get, pair))), ())
    for name in (difference.stem, re.sub(r"_\d+$", "", difference.stem)):
        for with_gap, without_gap in pairs:
            if name == f"{places[with_gap].stem}_minus_{places[without_gap].stem}":
                return with_gap, without_gap
    return ()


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
            refuse_damaged(path)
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
            history=_made_of(featured, clean)))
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
            except (OSError, ValueError):
                pass
            number += 1
