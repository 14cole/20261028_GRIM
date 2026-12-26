"""Read-only complex contribution inspection of a sealed Assembly plan."""
from collections import OrderedDict
from pathlib import Path
import numpy as np


def interference_metrics(body, contributions, gains=None):
    """Exact algebra within the coherent, independent-feature Assembly model.

    Removal change includes interference with every remaining component.
    Sensitivities hold geometry, illumination, and occlusion fixed.
    """
    fields = np.asarray(contributions, complex)
    gains = np.ones(len(fields), complex) if gains is None else np.asarray(gains, complex)
    if fields.ndim != 1 or gains.shape != fields.shape or not np.all(np.isfinite(fields)) or not np.all(np.isfinite(gains)) or not np.isfinite(body):
        raise ValueError("Finite complex feature fields and matching gains are required.")
    applied = fields * gains
    total = complex(body) + np.sum(applied)
    rest = total - applied
    cross = 8*np.pi*np.real(np.conj(rest)*applied)
    return dict(total=total, sigma_total=float(4*np.pi*abs(total)**2), applied=applied,
                relative_phase_deg=np.where((abs(rest)>1e-30)&(abs(applied)>1e-30), np.degrees(np.angle(applied*np.conj(rest))), np.nan),
                interference_m2=cross,
                removal_change_m2=4*np.pi*abs(applied)**2+cross,
                gain_derivative_m2=8*np.pi*np.real(np.conj(total)*fields*np.exp(1j*np.angle(gains))),
                phase_derivative_m2_per_deg=8*np.pi*np.real(np.conj(total)*1j*applied)*np.pi/180.)


def _stored_complex_sample(path, frequency, azimuth, elevation, cancel_check=lambda: False,
                           *, return_channels=False):
    """Read the same coherent fields and channel aliases accepted by Assembly."""
    from ghost_backend.assembly.fields import (
        _load_grim_sample,
        _canonical_3d_channel_indices,
        _require_linear_quantity,
        in_assembly_polarization_basis,
    )
    data = in_assembly_polarization_basis(
        _load_grim_sample(path, frequency, azimuth, elevation, cancel_check), "Inspector body")
    _require_linear_quantity(data, "Inspector body", "sigma_3d")
    channels, indices = _canonical_3d_channel_indices(
        data["polarizations"], "Inspector body", cross_pol=False)
    sample = np.asarray(data["_amp"][:, 0, 0, indices], complex)
    sample = sample if azimuth is None else sample[0]
    return (sample, channels) if return_channels else sample


def _in_radar_basis(feature, basis, channels):
    """One part's field, (look, channel), in the channels of the saved result."""
    matrix = np.empty((len(basis), 2, 2), complex)
    matrix[:, 0, 0], matrix[:, 1, 1] = feature["F_vv"], feature["F_hh"]
    matrix[:, 0, 1] = matrix[:, 1, 0] = feature["F_vh"]
    radar = np.einsum("nai,nab,nbj->nij", basis, matrix, basis)
    places = {"VV": (0, 0), "HH": (1, 1), "VH": (0, 1), "HV": (1, 0)}
    return np.stack([radar[(slice(None), *places[channel])] for channel in channels], axis=-1)


def part_cut(plan, frequency, elevation, cancel_check=lambda: False):
    """Field of the body and of each part at every azimuth of one stored cut.

    A part is one wing, one gap around the body, one piece solved in 3-D, or all placements
    that share a response. Returns
    ``azimuths_deg``, the ``channels``, ``body`` and ``parts``, a list of
    ``(kind, name, field)``. The fields are complex (azimuth, channel) arrays, and
    the body and parts add up to the saved vehicle. The files behind the plan are
    read again and not hashed, so compare the sum with the saved result.
    """
    from ghost_backend.assembly.expand_wing_sections import _CancelFlag
    from ghost_backend.assembly.fields import (
        _prepared_line_placements_at_frequency, radar_frame_basis, sum_features,
    )
    from ghost_backend.assembly.pieces import bind_pieces
    from ghost_backend.assembly.ring_gaps import bind_rings
    from ghost_backend.assembly.wings import bind_wings

    grid = plan.radar_grid
    azimuths = np.asarray(grid["azimuths_deg"], float)
    stored, channels = _stored_complex_sample(
        plan.base_path, frequency, None, elevation, cancel_check, return_channels=True)
    with np.load(plan.base_path, allow_pickle=False) as base:
        base_azimuths = np.asarray(base["azimuths"], float)
    rows = np.searchsorted(base_azimuths, azimuths - 1e-10)
    if np.any(rows >= len(base_azimuths)) or np.any(np.abs(base_azimuths[rows] - azimuths) > 1e-10):
        raise ValueError("The body file no longer holds the azimuths of this result.")
    directions, basis = radar_frame_basis(
        azimuths, [elevation], grid["axis_az_deg"], grid["axis_el_deg"], grid.get("roll_deg", 0.0))
    parts, frames = [], {}
    # Bound to the whole grid, as the build is, then evaluated on this cut.
    for name, expansion, _warnings in bind_wings(
            plan.request, grid, abort_event=_CancelFlag([cancel_check])):
        expansion.directions = directions
        parts.append(("wing", name, expansion.field(
            float(frequency), occluder=plan.occluder, cancel_check=cancel_check)))
    cut = {**grid, "frequencies_ghz": [float(frequency)], "azimuths_deg": azimuths, "elevations_deg": [elevation]}
    for kind, bind in (("ring", bind_rings), ("piece", bind_pieces)):
        parts.extend((kind, part.name, part.field(float(frequency))) for part in bind(plan.request, cut))
    for kind, placements, records, identifier in (
            ("point", plan.point_placements, plan.point_records, "placement_id"),
            ("line", plan.line_placements, plan.line_records, "line_id")):
        dataset = {str(record[identifier]): str(record["dataset_id"]) for record in records}
        groups = OrderedDict()
        for placement in placements:
            groups.setdefault(dataset[str(placement[identifier])], []).append(placement)
        for name, group in groups.items():
            lines = (_prepared_line_placements_at_frequency(group, float(frequency), {})
                     if kind == "line" else ())
            parts.append((kind, name, sum_features(
                None, lines, directions, float(frequency), normal_fn=plan.surface_normal_fn,
                points=group if kind == "point" else (), occluder=plan.occluder,
                retain_feature_amplitudes=False, cancel_check=cancel_check,
                _line_frame_cache=frames)["feature_amp_total"]))
    return dict(azimuths_deg=azimuths, channels=channels, body=stored[rows],
                parts=[(kind, name, _in_radar_basis(field, basis, channels))
                       for kind, name, field in parts])


