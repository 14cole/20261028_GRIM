"""Wings and fins of a feature assembly.

A wing is a mapping in ``FeatureAssemblyRequest.wings``:

    name                    unique name
    sections                ``{"geometry", "root", "tip", "normal"}`` stations
    geometry_units          units inside the .geo files
    enabled                 optional, default True
    mirror                  optional, also place the x -> -x image
    section_angle_step_deg  optional, automatic when missing
    oblique                 optional, reduced-frequency correction (PEC only)
    corners                 optional wing-root double-bounce estimates

Coordinates use the request's ``coordinate_units`` and the CAD frame. The
sections are solved and expanded exactly as in
:mod:`ghost_backend.assembly.expand_wing_sections`, whose model limits apply.
"""
from collections import OrderedDict
import hashlib
import json

from ghost_backend.assembly.expand_wing_sections import SectionExpansion
from ghost_backend.geometry.io import material_sidecar_paths


class _SolvedSections(OrderedDict):
    """Recent 2-D section solves, so an unchanged wing is not solved again."""

    limit = 4096

    def __setitem__(self, key, value):
        super().__setitem__(key, value)
        while len(self) > self.limit:
            self.popitem(last=False)


_SOLVED = _SolvedSections()


def active_wings(request):
    return [wing for wing in request.wings if wing.get("enabled", True)]


def expand_wing(wing, *, coordinate_units, base_dir=None, abort_event=None):
    """The checked :class:`SectionExpansion` of one wing record."""

    name = str(wing.get("name", "")).strip()
    if not name:
        raise ValueError("Every wing needs a name.")
    try:
        return SectionExpansion(
            wing["sections"], coordinate_units=coordinate_units,
            geometry_units=wing["geometry_units"], mirror=bool(wing.get("mirror", False)),
            corners=wing.get("corners", ()),
            section_angle_step_deg=wing.get("section_angle_step_deg"),
            oblique=bool(wing.get("oblique", False)), base_dir=base_dir,
            section_solver_kwargs=(
                None if abort_event is None else {"abort_event": abort_event}),
            solved=_SOLVED,
        )
    except KeyError as exc:
        raise ValueError(f"Wing {name!r} is missing {exc.args[0]!r}.") from exc
    except (FileNotFoundError, ValueError) as exc:
        raise ValueError(f"Wing {name!r}: {exc}") from exc


def bind_wings(request, grid, *, abort_event=None):
    """(name, expansion, warnings) of every enabled wing on one radar grid."""

    from ghost_backend.assembly.fields import radar_frame_basis

    wings = active_wings(request)
    names = [str(wing.get("name", "")).strip() for wing in wings]
    repeated = sorted({name for name in names if names.count(name) > 1})
    if repeated:
        raise ValueError("Wing names must be unique: " + ", ".join(repeated) + ".")
    if not wings:
        return []
    directions, _basis = radar_frame_basis(
        grid["azimuths_deg"], grid["elevations_deg"], grid["axis_az_deg"],
        grid["axis_el_deg"], grid.get("roll_deg", 0.0))
    frequencies = [float(value) for value in grid["frequencies_ghz"]]
    bound = []
    for name, wing in zip(names, wings):
        expansion = expand_wing(
            wing, coordinate_units=request.coordinate_units,
            base_dir=request.base_dir, abort_event=abort_event)
        warnings = [f"Wing {name!r}: {text}"
                    for text in (*expansion.on_grid(frequencies, directions),
                                 *expansion.corner_warnings(max(frequencies)))]
        if expansion.oblique_solves_limited(max(frequencies)):
            warnings.append(
                f"Wing {name!r}: the slanted-look correction needs more 2-D solves at "
                f"{max(frequencies):g} GHz than its limit of {expansion.max_solves}, so "
                "it is spaced more coarsely than the section size needs.")
        bound.append((name, expansion, warnings))
    return bound


def wing_record(name, wing, expansion):
    """Provenance of one wing, with a signature that identifies the same metal."""

    from ghost_backend.assembly.fields import geometry_input_fingerprint

    def rounded(values):
        return [[round(float(v), 9) + 0.0 for v in row] for row in values]

    geometry = {path: geometry_input_fingerprint(path, expansion.geometry_units)
                for path in dict.fromkeys(station[1] for station in expansion.stations)}
    signature = hashlib.sha256(json.dumps(sorted(
        [geometry[path], rounded(segment), rounded(normals)]
        for _label, path, segment, normals in expansion.stations
    )).encode("utf-8")).hexdigest()
    return {
        "schema": "ghost.assembly.wing.v1",
        "wing": name,
        "component_signature": signature,
        "stations": list(expansion.descriptions),
        "section_geometry_sha256": geometry,
        "mirror": bool(wing.get("mirror", False)),
        "section_angle_step_deg": "automatic" if expansion.step_deg is None else expansion.step_deg,
        "oblique_correction": expansion.oblique,
        "corner_estimate_count": len(expansion.corners),
        "phase_mapping_deg": dict(zip(("TM", "TE"), expansion.psi_deg)),
        "model_scope": "single bounce; no end, junction or mutual coupling",
    }


def wing_mesh_warnings(name, expansion, occluder, *, shadow, cancel_check=None):
    """What to check when the body mesh already holds a wing, or hides much of it."""

    in_mesh = expansion.in_mesh(occluder, cancel_check)
    found = []
    if in_mesh.contained.any():
        found.append(
            f"Wing {name!r} is already in the body mesh. "
            + ("Its own surface there does not hide it. " if shadow else "")
            + "If the body response was also solved with this wing on, the wing counts "
            "twice: uncheck Use on the wing.")
        if shadow and in_mesh.still_covered(cancel_check):
            found.append(
                f"The body mesh's wing is larger than wing {name!r} or sits elsewhere, and "
                "still hides part of it. Check the wing's root, tip and section, or use a "
                "body mesh without the wing.")
    if shadow and in_mesh.buried_share >= 0.25:
        found.append(
            f"{in_mesh.buried_share:.0%} of wing {name!r} lies inside the body and adds "
            "nothing. That is right where the wing runs into the body. Otherwise check its "
            "root and tip.")
    return found


def wing_source_files(expansion):
    """Section files and the material tables they name."""

    paths = dict.fromkeys(station[1] for station in expansion.stations)
    for geometry in list(paths):
        paths.update(dict.fromkeys(material_sidecar_paths(geometry)))
    return list(paths)
