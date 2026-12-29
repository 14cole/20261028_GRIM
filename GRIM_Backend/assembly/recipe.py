"""Saved vehicles: how they are written, read, and find their files again.

Form values and preflight policies are resolved lazily from the Qt-free model.
"""
from __future__ import annotations

from GRIM_Backend.assembly.folders import PartFolders
from GRIM_Backend.assembly.gaps import RING_FILES, normalize_rings, ring_files
from GRIM_Backend.assembly.pieces import normalize_pieces, piece_files
from GRIM_Backend.assembly.values import (
    FeatureAssemblyValues, LoadedFeatureAssemblyRecipe, is_there, normalize_point_sources, normalize_response_settings,
    parse_body_turn, writing,
)

from contextlib import contextmanager
from dataclasses import replace
import errno
import json
import os
from pathlib import Path
import shutil
import tempfile
import time
from typing import Any, Callable, Iterable, Mapping


def _recipe_target_path(value: str | Path) -> Path:
    from GRIM_Backend.assembly.model import (
        FEATURE_RECIPE_SUFFIX,
        _clean_path,
    )
    raw = _clean_path(value)
    if not raw:
        raise ValueError("Choose where to save the vehicle.")
    target = Path(raw).expanduser()
    if target.suffix.casefold() != ".json":
        target = Path(str(target) + FEATURE_RECIPE_SUFFIX)
    return target.resolve()

def _recipe_relative_path(
    value: Any,
    *,
    source_base_dir: Any,
    recipe_dir: Path,
) -> str:
    """A path as it is stored: relative to the vehicle's file when possible."""
    from GRIM_Backend.assembly.model import (
        _clean_path,
        _resolved_user_path,
    )

    if not _clean_path(value):
        return ""
    resolved = _resolved_user_path(value, base_dir=source_base_dir)
    try:
        relative = os.path.relpath(str(resolved), str(recipe_dir))
    except ValueError:  # Different Windows drives cannot form a relative path.
        return str(resolved)
    return Path(relative).as_posix()

def _recipe_absolute_path(value: Any, *, recipe_dir: Path) -> str:
    from GRIM_Backend.assembly.model import (
        _clean_path,
    )
    raw = _clean_path(value)
    if not raw:
        return ""
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = recipe_dir / path
    return str(path.resolve())

RESULT = "result"       # its role among the files that the file of a vehicle lists


def _result_path(values: FeatureAssemblyValues) -> str:
    from GRIM_Backend.assembly.model import _normalized_grim_output_path

    return str(_normalized_grim_output_path(values.output_grim, base_dir=values.base_dir))


def _recipe_source_items(
    values: FeatureAssemblyValues,
) -> tuple[tuple[str, str | None, str], ...]:
    from GRIM_Backend.assembly.model import (
        _clean_path,
    )
    items: list[tuple[str, str | None, str]] = [
        ("base_grim", None, _clean_path(values.base_grim)),
        ("surface_mesh", None, _clean_path(values.surface_mesh)),
        ("point_locations_csv", None, _clean_path(values.point_locations_csv)),
        ("line_locations_csv", None, _clean_path(values.line_locations_csv)),
    ]
    items.extend(
        ("point_dataset", str(dataset_id), _clean_path(path))
        for dataset_id, path in sorted(values.point_datasets.items())
    )
    items.extend(
        ("line_dataset", str(dataset_id), _clean_path(path))
        for dataset_id, path in sorted(values.line_datasets.items())
    )
    items.extend(
        ("gap_response", which, _clean_path(path)) for which, path in ring_files(values.rings)
    )
    items.extend(
        ("part_response", name, _clean_path(path)) for name, path in piece_files(values.pieces)
    )
    return tuple(item for item in items if item[2])

def _with_ring_paths(rings, convert) -> list[dict[str, Any]]:
    """Checked records of the gaps around the body with both paths converted."""

    return [{**ring, **{key: convert(ring[key]) for key in RING_FILES}} for ring in normalize_rings(rings)]

def _with_piece_paths(pieces, convert) -> list[dict[str, Any]]:
    """Checked records of the 3-D parts with every path converted."""

    return [{**piece, "response": convert(piece["response"])} for piece in normalize_pieces(pieces)]