class ContributionInspector:
    """Bounded LRU of evaluated samples; toggles reuse their complex fields."""
    def __init__(self, max_bytes=16*1024**2):
        self.max_bytes = int(max_bytes)
        self.cache = OrderedDict()
        self.bytes = 0

    def evaluate(self, plan, frequency, azimuth, elevation, cancel_check=lambda: False):
        from ghost_backend.assembly.workflow import feature_assembly_plan_sha256
        from ghost_backend.execution.provenance import sha256_file
        from ghost_backend.assembly.fields import (
            sum_features,
            _prepared_line_placements_at_frequency,
            radar_frame_basis,
        )
        from ghost_backend.assembly.expand_wing_sections import _CancelFlag
        from ghost_backend.assembly.pieces import bind_pieces
        from ghost_backend.assembly.ring_gaps import bind_rings
        from ghost_backend.assembly.wings import bind_wings
        if not plan.prepared_plan_sha256 or feature_assembly_plan_sha256(plan) != plan.prepared_plan_sha256:
            raise ValueError("Assembly changed; validate it again before inspecting.")
        for source, expected in plan.prepared_source_sha256.items():
            if cancel_check():
                raise InterruptedError("Inspection canceled.")
            if sha256_file(source) != expected:
                raise ValueError(f"Assembly source changed: {Path(source).name}. Validate again.")
        if any(Path(path).exists() for path in plan.prepared_absent_paths):
            raise ValueError("A feature manifest appeared after validation; validate again.")
        key = (plan.prepared_plan_sha256, float(frequency), float(azimuth), float(elevation))
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key][0]
        count = len(plan.line_placements)+len(plan.point_placements)
        if count > 20000:
            raise ValueError("Inspector supports up to 20,000 enabled feature instances per sample.")
        grid = plan.radar_grid
        for field, value in (("frequencies_ghz", frequency), ("azimuths_deg", azimuth), ("elevations_deg", elevation)):
            if not np.any(np.isclose(np.asarray(grid[field], float), value, atol=1e-10, rtol=0)):
                raise ValueError("Requested inspector sample lies outside the validated Assembly grid.")
        body, channels = _stored_complex_sample(
            plan.base_path, frequency, azimuth, elevation, cancel_check, return_channels=True)
        directions, basis = radar_frame_basis([azimuth], [elevation], grid["axis_az_deg"], grid["axis_el_deg"], grid.get("roll_deg", 0.))
        placements = _prepared_line_placements_at_frequency(plan.line_placements, frequency, {})
        result = sum_features(None, placements, directions, frequency,
                              normal_fn=plan.surface_normal_fn, points=plan.point_placements,
                              occluder=plan.occluder, cancel_check=cancel_check,
                              retain_feature_amplitudes=True)
        amplitudes, wing_labels = list(result["feature_amps"]), []
        # Bound to the whole grid, as the build is, then evaluated at one look.
        for name, expansion, _warnings in bind_wings(
                plan.request, grid, abort_event=_CancelFlag([cancel_check])):
            expansion.directions = directions
            amplitudes.append(expansion.field(
                float(frequency), occluder=plan.occluder, cancel_check=cancel_check))
            wing_labels.append("Wing " + name)
        look = {**grid, "frequencies_ghz": [float(frequency)], "azimuths_deg": [azimuth],
                "elevations_deg": [elevation]}
        for word, bind in (("Gap ", bind_rings), ("Part ", bind_pieces)):
            for part in bind(plan.request, look):
                amplitudes.append(part.field(float(frequency)))
                wing_labels.append(word + part.name)
        fields = [_in_radar_basis(feature, basis, channels)[0] for feature in amplitudes]
        labels = (["Line "+str(item.get("line_id", i+1)) for i,item in enumerate(plan.line_placements)] +
                  ["Point "+str(item.get("placement_id", i+1)) for i,item in enumerate(plan.point_placements)] +
                  wing_labels)
        output = dict(body=body, fields=np.asarray(fields, complex).reshape(-1, len(channels)),
                      polarizations=channels, labels=labels, key=key)
        for source, expected in plan.prepared_source_sha256.items():
            if cancel_check():
                raise InterruptedError("Inspection canceled.")
            if sha256_file(source) != expected:
                raise ValueError("An Assembly source changed during inspection; validate again.")
        output["body"].setflags(write=False)
        output["fields"].setflags(write=False)
        size = body.nbytes + output["fields"].nbytes + sum(len(label)*4+128 for label in labels)
        while self.cache and (self.bytes+size > self.max_bytes or len(self.cache)>=8):
            _, (_, used) = self.cache.popitem(last=False)
            self.bytes -= used
        if size <= self.max_bytes:
            self.cache[key] = (output, size)
            self.bytes += size
        return output
