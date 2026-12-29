"""Parts solved in 3-D where they are on the vehicle, such as an inlet.

A piece is a mapping in ``FeatureAssemblyRequest.pieces``:

    name      unique name
    response  what it adds: the response with it less the one without it
    enabled   optional, default True

Its solver measured the field from the vehicle's origin, so a piece needs no position.
It is read as the body's own file is: at the looks of the body, without interpolation. A piece
that says how its azimuths lie on the mesh is turned to fit the body, see ``body_axes``.
"""
import json

import numpy as np


_SAME_LOOK_DEG = 1.0e-5
_SAME_FREQUENCY = 1.0e-9        # share of the frequency
# Correlation with the body's field from which a piece may hold the body itself: of a file that
# does not say that it is a difference, and of one that does. An inlet alone has about 0.1, and
# a short piece of the body with the inlet in it 0.45.
_ALIKE = {False: 0.4, True: 0.7}
_CROSS_POL_APART = 1.0e-3       # share of the strongest field
_ONE_LOOK_APART = 0.01          # the same, between two solutions of one look


def strongest(samples):
    """The largest magnitude at each frequency. Samples are (azimuth, elevation, frequency, channel).

    What fields are compared with: at another frequency they may be a thousand times as strong.
    """

    return np.abs(samples).max(axis=(0, 1, 3))


def active_pieces(request):
    return [piece for piece in request.pieces if piece.get("enabled", True)]


def is_difference(payload):
    """Whether the file says that it is one response less another, or the parts of a vehicle."""

    return ('"coherent-subtract"' in str(payload.get("coherent_sample_qa_json", ""))
            or str(payload.get("assembly_response_role", "")) == "features_only_delta")


def _nearest(stored, wanted, limit):
    """Where each wanted value is stored, and which of them are not."""

    order = np.argsort(stored)
    ranked = stored[order]
    after = np.clip(np.searchsorted(ranked, wanted), 0, len(ranked) - 1)
    before = np.maximum(after - 1, 0)
    place = np.where(np.abs(ranked[after] - wanted) <= np.abs(ranked[before] - wanted), after, before)
    return order[place], np.abs(ranked[place] - wanted) > limit


def cross_pol_note(file, compared, record_note):
    """What to say of a file whose VH and HV differ, of which the average is used, or nothing.

    ``compared`` holds VH, HV and the strongest field at each frequency.
    """

    differ = [(vh, hv) for vh, hv, limit in compared if np.abs(vh - hv).max() > _CROSS_POL_APART * limit]
    if not differ:
        return None
    if any(np.linalg.norm(vh + hv) < 0.7 * np.linalg.norm(vh - hv) for vh, hv in differ):
        return (f"VH and HV have opposite signs in {file}, so its cross-pol mostly cancels. Save it with the same sign "
                "for both.")
    return record_note(f"VH and HV differ in {file}, though a radar at one place sees both alike. Their average is used.")


