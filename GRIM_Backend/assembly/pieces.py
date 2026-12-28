"""Parts of a vehicle that were solved in 3-D and stay where they are, such as an inlet.

Each is one response that is already subtracted: the solution with the part less the one
without it. A record is a plain JSON-ready mapping, so recipes store it as it is:

    name, enabled, response

The physics lives in ``GRIM_Backend.assembly.calculation.pieces``.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable, Mapping

from .values import is_there, reading, remembered


def _backend():
    from GRIM_Backend.assembly.calculation import pieces

    return pieces


def normalize_pieces(pieces: Any) -> list[dict[str, Any]]:
    """Checked copies with every field present; a response that is not chosen yet is ""."""

    if not isinstance(pieces, (list, tuple)):
        raise ValueError("3-D parts must be a list.")
    result: list[dict[str, Any]] = []
    for index, piece in enumerate(pieces, 1):
        if not isinstance(piece, Mapping):
            raise ValueError(f"3-D part {index} must be an object.")
        name = str(piece.get("name", "")).strip()
        if not name:
            raise ValueError(f"3-D part {index} needs a name.")
        if name.casefold() in {other["name"].casefold() for other in result}:
            raise ValueError(f"Two 3-D parts are named {name!r}; give each its own name.")
        enabled = piece.get("enabled", True)
        if not isinstance(enabled, bool):
            raise ValueError(f"{name}: enabled must be true or false.")
        result.append({"name": name, "enabled": enabled, "response": str(piece.get("response") or "").strip()})
    return result


def piece_files(pieces: Iterable[Mapping[str, Any]]):
    """(name, path) of every response chosen so far."""

    for piece in pieces:
        if piece["response"]:
            yield piece["name"], piece["response"]


def piece_name(path) -> str:
    """A name for the part of this response file."""

    name = " ".join(Path(path).stem.replace("_", " ").split()) or "Part"
    return name[:1].upper() + name[1:]


@remembered
def _problem(name, response, body, looks, nose_azimuth_deg):
    """Why this response can't be added, given the (path, size, time) of the files."""

    from GRIM_Backend.assembly.calculation.body_axes import file_counts_as_phi

    backend = _backend()
    try:
        with reading(response[0]):
            piece = backend.Piece(name, response[0])
        if body is not None:
            with reading(body[0]):
                grid = backend.grid_of_body(body[0], *looks, nose_azimuth_deg=nose_azimuth_deg)
                as_phi = file_counts_as_phi(body[0])
            piece.on_grid(grid, body_counts_as_phi=as_phi)
    except PermissionError:
        raise
    except (OSError, ValueError, KeyError) as exc:
        return str(exc).removeprefix(f"Part {name!r}: ").rstrip(".")
    return ""


def piece_problem(piece: Mapping[str, Any], *, base_dir: str | None = None, body: str = "",
                  looks=(None, None, None), nose_azimuth_deg: float | None = None) -> str:
    """What still has to be done for this part, or an empty string.

    With the ``body`` response it is also checked that the part has all its looks, or those
    entered as frequencies, azimuths and elevations.
    """

    from GRIM_Backend.assembly.model import _resolved_user_path

    if not piece["response"]:
        return f"choose the response of {piece['name']}"
    stamps = []
    for path in (piece["response"], body):
        source = _resolved_user_path(path, base_dir=base_dir) if path else None
        if source is None or not is_there(source):
            stamps.append(None)
            continue
        stat = source.stat()
        stamps.append((str(source), stat.st_size, stat.st_mtime_ns))
    if stamps[0] is None:
        return f"find the missing file {Path(piece['response']).name} of {piece['name']}"
    looks = tuple(None if axis is None else tuple(axis) for axis in looks)
    return _problem(piece["name"], stamps[0], stamps[1], looks, nose_azimuth_deg)


@remembered
def _placed_problem(path, stand_up, _size, _modified):
    from GRIM_Backend.assembly.calculation.placed_response import load_placed_response

    try:
        with reading(path):
            load_placed_response(path, stand_up=stand_up)
    except PermissionError:
        raise
    except (OSError, ValueError, KeyError) as exc:
        return str(exc).removeprefix("Part '': ").rstrip(".")
    return ""


def placed_problem(response, *, base_dir: str | None = None, stand_up: bool = False) -> str:
    """Why a response can't stand at the points of a CSV, where it is seen turned, or an empty string.

    ``stand_up`` is for a round part that GHOST solved lying on its side.
    """

    from GRIM_Backend.assembly.model import _resolved_user_path

    source = _resolved_user_path(response, base_dir=base_dir)
    if not source.is_file():
        return f"{Path(response).name} was not found"
    stat = source.stat()
    return _placed_problem(str(source), stand_up, stat.st_size, stat.st_mtime_ns)