def feature_assembly_recipe_payload(
    values: FeatureAssemblyValues,
    *,
    recipe_path: str | Path,
    include_source_manifest: bool = True,
    built: bool = False,
    to_keep: bool = False,
) -> dict[str, Any]:
    """What is written for a vehicle, with a lightweight identity of each of its files.

    When its result was ``built`` from it as it is, that is told by the identity of the result. A copy
    ``to_keep`` has a checksum of large files too: they can get another date when it is moved or unpacked.
    """
    from GRIM_Backend.assembly.model import (
        FEATURE_RECIPE_HASH_LIMIT_BYTES,
        FEATURE_RECIPE_SCHEMA,
        FEATURE_RECIPE_VERSION,
        _FileFingerprint,
        _fingerprint_file,
        _path_key,
        _resolved_user_path,
    )

    if not isinstance(values, FeatureAssemblyValues):
        raise TypeError("values must be FeatureAssemblyValues")
    target = _recipe_target_path(recipe_path)
    recipe_dir = target.parent

    def relative(path: Any) -> str:
        return _recipe_relative_path(
            path,
            source_base_dir=values.base_dir,
            recipe_dir=recipe_dir,
        )

    serialized_values: dict[str, Any] = {
        "point_response_settings": normalize_response_settings(values.point_response_settings, "point"),
        "line_response_settings": normalize_response_settings(values.line_response_settings, "line"),
        **{key: getattr(values, key) for key in ("study_frequencies_ghz", "study_azimuths_deg", "study_elevations_deg")},
        "body_turn_deg": parse_body_turn(values.body_turn_deg),
        "base_grim": relative(values.base_grim),
        "output_grim": relative(values.output_grim),
        "coordinate_units": str(values.coordinate_units),
        "surface_mesh": relative(values.surface_mesh),
        "surface_units": str(values.surface_units),
        "flip_surface_normals": bool(values.flip_surface_normals),
        "shadow": bool(values.shadow),
        "shadow_bias_m": (
            None
            if values.shadow_bias_m is None
            else float(values.shadow_bias_m)
        ),
        "point_locations_csv": relative(values.point_locations_csv),
        "line_locations_csv": relative(values.line_locations_csv),
        "skin_tol_m": float(values.skin_tol_m),
        "skin_phase_tol_deg": float(values.skin_phase_tol_deg),
        "normal_tol_deg": float(values.normal_tol_deg),
        # Every path above is relative to the folder of the vehicle's file.
        "base_dir": ".",
        "point_datasets": {
            str(dataset_id): relative(path)
            for dataset_id, path in sorted(values.point_datasets.items())
        },
        "line_datasets": {
            str(dataset_id): relative(path)
            for dataset_id, path in sorted(values.line_datasets.items())
        },
        "excluded_point_placement_ids": sorted(
            str(value) for value in values.excluded_point_placement_ids
        ),
        "excluded_line_ids": sorted(
            str(value) for value in values.excluded_line_ids
        ),
        "rings": _with_ring_paths(values.rings, relative),
        "pieces": _with_piece_paths(values.pieces, relative),
        **{key: {
            name: {**source, "path": relative(source["path"])}
            for name, source in sorted(normalize_point_sources(getattr(values, key)).items())
        } for key in ("point_sources", "line_sources")},
        **({"folders": values.folders.saved()} if values.folders.parts else {}),
    }

    manifest: list[dict[str, Any]] = []
    items = _recipe_source_items(values) + (((RESULT, None, _result_path(values)),) if built else ())
    for role, dataset_id, path in (items if include_source_manifest else ()):
        resolved = _resolved_user_path(path, base_dir=values.base_dir)
        try:
            size = int(resolved.stat().st_size) if resolved.is_file() else None
            include_hash = bool(
                size is not None and (to_keep or size <= FEATURE_RECIPE_HASH_LIMIT_BYTES)
            )
            fingerprint = _fingerprint_file(
                path,
                base_dir=values.base_dir,
                include_hash=include_hash,
            )
        except OSError:
            fingerprint = _FileFingerprint(
                resolved_path=_path_key(resolved), exists=False
            )
        record: dict[str, Any] = {
            "role": role,
            "path": relative(path),
            "exists": fingerprint.exists,
            "size": fingerprint.size,
            "mtime_ns": fingerprint.mtime_ns,
        }
        if dataset_id is not None:
            record["dataset_id"] = dataset_id
        if fingerprint.sha256 is not None:
            record["sha256"] = fingerprint.sha256
        manifest.append(record)

    return {
        "schema": FEATURE_RECIPE_SCHEMA,
        "version": FEATURE_RECIPE_VERSION,
        "path_policy": "relative-to-recipe",
        "values": serialized_values,
        "source_manifest": manifest,
    }

