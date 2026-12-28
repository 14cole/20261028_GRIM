"""How the azimuths of a 3-D response file lie on the surface mesh.

The key number is the azimuth at which the file sees the mesh's +y axis, ``axis_az_deg`` of a
radar grid. A file that shares the axes of the mesh counts azimuth from +x, as SENTRi's phi and
the PO solver do, and sees +y at 90 degrees. That holds whichever way the vehicle points.
A model that was turned before it was solved, counterclockwise seen from above, sees +y at
90 degrees plus its turn. GHOST's round bodies see it at 0.
"""
import json
import re

import numpy as np


MESH_AXES_AZIMUTH_DEG = 90.0

# Of the files that GHOST writes, which keep it through a crop, an offset or a sum in Plotting.
_WRITTEN_ATTITUDE = re.compile(r"axis_az=(\S+) axis_el=(\S+) roll=(\S+)")


def turn_from_mesh(axis_az_deg):
    """How far a file is turned from the mesh, from -180 up to 180 degrees."""

    turn = (float(axis_az_deg) - MESH_AXES_AZIMUTH_DEG) % 360.0
    return turn - 360.0 if turn > 180.0 else turn


def _azimuths_are_as_written(payload):
    """Whether nothing has moved the azimuths since: Plotting takes this entry out if it does."""

    from ghost_backend.assembly.fields import ASSEMBLY_RADAR_ANGULAR_CONTRACT

    return str(payload.get("assembly_angular_coordinate_contract")) == ASSEMBLY_RADAR_ANGULAR_CONTRACT


def _last_build(payload):
    """What the last build wrote into a vehicle file, unless the azimuths were moved since."""

    if not _azimuths_are_as_written(payload):
        return {}
    try:
        records = json.loads(str(np.asarray(payload["feature_provenance_json"]).item()))
        last = records[-1] if isinstance(records, list) else records
    except (IndexError, KeyError, TypeError, ValueError):
        return {}
    return last if isinstance(last, dict) else {}


def _assumed(build):
    return (build.get("details") or {}).get("nose_azimuth_source") == "assumed"


def attitudes_of_parts(records):
    """The azimuths of +y with which a vehicle file was built, but for one that was only assumed
    while nothing was placed by it."""

    found = []
    for record in records:
        try:
            details = record.get("details") or {}
            if _assumed(record) and not any((record.get("compact_feature_count"), record.get("line_feature_count"),
                                             details.get("rings"), details.get("pieces"))):
                continue
            found.append(float(record["vehicle_attitude_deg"]["axis_az_deg"]))
        except (AttributeError, KeyError, TypeError, ValueError):
            continue
    return found


def rests_on_an_assumption(payload):
    """Whether the last build took the azimuths of a vehicle to lie as they do because nothing said so,
    not even that they are the phi of a table."""

    build = _last_build(payload)
    return _assumed(build) and not build["details"].get("body_counts_as_phi")


def recorded_azimuth(payload, *, parts=True):
    """The azimuth of the mesh's +y axis as far as the file itself says so, else None.

    The PO solver records it, a finished vehicle has it with its parts, and GHOST writes it into
    the history. What moves the azimuths leaves these entries stale, and then they don't count.
    The last build of a vehicle read or was told the others, so it has the last word. If it only
    assumed it and placed nothing by that, the file says nothing. Neither does a file that says
    two different things. ``parts=False`` leaves out the builds and the history, as saved vehicles
    before version 13 did.
    """
    from GRIM_Backend.po.calculation.mesh_estimate import nose_azimuth_of
    from ghost_backend.assembly.fields import recorded_line_expansion_attitude, same_body_angle

    build = _last_build(payload) if parts else {}
    if "vehicle_attitude_deg" in build:
        return next(iter(attitudes_of_parts([build])), None)
    said = []
    if (solved := nose_azimuth_of(payload)) is not None:
        said.append(float(solved))
    if (expansion := recorded_line_expansion_attitude(payload)) is not None:
        said.append(float(expansion[0]["axis_az_deg"]))
    if parts and _azimuths_are_as_written(payload):
        for azimuth, *others in _WRITTEN_ATTITUDE.findall(str(payload.get("history", ""))):
            try:
                if not any(float(value) for value in others):
                    said.append(float(azimuth))
            except ValueError:
                continue
    if not said or any(not same_body_angle("axis_az_deg", said[0], other) for other in said[1:]):
        return None
    return said[0]


def recorded_azimuth_of_file(path, *, parts=True):
    """:func:`recorded_azimuth` of a saved file, without reading its samples."""

    from ghost_backend.assembly.fields import load_body_requested_radar_grid

    grid = load_body_requested_radar_grid(str(path))
    if grid is not None:
        return float(grid["axis_az_deg"])
    with np.load(str(path), allow_pickle=False) as archive:
        return recorded_azimuth({key: archive[key] for key in archive.files if not key.startswith("rcs")}, parts=parts)


# What GHOST writes when it adds parts to a body.
_WITH_PARTS = re.compile(r"\bplaced (?:coherent )?features?\b")


def lies_on_its_side(payload):
    """Whether the file says that GHOST's round-body solver wrote it, with the axis level toward azimuth 0.

    GHOST's own page always solves so. A vehicle that was built on such a body has its azimuths too,
    but its parts don't go around the axis.
    """

    from ghost_backend.assembly.fields import same_body_angle

    history = str(payload.get("history", ""))
    if ("feature_sum radar-frame" not in history or _WITH_PARTS.search(history)
            or "feature_provenance_json" in payload):
        return False
    azimuth = recorded_azimuth(payload)
    return azimuth is not None and same_body_angle("axis_az_deg", azimuth, 0.0)


def file_lies_on_its_side(path):
    """:func:`lies_on_its_side` of a saved file, without reading its samples."""

    with np.load(str(path), allow_pickle=False) as archive:
        return lies_on_its_side({key: archive[key] for key in archive.files if not key.startswith("rcs")})


def from_theta_phi_table(payload):
    """Whether the response was read from a table over theta and phi, such as SENTRi's."""

    source = str(payload.get("source_format", "")).casefold()
    return ("sentri" in source or "theta/phi" in source
            or "phi" in str(payload.get("sentri_coordinate_mapping", "")).casefold())


def counts_as_phi(payload):
    """Whether the azimuths are still the phi of such a table, so counted from the solver's +x.

    A finished vehicle has the azimuths of its body, and the build wrote down whether those are.
    """

    if not _azimuths_are_as_written(payload):
        return False
    written = (_last_build(payload).get("details") or {}).get("body_counts_as_phi")
    return from_theta_phi_table(payload) if written is None else bool(written)


def file_counts_as_phi(path):
    """:func:`counts_as_phi` of a saved file, without reading its samples."""

    with np.load(str(path), allow_pickle=False) as archive:
        return counts_as_phi({key: archive[key] for key in archive.files if not key.startswith("rcs")})
