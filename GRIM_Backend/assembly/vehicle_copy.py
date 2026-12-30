"""A copy of a vehicle with all its files in one folder, sorted as in the parts list, to keep or to hand on.

::

    rocket/
        rocket.assembly.json        opens in the tab, with its points and lines beside it
        rocket.grim                 the result, if it is that of the vehicle as it is
        Body/                       the response and the mesh of the body
        Fasteners/Size one/         the response and the CSV of each part in this folder of the list
        Parts/                      those of the parts that are in no folder
"""
from __future__ import annotations

from contextlib import suppress
from dataclasses import replace
import os
from pathlib import Path
import re
import shutil
import stat

from .model import (
    FEATURE_RECIPE_SUFFIX, _feature_record, _features_only_grim_output_path, _normalized_grim_output_path, _path_key,
    _resolved_user_path,
)
from .recipe import save_vehicle, saved_files, with_other_paths
from .values import is_there, writing

BODY, LOOSE = "Body", "Parts"
# Names that Windows keeps for itself, also with a dot and more after them, such as "Aux. panels".
RESERVED = re.compile(r"(con|prn|aux|nul|com[\d¹²³]|lpt[\d¹²³]|conin\$|conout\$)(?=\s*(\.|$))", re.IGNORECASE)


def on_disk(name):
    """The name of a folder of the list as Windows allows it."""

    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", name).strip().rstrip(". ") or "Folder"
    return RESERVED.sub(r"\1_", name, count=1) if RESERVED.match(name) else name


def _free(name, used, end=""):
    """The name itself, or with a number after it if it is used there; ``end`` stays last."""

    stem, unique, number = name.removesuffix(end), name, 2
    while unique.casefold() in used:
        unique, number = f"{stem}_{number}{end}", number + 1
    used.add(unique.casefold())
    return unique


def _copy(source, target):
    """Copy a file with its date. A copy of a file that can only be read can be written, and removed again."""

    with writing(target):
        shutil.copy2(source, target)
    mode = os.stat(target).st_mode
    if not mode & stat.S_IWRITE:
        os.chmod(target, mode | stat.S_IWRITE)


def _state(path):
    """What tells a file from another one that takes its place under the same name."""

    found = os.stat(path, follow_symlinks=False)
    return found.st_dev, found.st_ino, found.st_size, found.st_mtime_ns


def result_files(output):
    """The files of a result: itself, and that of its parts alone if that is from the same build."""

    result, parts = _normalized_grim_output_path(output), _features_only_grim_output_path(output)
    record = _feature_record(result)
    return (str(result), *((str(parts),) if record and record == _feature_record(parts) else ()))


def files_of_parts(values):
    """[(part key, its files)] in the order of the parts list."""

    return ([(("piece", piece["name"]), (piece["response"],)) for piece in values.pieces]
            + [(("ring", ring["name"]), (ring["with_gap"], ring["without_gap"])) for ring in values.rings]
            + [((kind, name), (path, getattr(values, f"{kind}_sources").get(name, {}).get("path", "")))
               for kind in ("point", "line") for name, path in getattr(values, f"{kind}_datasets").items()])


def copy_with_files(values, folder, name, *, result=()):
    """Save a vehicle as ``name`` with all its files in a new ``folder``; returns (its file, those not found).

    ``result`` are the files of its result. A file that several parts use is there once, with the first of them.
    """

    folder = Path(folder)
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise ValueError(f"{folder.name} exists already. Give the new folder another name.")
    folders, copies = [], {}            # what is taken away again if the copy fails

    def make(place):
        folders.extend(reversed([each for each in (place, *place.parents) if not each.exists()]))
        place.mkdir(parents=True, exist_ok=True)

    def new(target):
        """Refuse a name that another program has used in the meantime."""
        if os.path.lexists(target):
            raise ValueError(f"{target.name} is in {folder.name} already. Give the new folder another name.")

    def copy(source, target):
        new(target)
        with writing(target), open(target, "xb"):       # it is made here or not at all
            copies[target] = _state(target)[:2]
        try:
            _copy(source, target)
        finally:
            with suppress(OSError):
                if (state := _state(target))[:2] == copies[target]:
                    copies[target] = state

    if not folder.exists():
        folder.mkdir()
        folders.append(folder)
    vehicle = folder / (name + FEATURE_RECIPE_SUFFIX)
    places, used = {(): folder / LOOSE}, {folder: {
        Path(path).name.casefold() for path in (*result, *saved_files(vehicle).values())}}
    for each in values.folders.all():               # one that is outside comes before those in it
        outer, own = places[each[:-1]] if each[:-1] else folder, on_disk(each[-1])
        shared = next((name for name in (BODY, LOOSE) if outer == folder and name.casefold() == own.casefold()), "")
        places[each] = outer / (shared or _free(own, used.setdefault(outer, set())))
    copied, missing = {}, [Path(path).name for path in (values.point_locations_csv, values.line_locations_csv)
                           if path and not is_there(_resolved_user_path(path, base_dir=values.base_dir))]

    def take(paths, place):
        for path in filter(None, paths):
            source = _resolved_user_path(path, base_dir=values.base_dir)
            if _path_key(source) in copied:
                continue
            if not is_there(source):
                missing.append(source.name)
                continue
            make(place)
            target = place / _free(source.name, used.setdefault(place, set()), source.suffix)
            copy(source, target)
            copied[_path_key(source)] = str(target)

    try:
        take((values.base_grim, values.surface_mesh), folder / BODY)
        for part, files in files_of_parts(values):
            take(files, places[values.folders.of(part)])
        output = values.output_grim and _normalized_grim_output_path(values.output_grim, base_dir=values.base_dir)
        for path in result:
            copy(path, folder / Path(path).name)
        for path in saved_files(vehicle).values():
            new(path)
        placed = with_other_paths(values, lambda path: copied.get(
            _path_key(_resolved_user_path(path, base_dir=values.base_dir)), path) if path else path)
        saved = save_vehicle(replace(placed, output_grim=str(folder / output.name) if output else ""),
                             vehicle, built=bool(result), to_keep=True)
    except BaseException:
        for path, state in copies.items():
            with suppress(OSError):
                if _state(path) == state:               # else another program has put its own there
                    path.unlink()
        for path in reversed(folders):                  # one stays if something else is in it by now
            with suppress(OSError):
                path.rmdir()
        raise
    return saved, list(dict.fromkeys(missing))