def write_feature_assembly_recipe(
    values: FeatureAssemblyValues,
    path: str | Path,
    *,
    include_source_manifest: bool = True,
    built: bool = False,
    to_keep: bool = False,
) -> Path:
    """Write the file of a vehicle in one step. Its points and lines stay in the files they are in."""

    target = _recipe_target_path(path)
    if not target.parent.is_dir():
        raise FileNotFoundError(f"The folder {target.parent} was not found.")
    payload = feature_assembly_recipe_payload(
        values,
        recipe_path=target,
        include_source_manifest=include_source_manifest,
        built=built,
        to_keep=to_keep,
    )
    serialized = json.dumps(
        payload,
        indent=2,
        ensure_ascii=False,
        allow_nan=False,
    ) + "\n"
    temporary_name = ""
    try:
        with writing(target), tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            prefix=f".{target.name}.",
            suffix=".tmp",
            dir=target.parent,
            delete=False,
        ) as stream:
            temporary_name = stream.name
            stream.write(serialized)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary_name, target)
    finally:
        if temporary_name:
            try:
                Path(temporary_name).unlink(missing_ok=True)
            except OSError:
                pass
    return target

def _recipe_string_mapping(value: Any, label: str) -> dict[str, str]:
    if not isinstance(value, Mapping):
        raise ValueError(f"The saved vehicle's {label} must be an object.")
    result: dict[str, str] = {}
    for key, path in value.items():
        dataset_id = str(key).strip()
        if not dataset_id or not isinstance(path, str):
            raise ValueError(
                f"The saved vehicle's {label} must map nonempty IDs to paths."
            )
        result[dataset_id] = path
    return result

def _recipe_id_set(value: Any, label: str) -> set[str]:
    if not isinstance(value, list):
        raise ValueError(f"The saved vehicle's {label} must be a list.")
    result = {str(item).strip() for item in value}
    if "" in result or len(result) != len(value):
        raise ValueError(
            f"The saved vehicle's {label} contains a blank or duplicate ID."
        )
    return result

def _is_as_recorded(path: str, record: Mapping[str, Any], *, moved: bool = False) -> bool | None:
    """Whether a file is the one that a vehicle was saved with, or None if it is not there.

    One that was ``moved`` can have another date. Where the vehicle has no checksum, its size has to do then.
    """
    from GRIM_Backend.assembly.model import FEATURE_RECIPE_HASH_LIMIT_BYTES, _fingerprint_file

    now, checksum = _fingerprint_file(path, include_hash=False), record.get("sha256")
    if not now.exists or now.size != record.get("size"):
        return False if now.exists else None
    same = now.mtime_ns == record.get("mtime_ns")
    if not isinstance(checksum, str):
        return same or moved
    # A large file is only read for this if it has another date.
    return same and now.size > FEATURE_RECIPE_HASH_LIMIT_BYTES or _fingerprint_file(path).sha256 == checksum