class Piece:
    """What one part adds at every look of a radar grid."""

    def __init__(self, name, response):
        from GRIM_Backend.assembly.calculation.body_axes import (
            counts_as_phi, from_theta_phi_table, recorded_azimuth,
        )
        from ghost_backend.assembly.fields import (
            _LEGACY_BASE_ASSUMPTIONS_KEY, _canonical_3d_channel_indices, _load_grim,
            _validate_declared_coherent_base, assembly_response_physics_sha256,
            load_body_requested_radar_grid, phase_center_move, validate_assembly_base_grid_metadata,
        )

        self.name, self.path = name, str(response)
        self.file = self.path.replace("\\", "/").rsplit("/", 1)[-1]
        payload = _load_grim(self.path)
        try:
            quantity = json.loads(str(payload.get("units", ""))).get("rcs_linear_quantity")
        except (AttributeError, ValueError):
            quantity = None
        if quantity == "sigma_2d":
            raise ValueError(f"Part {name!r}: {self.file} is a 2-D response. Add it as a gap or a line.")
        if "cavity frame" in str(payload.get("phase_reference", "")):
            raise ValueError(f"Part {name!r}: {self.file} is for a part that is placed at points. "
                             "Choose the CSV of its points too.")
        self.moved_m = phase_center_move(payload, self.file)[1]
        field = _validate_declared_coherent_base(payload, self.file)
        self.unsaid = field[_LEGACY_BASE_ASSUMPTIONS_KEY]
        self.channels, places = _canonical_3d_channel_indices(field["polarizations"], self.file, cross_pol=False)
        self._samples = np.asarray(field["_amp"], complex)[..., places]
        # Of the stored samples; what the file leaves unsaid is filled in.
        self.signature = assembly_response_physics_sha256({**field, "_amp": payload["_amp"]}, self.file)
        self.is_difference = is_difference(payload)
        self._axes = [np.asarray(payload[key], float) for key in ("azimuths", "elevations", "frequencies")]
        first, last = self._axes[0][[0, -1]]
        if abs(last - first - 360.0) <= _SAME_LOOK_DEG and np.any(
                strongest(self._samples[:1] - self._samples[-1:]) > _ONE_LOOK_APART * strongest(self._samples)):
            raise ValueError(f"Part {name!r}: {self.file} holds different fields at azimuths {first:g} and {last:g} deg, "
                             "which are the same look.")
        # The file may say how the vehicle lies in its azimuths. Else SENTRi's count from the
        # mesh's +x, and any other's as the body's.
        own = load_body_requested_radar_grid(self.path)
        if own is None:
            try:
                validate_assembly_base_grid_metadata(payload, {
                    "azimuths_deg": self._axes[0], "elevations_deg": self._axes[1],
                    "frequencies_ghz": self._axes[2], "axis_az_deg": 0.0, "axis_el_deg": 0.0}, self.file)
            except ValueError as exc:
                raise ValueError(f"Part {name!r}: " + str(exc).replace("the base ", "it ")) from exc
        self.attitude = None if own is None else {
            key: float(own.get(key, 0.0)) for key in ("axis_az_deg", "axis_el_deg", "roll_deg")}
        if own is None and (azimuth := recorded_azimuth(payload)) is not None:
            self.attitude = {"axis_az_deg": azimuth}
        self.from_theta_phi = from_theta_phi_table(payload)
        self.counts_as_phi = self.attitude is None and counts_as_phi(payload)
        self.used_attitude, self.turned_deg = self.attitude or {}, 0.0

    def on_grid(self, grid, *, body_counts_as_phi=False):
        """Look from a radar grid, every look of which must be in the file.

        ``body_counts_as_phi`` says that the body came from a theta/phi table too. Then both were
        solved on the same model, whether that was turned from the mesh or not.
        """

        from GRIM_Backend.assembly.calculation.body_axes import MESH_AXES_AZIMUTH_DEG
        from ghost_backend.assembly.fields import radar_frame_basis, same_body_angle

        attitude = self.attitude or {}
        if self.counts_as_phi and not body_counts_as_phi:
            attitude = {"axis_az_deg": MESH_AXES_AZIMUTH_DEG}
        self.used_attitude = attitude
        for key, what in (("axis_el_deg", "pitch"), ("roll_deg", "roll")):
            if key in attitude and not same_body_angle(key, attitude[key], float(grid.get(key, 0.0))):
                raise ValueError(f"Part {self.name!r}: {self.file} has the vehicle at another {what} than the body's "
                                 "response. Solve both with the same one.")
        turn = attitude.get("axis_az_deg", grid["axis_az_deg"]) - grid["axis_az_deg"]
        self.turned_deg = (turn + 180.0) % 360.0 - 180.0
        azimuths, elevations, frequencies = self._axes
        self._body_azimuth, self._body_counts_as_phi = float(grid["axis_az_deg"]), body_counts_as_phi
        self._directions, self._basis = radar_frame_basis(
            grid["azimuths_deg"], grid["elevations_deg"], grid["axis_az_deg"],
            grid["axis_el_deg"], grid.get("roll_deg", 0.0))
        rows, gone = _nearest(np.concatenate([np.mod(azimuths, 360.0) + full for full in (-360.0, 0.0, 360.0)]),
                              np.mod(np.asarray(grid["azimuths_deg"], float) + turn, 360.0), _SAME_LOOK_DEG)
        self._missing(gone, grid["azimuths_deg"], "azimuths", "deg")
        columns, gone = _nearest(elevations, np.asarray(grid["elevations_deg"], float), _SAME_LOOK_DEG)
        self._missing(gone, grid["elevations_deg"], "elevations", "deg")
        self._looks = np.ix_(rows % len(azimuths), columns)
        wanted = np.asarray(grid["frequencies_ghz"], float)
        self._frequencies = wanted
        self._layers, gone = _nearest(frequencies, wanted, _SAME_FREQUENCY * wanted)
        self._missing(gone, wanted, "frequencies", "GHz")

    def _missing(self, gone, wanted, what, unit):
        if np.any(gone):
            missing = np.asarray(wanted, float)[gone]
            raise ValueError(
                f"Part {self.name!r}: {self.file} does not hold {len(missing):,} of the body's {what}, such as "
                f"{missing[0]:.10g} {unit}. Solve it at the body's frequencies and angles, or enter only those "
                "that both have under Checks and options.")

    @property
    def directions(self):
        return self._directions

    def samples(self, frequency_ghz):
        """The stored field at every look, (look, channel) in the order of ``channels``."""

        layer = self._layers[int(np.argmin(np.abs(self._frequencies - float(frequency_ghz))))]
        return self._samples[:, :, layer][self._looks].reshape(-1, len(self.channels))

    def field(self, frequency_ghz):
        """What the piece adds, at ``directions`` and in the vehicle's own polarizations.

        The solver already hid it behind the skin around it.
        """

        held = dict(zip(self.channels, self.samples(frequency_ghz).T))
        radar = np.zeros((len(self._basis), 2, 2), complex)
        radar[:, 0, 0], radar[:, 1, 1] = held["VV"], held["HH"]
        if "VH" in held:        # one look out and back is the same both ways
            radar[:, 0, 1] = radar[:, 1, 0] = (held["VH"] + held.get("HV", held["VH"])) / 2.0
        own = np.einsum("nia,nab,njb->nij", self._basis, radar, self._basis)
        return {"F_vv": own[:, 0, 0], "F_hh": own[:, 1, 1], "F_vh": own[:, 0, 1]}

    def advisories(self, body_samples, body_channels, record_note, *, body_known):
        """What to check. ``body_samples`` gives the body's field at a frequency, (look, channel),
        and ``body_known`` says that the body's file records how its azimuths lie on the mesh."""

        from GRIM_Backend.assembly.calculation.body_axes import turn_from_mesh

        found = []
        apart = turn_from_mesh(self._body_azimuth)
        if not self.used_attitude:
            if body_known and self.from_theta_phi and not self.counts_as_phi and abs(apart) > 1.0:
                found.append(
                    f"{self.file} came from a theta/phi table such as SENTRi's, where azimuth 0 is the mesh's +x "
                    f"axis. In the body's response +x is at {apart:g} deg. If the azimuths of {self.file} were not "
                    f"shifted since, {self.name} is out of place: shift them by {apart:g} deg in Plotting.")
            elif (body_known or self._body_counts_as_phi) and not (self.counts_as_phi and abs(apart) <= 1.0):
                found.append(record_note(f"{self.file} does not say how it lies on the mesh, so it is taken to count "
                                         "azimuth as the body's response does."))
        if self.turned_deg:
            reason = ("is taken to have the same axes as the mesh, and the body's response has others"
                      if self.counts_as_phi else "counts azimuth from another direction than the body's response")
            found.append(record_note(f"{self.file} {reason}, so it was turned by {-self.turned_deg:g} deg to fit."))
        if "VH" in body_channels and "VH" not in self.channels:
            found.append(record_note(f"{self.file} holds VV and HH only, so {self.name} adds no cross-pol."))
        both = [self.channels.index(channel) for channel in ("VV", "HH")]
        theirs = [body_channels.index(channel) for channel in ("VV", "HH")]
        shared = own = body = 0.0
        compared = []
        for frequency in self._frequencies:
            mine = self.samples(frequency)
            if {"VH", "HV"} <= set(self.channels):
                crossed = [mine[:, self.channels.index(channel)] for channel in ("VH", "HV")]
                compared.append((*crossed, np.abs(mine).max()))
            mine, other = mine[:, both], body_samples(frequency)[:, theirs]
            shared += np.vdot(other, mine)
            own, body = own + np.vdot(mine, mine).real, body + np.vdot(other, other).real
        if note := cross_pol_note(self.file, compared, record_note):
            found.append(note)
        if not own:
            found.append(f"{self.file} holds no field at these frequencies and angles, so {self.name} adds nothing.")
        elif abs(shared) > _ALIKE[self.is_difference] * np.sqrt(own * body) and 0.25 < own / body < 4.0:
            found.append(
                f"{self.file} looks much like the body's own response, so the body may count twice. Use the "
                f"response with {self.name} less the one without it.")
        elif not self.is_difference:
            found.append(record_note(
                f"{self.file} does not say that it is a difference of two responses. It is added as it is, so "
                f"it must hold only what {self.name} adds."))
        return found


