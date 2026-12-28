"""What the placed responses are asked for: whether each can answer it, and what to say of it."""
import numpy as np

from ghost_backend.assembly.fields import (
    _load_grim, is_whole_2d_solution, line_slant_advisories, load_seam_from_grim, one_for_all,
)
from ghost_backend.assembly.line_expansion import line_fade_advisory


def check_placed_responses(*, line_placements, line_records, point_placements, point_records, radar_grid,
                           cancel_check=None) -> 'list[str]':
    """Refuse what can't be computed, complete the placement records, and return the warnings."""

    from GRIM_Backend.assembly.calculation.workflow import (
        _canonical_point_roll,
        _component_signature,
        _line_applicability_metrics,
        _prepared_line_response_physics_sha256,
        _prepared_point_response_physics_sha256,
        _validate_point_requested_support,
        _vehicle_radar_directions,
        line_sampling_advisory,
        point_sampling_advisory,
    )

    frequencies = np.asarray(radar_grid["frequencies_ghz"], dtype=float)
    directions = _vehicle_radar_directions(radar_grid)
    warnings: 'list[str]' = []
    placed: 'dict[str, tuple[str, str]]' = {}
    unilluminated: 'dict[str, list[str]]' = {"point": [], "line": []}
    for kind, placements, records in (("line", line_placements, line_records),
                                      ("point", point_placements, point_records)):
        if len(placements) != len(records):
            raise ValueError(f"Prepared {kind} placement/record counts disagree.")
        identities: 'dict[str, str]' = {}               # of the samples in each response
        line_coefficients, line_payloads, line_slants, line_reads, line_fades = {}, {}, {}, {}, {}
        point_reads: 'dict[str, tuple]' = {}
        stood_up: 'set[str]' = set()
        for placement, record in zip(placements, records):
            if cancel_check is not None and cancel_check():
                raise InterruptedError("Feature placement validation canceled.")
            dataset_id = str(record["dataset_id"])
            if kind == "line":
                if dataset_id not in identities:
                    dataset = str(record["dataset"])
                    payload = line_payloads[dataset_id] = _load_grim(dataset)
                    line_coefficients[dataset_id] = tuple(
                        load_seam_from_grim(dataset, float(frequency), delta_sign=1.0, _grim_payload=payload)
                        for frequency in frequencies)
                    identities[dataset_id] = _prepared_line_response_physics_sha256(line_coefficients[dataset_id])
                metrics = _line_applicability_metrics(
                    placement, directions, requested_frequencies_ghz=frequencies, cancel_check=cancel_check)
                record.update(metrics)
                line_slants[dataset_id] = (
                    max(line_slants.get(dataset_id, (0.0, False))[0],
                        float(metrics["maximum_requested_conical_incidence_deg"])),
                    bool(placement.get("slant_correction", False)),
                )
                line_fades.setdefault(
                    (dataset_id, float(placement.get("grazing_taper_deg", 0.0))), []
                ).append(np.asarray(placement["segment_normals"], float).reshape(-1, 3))
                if metrics["illuminated_requested_look_count"] == 0:
                    unilluminated["line"].append(str(record["line_id"]))
                for coefficient, cut_range in zip(
                        line_coefficients[dataset_id], metrics["required_cut_angle_ranges_deg"]):
                    cut_min, cut_max = cut_range["minimum_deg"], cut_range["maximum_deg"]
                    if cut_min is None:
                        continue
                    support_min, support_max = float(coefficient.phi_deg[0]), float(coefficient.phi_deg[-1])
                    if float(cut_min) < support_min - 1.0e-9 or float(cut_max) > support_max + 1.0e-9:
                        raise ValueError(
                            f"line dataset {dataset_id!r} at "
                            f"{float(coefficient.frequency_ghz):g} GHz covers "
                            f"cut angles [{support_min:g}, {support_max:g}] deg, "
                            f"but installed line {record['line_id']!r} needs "
                            f"[{float(cut_min):.6g}, {float(cut_max):.6g}] deg "
                            "over lit requested looks. Extend the coupon sweep "
                            "or change the requested/installed envelope."
                        )
                    reads = line_reads.setdefault(dataset_id, {})
                    _, low, high = reads.get(coefficient.frequency_ghz, (None, cut_min, cut_max))
                    reads[coefficient.frequency_ghz] = (coefficient, min(low, cut_min), max(high, cut_max))
                signature = _component_signature(
                    kind, identities[dataset_id], placement["perimeter"], placement["segment_normals"])
                instance_id = str(record["line_id"])
            else:
                if dataset_id not in identities:
                    identities[dataset_id] = _prepared_point_response_physics_sha256(placement["pattern"])
                point_support, seen = _validate_point_requested_support(
                    placement, directions, frequencies, dataset_id=dataset_id)
                record.update(point_support)
                if placement.get("stood_up"):
                    stood_up.add(dataset_id)
                if seen is not None:
                    _, low, high = point_reads.get(dataset_id, (None, *seen))
                    point_reads[dataset_id] = (placement["pattern"], min(low, seen[0]), max(high, seen[1]))
                if point_support["illuminated_requested_look_count"] == 0:
                    unilluminated["point"].append(str(record["placement_id"]))
                signature = _component_signature(
                    kind, identities[dataset_id], placement["location"], placement["aperture_normal"],
                    _canonical_point_roll(np.asarray(placement["aperture_normal"], dtype=float),
                                          np.asarray(placement["roll_ref"], dtype=float)))
                instance_id = str(record["placement_id"])
            prior = placed.get(signature)
            if prior is not None:
                raise ValueError(
                    f"Duplicate physical feature component: {kind} "
                    f"{instance_id!r} repeats {prior[0]} {prior[1]!r} with the "
                    "same response, location/path, and orientation."
                )
            placed[signature] = (kind, instance_id)
            record["component_signature"] = signature
            record["dataset_physics_sha256"] = identities[dataset_id]
        warnings.extend(
            f"The response of line {dataset_id!r} is a whole 2-D solution, not a difference, so the line "
            "reads far too strong if it is a gap or seam. Subtract the solution without the gap."
            for dataset_id, payload in line_payloads.items() if is_whole_2d_solution(payload))
        warnings.extend(one_for_all({
            dataset_id: line_slant_advisories(
                line_payloads[dataset_id], dataset_id, frequencies, slant, corrected)
            for dataset_id, (slant, corrected) in line_slants.items()}))
        warnings.extend(filter(None, (
            *(line_fade_advisory(dataset_id, taper, np.concatenate(normals), directions)
              for (dataset_id, taper), normals in line_fades.items()),
            *(line_sampling_advisory(dataset_id, reads.values()) for dataset_id, reads in line_reads.items()),
            *(point_sampling_advisory(pattern, dataset_id, frequencies, elevations, dataset_id in stood_up)
              for dataset_id, (pattern, *elevations) in point_reads.items()))))

    collisions = sorted({str(record["placement_id"]) for record in point_records}
                        & {str(record["line_id"]) for record in line_records})
    if collisions:
        raise ValueError(
            "Point placement_id and line_id values share one Assembly identity "
            f"namespace; rename duplicate ID(s) {collisions}."
        )
    for kind, identifiers in unilluminated.items():
        if identifiers:
            sample = ", ".join(identifiers[:5]) + (", \u2026" if len(identifiers) > 5 else "")
            warnings.append(
                f"{len(identifiers)} {kind} placement{'s are' if len(identifiers) > 1 else ' is'} "
                f"lit at none of the vehicle's looks and add{'' if len(identifiers) > 1 else 's'} "
                f"nothing ({sample}). Check which way {'they face' if len(identifiers) > 1 else 'it faces'}, "
                "and whether the angles include looks from that side."
            )
    return warnings