def read_feature_assembly_recipe(
    path: str | Path,
) -> LoadedFeatureAssemblyRecipe:
    """Read a saved vehicle, and which of its files are gone or have changed since."""
    from GRIM_Backend.assembly.model import (
        FEATURE_RECIPE_SCHEMA,
        FEATURE_RECIPE_VERSION,
        UNIT_CHOICES,
        _clean_path,
        _require_finite_nonnegative,
        parse_study_samples,
    )

    source = Path(_clean_path(path)).expanduser().resolve()
    try:
        payload = json.loads(source.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"{source.name} is not valid JSON ({exc.msg} at line {exc.lineno})."
        ) from exc
    if not isinstance(payload, Mapping):
        raise ValueError("The saved vehicle's root must be a JSON object.")
    if payload.get("schema") != FEATURE_RECIPE_SCHEMA:
        raise ValueError(f"{source.name} is not a vehicle that GRIM saved.")
    version = payload.get("version")
    if type(version) is not int or version != FEATURE_RECIPE_VERSION:
        raise ValueError(
            f"{source.name} was saved by another version of GRIM (file version {version!r}, and this one "
            f"reads {FEATURE_RECIPE_VERSION}). Put the vehicle together again."
        )
    raw_values = payload.get("values")
    if not isinstance(raw_values, Mapping):
        raise ValueError("The saved vehicle's values must be a JSON object.")

    required = {
        "base_grim",
        "output_grim",
        "coordinate_units",
        "surface_mesh",
        "surface_units",
        "flip_surface_normals",
        "shadow",
        "shadow_bias_m",
        "point_locations_csv",
        "line_locations_csv",
        "skin_tol_m",
        "skin_phase_tol_deg",
        "normal_tol_deg",
        "base_dir",
        "point_datasets",
        "line_datasets",
        "excluded_point_placement_ids",
        "excluded_line_ids",
        "point_response_settings",
        "line_response_settings",
        "study_frequencies_ghz",
        "study_azimuths_deg",
        "study_elevations_deg",
        "body_turn_deg",
        "rings",
        "pieces",
        "point_sources",
        "line_sources",
    }
    missing = sorted(required - set(raw_values))
    if missing:
        raise ValueError(
            "The saved vehicle is missing value(s): " + ", ".join(missing)
        )
    for key in (
        "base_grim",
        "output_grim",
        "surface_mesh",
        "point_locations_csv",
        "line_locations_csv",
    ):
        if not isinstance(raw_values[key], str):
            raise ValueError(f"The saved vehicle's {key} must be a path string.")
    if any(
        not isinstance(raw_values[key], bool)
        for key in ("flip_surface_normals", "shadow")
    ):
        raise ValueError("The saved vehicle's yes-or-no settings must be true or false.")
    coordinate_units = str(raw_values["coordinate_units"])
    surface_units = str(raw_values["surface_units"])
    supported_units = {value for _label, value in UNIT_CHOICES}
    if coordinate_units and coordinate_units not in supported_units:
        raise ValueError("The saved vehicle has unsupported coordinate units.")
    if surface_units and surface_units not in supported_units:
        raise ValueError("The saved vehicle has unsupported surface units.")
    skin_tol = _require_finite_nonnegative(
        raw_values["skin_tol_m"], "The skin distance tolerance"
    )
    phase_tol = _require_finite_nonnegative(
        raw_values["skin_phase_tol_deg"], "The skin phase tolerance"
    )
    normal_tol = _require_finite_nonnegative(
        raw_values["normal_tol_deg"], "The normal tolerance"
    )
    if skin_tol > 0.1:
        raise ValueError(
            "The saved vehicle's skin distance tolerance must not exceed 3.937 in."
        )
    if not 0.0 < phase_tol <= 90.0:
        raise ValueError(
            "The saved vehicle's skin phase tolerance must be above 0 and at most "
            "90 degrees."
        )
    if normal_tol >= 90.0:
        raise ValueError("The saved vehicle's normal tolerance must be below 90 degrees.")
    shadow_bias_raw = raw_values["shadow_bias_m"]
    shadow_bias = (
        None
        if shadow_bias_raw is None
        else _require_finite_nonnegative(shadow_bias_raw, "The shadow bias")
    )

    point_paths = _recipe_string_mapping(
        raw_values["point_datasets"], "point_datasets"
    )
    line_paths = _recipe_string_mapping(
        raw_values["line_datasets"], "line_datasets"
    )
    recipe_dir = source.parent
    values = FeatureAssemblyValues(
        point_response_settings=normalize_response_settings(raw_values["point_response_settings"], "point"),
        line_response_settings=normalize_response_settings(raw_values["line_response_settings"], "line"),
        base_grim=_recipe_absolute_path(raw_values["base_grim"], recipe_dir=recipe_dir),
        output_grim=_recipe_absolute_path(raw_values["output_grim"], recipe_dir=recipe_dir),
        coordinate_units=coordinate_units,
        surface_mesh=_recipe_absolute_path(raw_values["surface_mesh"], recipe_dir=recipe_dir),
        surface_units=surface_units,
        flip_surface_normals=raw_values["flip_surface_normals"],
        shadow=raw_values["shadow"],
        shadow_bias_m=shadow_bias,
        point_locations_csv=_recipe_absolute_path(
            raw_values["point_locations_csv"], recipe_dir=recipe_dir
        ),
        line_locations_csv=_recipe_absolute_path(
            raw_values["line_locations_csv"], recipe_dir=recipe_dir
        ),
        skin_tol_m=skin_tol,
        skin_phase_tol_deg=phase_tol,
        normal_tol_deg=normal_tol,
        **{key: parse_study_samples(raw_values[key]) for key in ("study_frequencies_ghz", "study_azimuths_deg", "study_elevations_deg")},
        body_turn_deg=parse_body_turn(raw_values["body_turn_deg"]),
        base_dir=None,
        point_datasets={
            dataset_id: _recipe_absolute_path(value, recipe_dir=recipe_dir)
            for dataset_id, value in point_paths.items()
        },
        line_datasets={
            dataset_id: _recipe_absolute_path(value, recipe_dir=recipe_dir)
            for dataset_id, value in line_paths.items()
        },
        excluded_point_placement_ids=_recipe_id_set(
            raw_values["excluded_point_placement_ids"],
            "excluded_point_placement_ids",
        ),
        excluded_line_ids=_recipe_id_set(
            raw_values["excluded_line_ids"], "excluded_line_ids"
        ),
        rings=_with_ring_paths(
            raw_values["rings"],
            lambda path: _recipe_absolute_path(path, recipe_dir=recipe_dir),
        ),
        pieces=_with_piece_paths(
            raw_values["pieces"],
            lambda path: _recipe_absolute_path(path, recipe_dir=recipe_dir),
        ),
        **{key: {
            name: {**source, "path": _recipe_absolute_path(source["path"], recipe_dir=recipe_dir)}
            for name, source in normalize_point_sources(raw_values[key]).items()
        } for key in ("point_sources", "line_sources")},
        folders=PartFolders.read(raw_values.get("folders", [])),
    )
    for kind in PLACED:
        placed, own = getattr(values, f"{kind}_locations_csv"), saved_files(source)[kind]
        if placed and not is_there(Path(placed)) and is_there(own):     # it named those of the vehicle it came from
            setattr(values, f"{kind}_locations_csv", str(own))

    current_sources = {
        (role, dataset_id): path_value
        for role, dataset_id, path_value in _recipe_source_items(values)
    }
    if values.output_grim:
        current_sources[RESULT, None] = _result_path(values)
    warnings: list[str] = []
    changed: list[str] = []
    raw_manifest = payload.get("source_manifest")
    if not isinstance(raw_manifest, list):
        raise ValueError("The saved vehicle's source_manifest must be a list.")
    seen_manifest_keys: set[tuple[str, str | None]] = set()
    result_is_current = False
    for index, record in enumerate(raw_manifest):
        if not isinstance(record, Mapping):
            raise ValueError(
                f"The saved vehicle's source_manifest entry {index} must be an object."
            )
        role = str(record.get("role", "")).strip()
        dataset_raw = record.get("dataset_id")
        dataset_id = None if dataset_raw is None else str(dataset_raw).strip()
        key = (role, dataset_id)
        if not role or key in seen_manifest_keys:
            raise ValueError(
                "The saved vehicle's source_manifest contains a blank or duplicate role."
            )
        seen_manifest_keys.add(key)
        current_path = current_sources.get(key)
        if not current_path:
            continue
        display = Path(current_path).name
        saved_exists = record.get("exists")
        if not isinstance(saved_exists, bool):
            raise ValueError(
                f"The saved vehicle's source_manifest {display} has invalid exists state."
            )
        try:
            same = _is_as_recorded(current_path, record)
        except OSError as exc:
            if role != RESULT:
                warnings.append(f"{display} could not be compared with the saved vehicle ({exc})")
            continue
        if same is None:
            if role != RESULT:
                warnings.append(f"{display} was not found")
            continue
        if not saved_exists:
            continue
        if role == RESULT:
            result_is_current = same
        elif not same:
            changed.append(display)

    changed = list(dict.fromkeys(changed))
    return LoadedFeatureAssemblyRecipe(
        path=source,
        values=values,
        source_warnings=(*dict.fromkeys(warnings), *(f"{name} changed since the vehicle was saved" for name in changed)),
        changed_files=tuple(changed),
        result_is_current=result_is_current and not changed and not warnings,
    )