def grid_of_body(path, frequencies_ghz=None, azimuths_deg=None, elevations_deg=None, *, nose_azimuth_deg=None):
    """The radar grid that a build with this body response uses, without reading its samples."""

    from GRIM_Backend.assembly.calculation.body_axes import MESH_AXES_AZIMUTH_DEG, recorded_azimuth
    from GRIM_Backend.geometry.frames import AXIS_EL_DEG, ROLL_DEG
    from ghost_backend.assembly.fields import load_body_requested_radar_grid

    grid = load_body_requested_radar_grid(str(path))
    if grid is None:
        with np.load(str(path), allow_pickle=False) as archive:
            payload = {key: archive[key] for key in archive.files if not key.startswith("rcs")}
        for axis in ("azimuths", "elevations", "frequencies"):
            if axis not in payload:
                raise ValueError(f"{path}: missing GRIM axis {axis!r}.")
        azimuth = nose_azimuth_deg if nose_azimuth_deg is not None else recorded_azimuth(payload)
        grid = {"frequencies_ghz": payload["frequencies"], "azimuths_deg": payload["azimuths"],
                "elevations_deg": payload["elevations"], "axis_el_deg": AXIS_EL_DEG, "roll_deg": ROLL_DEG,
                "axis_az_deg": MESH_AXES_AZIMUTH_DEG if azimuth is None else azimuth}
    entered = {"frequencies_ghz": frequencies_ghz, "azimuths_deg": azimuths_deg, "elevations_deg": elevations_deg}
    return {**grid, **{key: axis for key, axis in entered.items() if axis is not None}}