# ---- saving a vehicle with its points and lines --------------------------------------------------

PLACED = {"point": "points", "line": "lines"}


def vehicle_name(path: str | Path) -> str:
    """The name of a vehicle: that of its file without the ending."""

    return Path(path).name.removesuffix(".json").removesuffix(".assembly")


def saved_files(path: str | Path) -> dict[str, Path]:
    """The file of a vehicle, and those of its points and lines beside it.

    ``study.json`` and ``study.assembly.json`` are two vehicles, and each has its own.
    """

    path = Path(path)
    return {"vehicle": path, **{
        kind: path.with_name(f"{path.name.removesuffix('.json')}.{word}.csv") for kind, word in PLACED.items()}}


def built_vehicle(output: str | Path) -> Path:
    """The file that a vehicle is saved in with its result, beside that and under the same name."""

    from GRIM_Backend.assembly.model import FEATURE_RECIPE_SUFFIX

    return Path(output).with_suffix(FEATURE_RECIPE_SUFFIX)


@contextmanager
def as_before_on_failure(files: Iterable[Path]):
    """Put files back as they were, or take them away, if what is done with them fails."""

    earlier = {file: file.read_bytes() if file.is_file() else None for file in files}
    try:
        yield
    except BaseException:
        for file, content in earlier.items():
            try:
                if content is None:
                    file.unlink(missing_ok=True)
                elif file.read_bytes() != content:
                    file.write_bytes(content)
            except OSError:
                pass                    # what went wrong first is told
        raise


def save_vehicle(values: FeatureAssemblyValues, path: str | Path, *, built: bool = False,
                 to_keep: bool = False) -> Path:
    """Save a vehicle with copies of its points and lines beside it, so that it shares them with no other.

    ``values`` stay as they are. Responses, meshes and the user's own CSVs are named, not copied; see
    ``vehicle_copy`` for that. ``built`` and ``to_keep`` are told in ``feature_assembly_recipe_payload``.
    Points or lines that are not there are an error, except in a copy ``to_keep``, which tells it itself.
    """

    from GRIM_Backend.assembly.model import _path_key, _resolved_user_path

    target = _recipe_target_path(path)
    if not target.parent.is_dir():
        raise FileNotFoundError(f"The folder {target.parent} was not found.")
    files, saved = saved_files(target), replace(values)
    with as_before_on_failure(files.values()):
        for kind in PLACED:
            placed = getattr(values, f"{kind}_locations_csv")
            if not placed:
                continue
            source = _resolved_user_path(placed, base_dir=values.base_dir)
            if not is_there(source):
                if not to_keep:
                    raise FileNotFoundError(errno.ENOENT, os.strerror(errno.ENOENT), str(source))
            elif _path_key(source) != _path_key(files[kind]):
                with writing(files[kind]):
                    shutil.copyfile(source, files[kind])
            setattr(saved, f"{kind}_locations_csv", str(files[kind]))
        return write_feature_assembly_recipe(saved, target, built=built, to_keep=to_keep)


# ---- files that were moved -----------------------------------------------------------------------

def all_files(values: FeatureAssemblyValues) -> list[str]:
    """Every file that a vehicle names, also the CSVs that its points came from."""

    return list(dict.fromkeys([path for _role, _name, path in _recipe_source_items(values)] + [
        source["path"] for kind in PLACED
        for source in normalize_point_sources(getattr(values, f"{kind}_sources")).values()]))


def missing_files(values: FeatureAssemblyValues) -> list[str]:
    """Those of its files that are not where the vehicle has them."""

    from GRIM_Backend.assembly.model import _resolved_user_path

    return [path for path in all_files(values)
            if not is_there(_resolved_user_path(path, base_dir=values.base_dir))]