def open_piece(piece, *, base_dir=None):
    """The checked :class:`Piece` of one record."""

    from GRIM_Backend.assembly.calculation.workflow import resolve_path

    name = str(piece.get("name", "")).strip()
    if not name:
        raise ValueError("Every 3-D part needs a name.")
    if not str(piece.get("response") or "").strip():
        raise ValueError(f"Part {name!r}: choose its response.")
    path = resolve_path(piece["response"], base_dir=base_dir)
    if not path.is_file():
        raise FileNotFoundError(f"Part {name!r}: its response was not found: {path}")
    return Piece(name, path)


def bind_pieces(request, grid):
    """Every piece in use, checked against one radar grid."""

    from GRIM_Backend.assembly.calculation.body_axes import file_counts_as_phi
    from GRIM_Backend.assembly.calculation.workflow import resolve_path

    pieces = active_pieces(request)
    names = [str(piece.get("name", "")).strip() for piece in pieces]
    repeated = sorted({name for name in names if names.count(name) > 1})
    if repeated:
        raise ValueError("The names of 3-D parts must be unique: " + ", ".join(repeated) + ".")
    bound = [open_piece(piece, base_dir=request.base_dir) for piece in pieces]
    as_phi = bool(bound) and file_counts_as_phi(resolve_path(request.base_grim, base_dir=request.base_dir))
    seen = {}
    for piece in bound:
        if piece.signature in seen:
            raise ValueError(f"Parts {seen[piece.signature]!r} and {piece.name!r} hold the same response, so it "
                             "would count twice. Remove one of them.")
        seen[piece.signature] = piece.name
        piece.on_grid(grid, body_counts_as_phi=as_phi)
    return bound


def piece_record(piece, digests):
    """Provenance of one piece, with a signature that identifies the same field."""

    return {
        "schema": "ghost.assembly.solved-piece.v1",
        "part": piece.name,
        "component_signature": piece.signature,
        "response": {"path": piece.path, "sha256": digests[piece.path]},
        "azimuths_turned_deg": piece.turned_deg,
        "stated_as_difference": piece.is_difference,
        "model_scope": "as solved; not hidden by wings or fins, no coupling to them",
    }