def find_by_name(
    paths: Iterable[str], folder: str | Path, *, seconds: float = 10.0,
    is_another: Callable[[str, Path], bool] = lambda path, file: False,
) -> tuple[dict[str, str], list[str], bool]:
    """({path: where a file of that name is now}, names for which that is not clear, whether all was searched).

    One in the folder itself is taken before those in the folders within it. Of several there, the one
    whose own folders are named as before is taken. One file is not taken for two different ones, and
    none of which ``is_another(path, file)`` says that it is not the one of ``path``. A search that takes
    too long ends with the folder itself.
    """

    folder, wanted, inside = Path(folder), {}, {}
    for path in paths:
        wanted.setdefault(Path(path).name.casefold(), []).append(path)
    end, whole = time.monotonic() + seconds, True
    for place, _folders, names in os.walk(folder):
        for name in names:
            if name.casefold() in wanted:
                inside.setdefault(name.casefold(), []).append(Path(place, name))
        if time.monotonic() > end:
            inside = {name: near for name, files in inside.items()
                      if (near := [file for file in files if file.parent == folder])}
            whole = False
            break

    def alike(file, path):          # how many of the folders above have the same names
        count = 0
        for one, other in zip(file.parent.parts[::-1], Path(path).parent.parts[::-1]):
            if one.casefold() != other.casefold():
                break
            count += 1
        return count

    found, unclear = {}, []
    for name, before in wanted.items():
        fitting = {}
        for path in before:
            files = [file for file in inside.get(name, ()) if not is_another(path, file)]
            files = [file for file in files if file.parent == folder] or files
            best = max((alike(file, path) for file in files), default=0)
            fitting[path] = [str(file) for file in files if alike(file, path) == best]
        chosen = [each[0] for each in fitting.values() if len(each) == 1]
        for path, each in fitting.items():
            if len(each) == 1 and chosen.count(each[0]) == 1:
                found[path] = each[0]
            elif each:
                unclear.append(Path(each[0]).name)
    return found, list(dict.fromkeys(unclear)), whole


def files_as_saved(vehicle: str | Path) -> dict[str, Mapping[str, Any]]:
    """{path: what is recorded of that file} in a saved vehicle."""

    folder = Path(vehicle).parent
    return {_recipe_absolute_path(record["path"], recipe_dir=folder): record
            for record in json.loads(Path(vehicle).read_text(encoding="utf-8"))["source_manifest"]}


def used_by_others(values: FeatureAssemblyValues, missing: Iterable[str],
                   saved: Mapping[str, Mapping[str, Any]]) -> Callable[[str, Path], bool]:
    """Whether a file is that of another part, and not the ``missing`` one of a path; see ``find_by_name``.

    Parts can share a file. So one that has the checksum with which the vehicle was ``saved`` is the missing one.
    """
    from GRIM_Backend.assembly.model import _path_key, _resolved_user_path

    used = {_path_key(_resolved_user_path(path, base_dir=values.base_dir))
            for path in all_files(values) if path not in missing}
    return lambda path, file: _path_key(file) in used and not (
        (record := saved.get(path, {})).get("sha256") and _is_as_recorded(str(file), record))


def changed_since_saved(saved: Mapping[str, Mapping[str, Any]], found: Mapping[str, str]) -> list[str]:
    """The names of those files, ``found`` in another place, that are not as the vehicle was ``saved`` with them."""

    return list(dict.fromkeys(
        Path(now).name for path, record in saved.items()
        if (now := found.get(path)) and record["exists"] and not _is_as_recorded(now, record, moved=True)))


def with_other_paths(values: FeatureAssemblyValues, convert: Callable[[str], str]) -> FeatureAssemblyValues:
    """The same vehicle with the path of each of its files converted. The result keeps its place."""

    each = lambda paths: {name: convert(path) for name, path in paths.items()}
    return replace(
        values,
        **{key: convert(getattr(values, key)) for key in (
            "base_grim", "surface_mesh", "point_locations_csv", "line_locations_csv")},
        point_datasets=each(values.point_datasets), line_datasets=each(values.line_datasets),
        rings=_with_ring_paths(values.rings, convert), pieces=_with_piece_paths(values.pieces, convert),
        **{key: {name: {**source, "path": convert(source["path"])}
                 for name, source in normalize_point_sources(getattr(values, key)).items()}
           for key in ("point_sources", "line_sources")})
