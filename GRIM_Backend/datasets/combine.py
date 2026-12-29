"""Grid joins, stitching, overlap, and multi-dataset dispatch."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
import json

import numpy as np

from GRIM_Backend.datasets.result_storage import (
    allocate_result, copy_result, select_result, resident_result_bytes, result_storage_mode,
)

from GRIM_Backend.datasets.cross_pol import canonical_basis, matched_inputs
from GRIM_Backend.datasets.phase_centers import phase_center_note, record_phase_centers
from GRIM_Backend.datasets.operations import dataset_operation, operation_remark
from GRIM_Backend.datasets.periodic_azimuth import (
    FilledLooks, azimuth_period, common_directions, in_one_turn, missing_cells, same_direction, separation, tolerance,
)

from GRIM_Backend.datasets.constants import _ADOPT_CLEAN_ARRAYS_TOKEN, _JOIN_MERGE_BLOCK_CELLS
from GRIM_Backend.datasets.memory import _bounded_grid_selections


_JOIN_POLICY_LIMIT = ContextVar("grim_join_policy_limit", default=None)


@contextmanager
def join_output_limit(nbytes):
    """Scope a machine-dependent output cap to ``join_many`` calls without
    recording it (unlike an explicit ``max_output_bytes`` argument)."""
    token = _JOIN_POLICY_LIMIT.set(None if nbytes is None else int(nbytes))
    try:
        yield
    finally:
        _JOIN_POLICY_LIMIT.reset(token)


def _turn(grid):
    """One turn in the azimuth unit of ``grid``, or None if that is unknown."""
    try:
        return azimuth_period(grid)
    except ValueError:
        return None


class _SamplesDiffer(ValueError):
    """Two inputs of a join have different samples at ``azimuth`` of the result."""

    def __init__(self, azimuths, conflict):
        super().__init__("conflicting finite samples overlap during join")
        self.azimuth = float(azimuths[np.argwhere(conflict)[0][0]])


def _nearest(axis, values):
    """Positions of the nearest entries of an increasing axis."""
    after = np.clip(np.searchsorted(axis, values), 0, len(axis) - 1)
    before = np.maximum(after - 1, 0)
    return np.where(np.abs(axis[before] - values) < np.abs(axis[after] - values), before, after)


def _azimuth_blocks(targets, size):
    """``(start, stop)`` of blocks of at most ``size`` azimuths, none with one target twice."""
    repeats = np.setdiff1d(np.arange(len(targets)), np.unique(targets, return_index=True)[1])
    starts = sorted({*range(0, len(targets), size), *repeats.tolist()})
    return zip(starts, [*starts[1:], len(targets)])


def _one_numbering(grids, tol):
    """``(period, tol, azimuths)``: ``in_one_turn`` for these grids; the azimuths are None if the stored ones are fine."""
    period = _turn(grids[0])
    if not period:
        return None, tol, None
    tol = max(tol, tolerance(period))
    return period, tol, in_one_turn([grid.azimuths for grid in grids], period, tol=tol)


def _merge_blocks(targets, size, last=None):
    """``(rows, targets, before)`` blocks of one input, which gives each direction one look.

    ``before`` is the row of a look that the input stored earlier for the same
    direction: this one only fills its gaps. ``last`` is the last azimuth of a
    result that goes once around: it and azimuth 0 are one direction, so an
    input that has only one of the two gives its look to both.
    """
    targets = np.asarray(targets)
    first, inverse = np.unique(targets, return_index=True, return_inverse=True)[1:]
    before = np.where(first[inverse] < np.arange(len(targets)), first[inverse], -1)
    repeats = np.flatnonzero(before >= 0)
    starts = sorted({*range(0, len(targets), size), *repeats.tolist(), *(repeats + 1).tolist()} - {len(targets)})
    blocks = list(zip(starts, [*starts[1:], len(targets)], [targets] * len(starts)))
    if last:
        ends = [here for here in (0, last) if here in targets]
        if len(ends) == 1:
            blocks += [(row, row + 1, last - targets) for row in np.flatnonzero(targets == ends[0]).tolist()]
    for start, stop, numbers in blocks:
        yield slice(start, stop), numbers[start:stop], None if before[start] < 0 else int(before[start])


def _tile_target(*indices):
    """Address one merge tile of the union grid.

    Union indices are unique, so when each tile's index vector is an evenly
    spaced increasing run (always, for inputs that are contiguous or strided
    runs of the union axes) basic slices select the same cells as ``np.ix_``.
    The tile is then a view: reads and in-place updates skip the fancy
    gather/scatter, and the loops' final write-back is a self-assignment.
    """
    slices = []
    for vector in indices:
        vector = np.asarray(vector, dtype=np.intp).reshape(-1)
        if vector.size == 0 or vector[0] < 0:
            return np.ix_(*indices)
        if vector.size == 1:
            slices.append(slice(int(vector[0]), int(vector[0]) + 1))
            continue
        step = int(vector[1] - vector[0])
        if step <= 0 or not np.all(np.diff(vector) == step):
            return np.ix_(*indices)
        slices.append(slice(int(vector[0]), int(vector[-1]) + 1, step))
    return tuple(slices)


_CONFLICTING = " (conflicting annotations; samples unchanged)"


def _assumption_history(assumptions, unspecified) -> list[str]:
    """History lines for the metadata that not all inputs declare, or declare differently."""
    differing = sorted(key.removesuffix(_CONFLICTING) for key in assumptions if key.endswith(_CONFLICTING))
    missing = sorted(key for key in assumptions if not key.endswith(_CONFLICTING))
    return ([f"{unspecified}: {', '.join(missing)}"] if missing else []) + (
        [f"The inputs declare different values of {', '.join(differing)}; samples unchanged"] if differing else [])


def combine_datasets(
    grids,
    operation: str,
    *,
    overlap="error",
    max_output_bytes=None,
    coherent_metadata_attested=False,
    stitch_policy="priority-first",
    tol=1.0e-6,
):
    from GRIM_Backend.datasets.grid import RcsGrid
    grids = list(grids)
    if not grids:
        raise ValueError("at least one dataset is required")
    if not isinstance(coherent_metadata_attested, (bool, np.bool_)):
        raise TypeError("coherent_metadata_attested must be True or False")
    operation = str(operation).strip().lower().replace("_", "-")
    if operation == "join":
        return RcsGrid.join_many(
            *grids,
            tol=float(tol),
            overlap=overlap,
            max_output_bytes=max_output_bytes,
        )
    if operation == "stitch":
        return RcsGrid.stitch_many(
            *grids,
            policy=stitch_policy,
            tol=float(tol),
            metadata_attested=coherent_metadata_attested,
            max_output_bytes=max_output_bytes,
            return_report=False,
        )
    result = grids[0]
    for grid in grids[1:]:
        if operation == "coherent-add":
            result = result.coherent_add(
                grid, metadata_attested=coherent_metadata_attested
            )
        elif operation == "incoherent-add":
            result = result.incoherent_add(grid)
        else:
            raise ValueError(
                "operation must be join, stitch, coherent-add, or incoherent-add"
            )
    return result


class GridCombineMixin:
    """Grid joins, stitching, overlap, and multi-dataset dispatch."""

    @classmethod
    @dataset_operation('stitch_many')
    def stitch_many(
        cls,
        *grids,
        policy="priority-first",
        tol=1e-6,
        metadata_attested=False,
        max_output_bytes=None,
        return_report=False,
    ):
        """Stitch union-grid samples using one explicit overlap policy.

        Policies are ``"priority-first"``, ``"priority-last"``,
        ``"power-mean"``, and ``"coherent-mean"``.  Priority policies choose
        an entire power/phase sample atomically in input order. ``power-mean``
        averages finite linear power and makes phase unknown only at cells
        with multiple contributors. ``coherent-mean`` averages complex fields
        using authoritative raw fields when available. A zero field is valid
        even without phase; nonzero samples need a usable complex response.

        Overlaps follow the selected policy and are recorded in the report.
        Processing uses bounded blocks; ``max_output_bytes`` caps the estimated
        retained arrays and workspace.

        Azimuths one turn apart are the same direction and overlap: a file from
        0 to 355 and one from -180 to 175 give one circle, in which each
        direction is stored once. In a closed result, such as 0 to 360, the
        first and the last azimuth are merged from the same files.

        When ``return_report`` is true, return ``(grid, report)``; otherwise
        return only the stitched grid.  Report counts are union-grid cell
        counts except ``contributing_count``, which counts all finite input
        contributions.
        """

        policies = {
            "priority-first",
            "priority-last",
            "power-mean",
            "coherent-mean",
        }
        policy = str(policy).strip().lower().replace("_", "-")
        if policy not in policies:
            raise ValueError(
                "policy must be 'priority-first', 'priority-last', "
                "'power-mean', or 'coherent-mean'"
            )
        if not isinstance(metadata_attested, (bool, np.bool_)):
            raise TypeError("metadata_attested must be True or False")
        if not isinstance(return_report, (bool, np.bool_)):
            raise TypeError("return_report must be True or False")
        try:
            tolerance = float(tol)
        except (TypeError, ValueError) as exc:
            raise TypeError("tol must be a finite nonnegative number") from exc
        if not np.isfinite(tolerance) or tolerance < 0.0:
            raise ValueError("tol must be a finite nonnegative number")
        if max_output_bytes is not None:
            try:
                memory_limit = int(max_output_bytes)
            except (TypeError, ValueError, OverflowError) as exc:
                raise TypeError("max_output_bytes must be a nonnegative integer") from exc
            if memory_limit < 0:
                raise ValueError("max_output_bytes must be nonnegative")
        else:
            memory_limit = None

        grids = cls._ensure_grids(grids)
        if len(grids) > np.iinfo(np.uint32).max:
            raise ValueError("too many input grids for stitch contributor counts")
        inputs = matched_inputs(grids, side_by_side=True)
        sources, grids = grids, [item.labels for item in inputs]
        ref = grids[0]

        convention_fields = (
            (
                "phase_reference",
                "phase references",
                lambda value: " ".join(value.split()).casefold(),
            ),
            (
                "time_convention",
                "time conventions",
                ref._canonical_time_convention,
            ),
            (
                "polarization_basis",
                "polarization bases",
                canonical_basis,
            ),
        )

        metadata_assumptions = {}
        preserved_conventions = {}
        for key, label, canonicalize in convention_fields:
            values = [grid._declared_scalar_metadata(key) for grid in grids]
            values = [
                "" if grid._metadata_placeholder(value) else value
                for grid, value in zip(grids, values)
            ]
            nonblank = [value for value in values if value]
            normalized = {canonicalize(value) for value in nonblank}
            if len(normalized) > 1:
                rendered = ", ".join(
                    f"input {index}={value or '<unspecified>'!r}"
                    for index, value in enumerate(values, start=1)
                )
                metadata_assumptions[key + _CONFLICTING] = rendered
            if nonblank and len(nonblank) == len(grids) and len(normalized) == 1:
                preserved_conventions[key] = nonblank[0]
            elif len(nonblank) != len(grids):
                metadata_assumptions[key] = [
                    index
                    for index, value in enumerate(values, start=1)
                    if not value
                ]

        # GHOST 2-D files declare their body axes by their field domain.
        domains = {grid._declared_scalar_metadata("complex_field_domain") for grid in grids}
        if len(domains) == 1 and all(domains):
            preserved_conventions["complex_field_domain"] = domains.pop()

        def scalar_convention_extra():
            return dict(preserved_conventions)


        for grid in grids[1:]:
            ref._assert_physical_metadata_compatible(grid)

        if policy == "coherent-mean":
            ref._assert_coherent_metadata_compatible(
                *grids[1:], metadata_attested=bool(metadata_attested)
            )

        expected_shapes = []
        coherent_missing_phase_count = 0
        for input_index, grid in enumerate(sources, start=1):
            input_phase_wrap = str(
                (grid.units or {}).get("phase_wrap", "")
            ).strip()
            if input_phase_wrap not in {"", "0_360", "-180_180"}:
                raise ValueError(
                    f"stitch input {input_index} has unsupported phase_wrap "
                    f"{input_phase_wrap!r}"
                )
            numeric_axes = (
                ("azimuth", np.asarray(grid.azimuths)),
                ("elevation", np.asarray(grid.elevations)),
                ("frequency", np.asarray(grid.frequencies)),
            )
            for axis_name, axis in numeric_axes:
                if (
                    axis.ndim != 1
                    or axis.size == 0
                    or axis.dtype.kind not in "iuf"
                    or np.any(~np.isfinite(axis))
                    or np.unique(axis).size != axis.size
                ):
                    raise ValueError(
                        f"stitch input {input_index} has an invalid {axis_name} axis"
                    )
                if axis_name == "frequency" and np.any(axis <= 0.0):
                    raise ValueError(
                        f"stitch input {input_index} has nonpositive frequencies"
                    )
            polarizations = np.asarray(grid.polarizations)
            labels = [str(value).strip() for value in polarizations.tolist()]
            if (
                polarizations.ndim != 1
                or polarizations.size == 0
                or any(not label for label in labels)
                or len({label.casefold() for label in labels}) != len(labels)
            ):
                raise ValueError(
                    f"stitch input {input_index} has an invalid polarization axis"
                )
            expected = tuple(len(axis) for _name, axis in numeric_axes) + (
                len(polarizations),
            )
            expected_shapes.append(expected)
            # Shapes and dtypes are properties of the derived components;
            # the samples themselves are read in bounded blocks below, each
            # block derived once from the stored field, instead of
            # materializing the whole power and phase grids per input.
            power = grid.power
            phase = grid.phase
            if power.shape != expected or phase.shape != expected:
                raise ValueError(
                    f"stitch input {input_index} sample shape does not match its axes"
                )
            if power.dtype.kind not in "iuf" or phase.dtype.kind not in "iuf":
                raise ValueError(
                    f"stitch input {input_index} power and phase must be real numeric"
                )

            infinite_power_count = 0
            negative_power_count = 0
            minimum_negative = None
            infinite_phase_count = 0
            # Phase derived from a complex field is finite or NaN by
            # construction; only stored phase needs the infinity scan.
            phase_from_field = (grid._complex is not None and not grid._legacy_samples
                                and grid._phase is None)
            for selection in _bounded_grid_selections(expected, _JOIN_MERGE_BLOCK_CELLS):
                if phase_from_field:
                    power_block, phase_block = np.asarray(grid.power_slice(selection)), None
                else:
                    power_block, phase_block = grid.power_phase_slice(selection)
                    power_block = np.asarray(power_block)
                    phase_block = np.asarray(phase_block)
                infinite_power_count += int(np.count_nonzero(np.isinf(power_block)))
                finite_negative = np.isfinite(power_block) & (power_block < 0.0)
                negative_power_count += int(np.count_nonzero(finite_negative))
                if np.any(finite_negative):
                    block_minimum = float(np.min(power_block[finite_negative]))
                    minimum_negative = (
                        block_minimum
                        if minimum_negative is None
                        else min(minimum_negative, block_minimum)
                    )
                if phase_block is not None:
                    infinite_phase_count += int(np.count_nonzero(np.isinf(phase_block)))
            if infinite_power_count or infinite_phase_count:
                raise ValueError(
                    f"stitch input {input_index} contains infinite samples "
                    f"(power={infinite_power_count}, phase={infinite_phase_count})"
                )
            if negative_power_count:
                raise ValueError(
                    f"stitch input {input_index} contains {negative_power_count} "
                    "negative power sample(s); minimum is "
                    f"{minimum_negative:.17g}"
                )

        period, turn_tol, numbered = _one_numbering(grids, tolerance)
        azimuths = [grid.azimuths for grid in grids] if numbered is None else numbered
        if len(grids) == 1:
            az_union = np.array(ref.azimuths, copy=True)
            el_union = np.array(ref.elevations, copy=True)
            f_union = np.array(ref.frequencies, copy=True)
            p_union = np.array(ref.polarizations, copy=True)
        else:
            az_union = cls._axis_union(
                azimuths, tol=turn_tol if numbered is not None else tolerance
            )
            el_union = cls._axis_union(
                [grid.elevations for grid in grids], tol=tolerance
            )
            f_union = cls._axis_union(
                [grid.frequencies for grid in grids], tol=tolerance
            )
            p_union = cls._axis_union(
                [grid.polarizations for grid in grids], tol=0.0
            )

        # The row of the look that closes a turn, such as 360 after 0.
        closing = (len(az_union) - 1 if period and len(grids) > 1
                   and abs(np.ptp(az_union) - period) <= turn_tol else None)

        shape = (len(az_union), len(el_union), len(f_union), len(p_union))
        cell_count = 1
        for dimension in shape:
            cell_count *= int(dimension)
        # Validate each raw-pair contract once, then reconstruct only bounded
        # slices. Raw fields may carry precision absent from display storage.
        field_readers = [
            item.reader(include_authority=True)
            for item in inputs
        ]
        field_storage_dtypes = [dtype for _reader, dtype, _raw in field_readers]
        if policy in {"power-mean", "coherent-mean"}:
            output_dtype = np.result_type(
                *[grid.power.dtype for grid in sources],
                *field_storage_dtypes,
                np.float64,
            )
        else:
            output_dtype = np.result_type(
                *[grid.power.dtype for grid in sources],
                *field_storage_dtypes,
            )
        itemsize = np.dtype(output_dtype).itemsize
        output_bytes = cell_count * itemsize * 2
        # With different phase centers, which input gave the phase of each cell.
        # The coherent mean takes it from all of them.
        differing_centers = bool(phase_center_note(sources))
        track_phase = differing_centers and policy != "coherent-mean"
        state_bytes = cell_count * (
            np.dtype(np.uint32).itemsize * (2 if track_phase else 1) + np.dtype(np.bool_).itemsize
        )
        merge_block_cells = min(cell_count, _JOIN_MERGE_BLOCK_CELLS)
        merge_scratch_bytes = merge_block_cells * (12 * itemsize + 64)
        estimated_peak_bytes = resident_result_bytes(output_bytes + state_bytes, aggregate=True) + merge_scratch_bytes
        if memory_limit is not None and estimated_peak_bytes > memory_limit:
            raise MemoryError(
                "dense stitched grid needs about "
                f"{estimated_peak_bytes / (1024**3):.2f} GiB peak "
                f"({(output_bytes + state_bytes) / (1024**3):.2f} GiB retained "
                "during construction), above the configured limit of "
                f"{memory_limit / (1024**3):.2f} GiB"
            )

        stitched_power = allocate_result(shape, output_dtype, fill=np.nan)
        stitched_phase = allocate_result(shape, output_dtype, fill=np.nan)
        contributor_counts = allocate_result(shape, np.uint32, fill=0)
        conflict_flags = allocate_result(shape, bool, fill=False)
        phase_source = allocate_result(shape, np.uint32, fill=0) if track_phase else None

        mapped_indices = []
        for grid, own_azimuths in zip(grids, azimuths):
            indices = (
                cls._indices_for_axis_values(
                    az_union, own_azimuths, tol=tolerance
                ) if numbered is None else _nearest(az_union, own_azimuths),
                cls._indices_for_axis_values(
                    el_union, grid.elevations, tol=tolerance
                ),
                cls._indices_for_axis_values(
                    f_union, grid.frequencies, tol=tolerance
                ),
                cls._indices_for_axis_values(
                    p_union, grid.polarizations, tol=0.0
                ),
            )
            if any(value is None for value in indices):
                raise ValueError("failed to align a dataset during stitch")
            for axis_name, axis_indices, source_axis, axis_tol in (
                ("azimuth", indices[0], grid.azimuths, tolerance),
                ("elevation", indices[1], grid.elevations, tolerance),
                ("frequency", indices[2], grid.frequencies, tolerance),
                ("polarization", indices[3], grid.polarizations, 0.0),
            ):
                if len(axis_indices) != np.asarray(source_axis).size:
                    raise ValueError(
                        f"cannot stitch: an input {axis_name} axis contains "
                        "coordinates that collapse within the matching "
                        f"tolerance ({axis_tol:g}); deduplicate that axis or "
                        "use a smaller tolerance"
                    )
            mapped_indices.append(indices)

        for input_index, (item, indices, (field_reader, _dtype, authoritative)) in enumerate(zip(
            inputs, mapped_indices, field_readers
        ), start=1):
            az_idx, el_idx, f_idx, p_idx = indices
            pol_block = max(1, min(len(p_idx), _JOIN_MERGE_BLOCK_CELLS))
            freq_block = max(
                1, min(len(f_idx), _JOIN_MERGE_BLOCK_CELLS // pol_block)
            )
            remaining = max(
                1, _JOIN_MERGE_BLOCK_CELLS // (pol_block * freq_block)
            )
            elev_block = max(1, min(len(el_idx), remaining))
            remaining = max(
                1,
                _JOIN_MERGE_BLOCK_CELLS
                // (pol_block * freq_block * elev_block),
            )
            az_block = max(1, min(len(az_idx), remaining))
            for az_rows, union_a, before in _merge_blocks(az_idx, az_block, closing):
                for e_start in range(0, len(el_idx), elev_block):
                    e_stop = min(e_start + elev_block, len(el_idx))
                    union_e = el_idx[e_start:e_stop]
                    for f_start in range(0, len(f_idx), freq_block):
                        f_stop = min(f_start + freq_block, len(f_idx))
                        union_f = f_idx[f_start:f_stop]
                        for p_start in range(0, len(p_idx), pol_block):
                            p_stop = min(p_start + pol_block, len(p_idx))
                            union_p = p_idx[p_start:p_stop]
                            target = _tile_target(union_a, union_e, union_f, union_p)
                            source = (
                                az_rows,
                                slice(e_start, e_stop),
                                slice(f_start, f_stop),
                                slice(p_start, p_stop),
                            )
                            # One sample read for both components.
                            block_power, block_phase = item.grid.power_phase_slice(source)
                            block_phase = item.turned_phase(block_phase, source)
                            valid = np.isfinite(block_power)
                            incoming_field = None
                            if policy == "coherent-mean" or authoritative:
                                incoming_field = np.asarray(field_reader(source))
                                finite_field = (
                                    np.isfinite(incoming_field.real)
                                    & np.isfinite(incoming_field.imag)
                                )
                            if policy == "coherent-mean":
                                coherent_missing_phase_count += int(
                                    np.count_nonzero(valid & ~finite_field)
                                )
                                valid &= finite_field
                            elif authoritative:
                                # Preserve authoritative field precision in the
                                # canonical power/phase arrays. A power mean has
                                # no field at overlaps, so raw arrays cannot be
                                # retained as an authoritative whole-grid pair.
                                block_power = np.array(
                                    block_power, dtype=output_dtype, copy=True
                                )
                                block_phase = np.array(
                                    block_phase, dtype=output_dtype, copy=True
                                )
                                usable_field = valid & finite_field
                                block_power[usable_field] = (
                                    np.abs(incoming_field[usable_field]) ** 2
                                )
                                # A zero field is known. Keep the input's own
                                # phase there (0 for complex storage, or an
                                # exceptional stored value) instead of marking
                                # it unknown, which turned complete raw-field
                                # inputs into partial-phase power_phase output.
                                live_field = usable_field & (block_power != 0.0)
                                block_phase[live_field] = np.angle(
                                    incoming_field[live_field]
                                )
                            if before is not None:
                                # This input already gave a look for the direction.
                                earlier = (slice(before, before + 1), *source[1:])
                                given = np.isfinite(item.grid.power_slice(earlier))
                                if policy == "coherent-mean":
                                    given &= np.isfinite(field_reader(earlier))
                                valid &= ~given
                            if not np.any(valid):
                                continue

                            existing_power = stitched_power[target]
                            existing_phase = stitched_phase[target]
                            count_block = contributor_counts[target]
                            conflict_block = conflict_flags[target]
                            overlap = valid & (count_block > 0)

                            if np.any(overlap):
                                if policy == "power-mean":
                                    reference_power = np.divide(
                                        existing_power,
                                        count_block,
                                        out=np.full_like(existing_power, np.nan),
                                        where=count_block > 0,
                                    )
                                    power_equal = overlap & np.isclose(
                                        reference_power,
                                        block_power,
                                        rtol=1.0e-6,
                                        atol=1.0e-12,
                                    )
                                    conflict_block |= overlap & ~power_equal
                                elif policy == "coherent-mean":
                                    reference_field = np.divide(
                                        existing_power + 1j * existing_phase,
                                        count_block,
                                        out=np.full(
                                            existing_power.shape,
                                            np.nan + 1j * np.nan,
                                            dtype=np.complex128,
                                        ),
                                        where=count_block > 0,
                                    )
                                    reference_power = np.abs(reference_field) ** 2
                                    incoming_field_power = np.abs(incoming_field) ** 2
                                    power_equal = overlap & np.isclose(
                                        reference_power,
                                        incoming_field_power,
                                        rtol=1.0e-6,
                                        atol=1.0e-12,
                                    )
                                    both_zero = (
                                        power_equal
                                        & (reference_power == 0.0)
                                        & (incoming_field_power == 0.0)
                                    )
                                    phase_difference = (
                                        np.angle(reference_field)
                                        - np.angle(incoming_field)
                                    )
                                    phase_delta = np.abs(np.arctan2(
                                        np.sin(phase_difference),
                                        np.cos(phase_difference),
                                    ))
                                    phase_conflict = (
                                        overlap
                                        & power_equal
                                        & ~both_zero
                                        & (phase_delta > 1.0e-5)
                                    )
                                    conflict_block |= (
                                        (overlap & ~power_equal) | phase_conflict
                                    )
                                else:
                                    power_equal = overlap & np.isclose(
                                        existing_power,
                                        block_power,
                                        rtol=1.0e-6,
                                        atol=1.0e-12,
                                    )
                                    both_phase = (
                                        power_equal
                                        & np.isfinite(existing_phase)
                                        & np.isfinite(block_phase)
                                    )
                                    both_zero = (
                                        power_equal
                                        & (existing_power == 0.0)
                                        & (block_power == 0.0)
                                    )
                                    phase_delta = np.abs(
                                        np.angle(
                                            np.exp(1j * (existing_phase - block_phase))
                                        )
                                    )
                                    phase_conflict = (
                                        both_phase
                                        & ~both_zero
                                        & (phase_delta > 1.0e-5)
                                    )
                                    conflict_block |= (
                                        (overlap & ~power_equal) | phase_conflict
                                    )

                            first_contribution = valid & (count_block == 0)
                            repeated_contribution = valid & (count_block > 0)
                            if policy == "priority-first":
                                existing_power[first_contribution] = block_power[
                                    first_contribution
                                ]
                                existing_phase[first_contribution] = block_phase[
                                    first_contribution
                                ]
                            elif policy == "priority-last":
                                existing_power[valid] = block_power[valid]
                                existing_phase[valid] = block_phase[valid]
                            elif policy == "power-mean":
                                existing_power[first_contribution] = block_power[
                                    first_contribution
                                ]
                                existing_phase[first_contribution] = block_phase[
                                    first_contribution
                                ]
                                existing_power[repeated_contribution] += block_power[
                                    repeated_contribution
                                ]
                                existing_phase[repeated_contribution] = np.nan
                            else:
                                field_real = incoming_field.real
                                field_imag = incoming_field.imag
                                existing_power[first_contribution] = field_real[
                                    first_contribution
                                ]
                                existing_phase[first_contribution] = field_imag[
                                    first_contribution
                                ]
                                existing_power[repeated_contribution] += field_real[
                                    repeated_contribution
                                ]
                                existing_phase[repeated_contribution] += field_imag[
                                    repeated_contribution
                                ]

                            if phase_source is not None:
                                source_block = phase_source[target]
                                source_block[first_contribution] = input_index
                                if policy == "priority-last":
                                    source_block[valid] = input_index
                                elif policy == "power-mean":
                                    source_block[repeated_contribution] = 0
                                phase_source[target] = source_block

                            count_block[valid] += np.uint32(1)
                            stitched_power[target] = existing_power
                            stitched_phase[target] = existing_phase
                            contributor_counts[target] = count_block
                            conflict_flags[target] = conflict_block

        flat_power = stitched_power.reshape(-1)
        flat_phase = stitched_phase.reshape(-1)
        flat_counts = contributor_counts.reshape(-1)
        if policy in {"power-mean", "coherent-mean"}:
            for start in range(0, cell_count, _JOIN_MERGE_BLOCK_CELLS):
                stop = min(start + _JOIN_MERGE_BLOCK_CELLS, cell_count)
                counts_block = flat_counts[start:stop]
                valid = counts_block > 0
                if policy == "power-mean":
                    power_block = flat_power[start:stop]
                    power_block[valid] /= counts_block[valid]
                    if np.any(~np.isfinite(power_block[valid])):
                        raise ValueError(
                            "power-mean stitch produced nonfinite output power"
                        )
                else:
                    real_block = flat_power[start:stop]
                    imag_block = flat_phase[start:stop]
                    mean_real = real_block[valid] / counts_block[valid]
                    mean_imag = imag_block[valid] / counts_block[valid]
                    result_power = mean_real * mean_real + mean_imag * mean_imag
                    if np.any(~np.isfinite(result_power)):
                        raise ValueError(
                            "coherent-mean stitch produced nonfinite output power"
                        )
                    real_block[valid] = result_power
                    result_phase = np.arctan2(mean_imag, mean_real)
                    result_phase[result_power == 0.0] = np.nan
                    imag_block[valid] = result_phase
                flat_power[start:stop][~valid] = np.nan
                flat_phase[start:stop][~valid] = np.nan

        output_phase_wrap = str(
            (ref.units or {}).get("phase_wrap", "")
        ).strip() or "-180_180"
        # The constructor applies this convention once, preserving phases
        # that already lie inside the requested interval.

        contributing_count = 0
        output_finite_count = 0
        overlap_count = 0
        conflict_count = 0
        max_contributors = 0
        flat_conflicts = conflict_flags.reshape(-1)
        for start in range(0, cell_count, _JOIN_MERGE_BLOCK_CELLS):
            stop = min(start + _JOIN_MERGE_BLOCK_CELLS, cell_count)
            counts_block = flat_counts[start:stop]
            conflicts_block = flat_conflicts[start:stop]
            contributing_count += int(np.sum(counts_block, dtype=np.uint64))
            output_finite_count += int(np.count_nonzero(counts_block > 0))
            overlap_count += int(np.count_nonzero(counts_block > 1))
            conflict_count += int(
                np.count_nonzero((counts_block > 1) & conflicts_block)
            )
            if counts_block.size:
                max_contributors = max(
                    max_contributors, int(np.max(counts_block))
                )
        equal_count = int(overlap_count - conflict_count)
        phase_center_inputs = list(range(1, len(sources) + 1)) if differing_centers else []
        if phase_source is not None:
            given = set()
            for source_block, phase_block in zip(phase_source, stitched_phase):
                given.update(np.unique(source_block[np.isfinite(phase_block)]).tolist())
            phase_center_inputs = sorted(given - {0})
        report = {
            "schema": "grim.stitch-report.v1",
            "policy": policy,
            "selected_policy": policy,
            "input_count": int(len(grids)),
            "output_cell_count": int(cell_count),
            "output_finite_count": int(output_finite_count),
            "missing_count": int(cell_count - output_finite_count),
            "single_source_count": int(output_finite_count - overlap_count),
            "contributing_count": int(contributing_count),
            "overlap_count": int(overlap_count),
            "equal_count": int(equal_count),
            "conflict_count": int(conflict_count),
            "max_contributors": int(max_contributors),
            "masked_missing_phase_sample_count": int(
                coherent_missing_phase_count
            ),
            "metadata_assumptions": metadata_assumptions,
            # The inputs whose phase is in the output, if they have different phase centers.
            "phase_center_inputs": phase_center_inputs,
            "tolerance": float(tolerance),
            "estimated_peak_bytes": int(estimated_peak_bytes),
            "count_semantics": (
                "union-grid cells; contributing_count is finite input samples"
            ),
        }

        if policy == "coherent-mean" and output_finite_count == 0:
            raise ValueError(
                "coherent-mean stitch has no usable complex samples"
            )

        if policy == "coherent-mean":
            attested_history, attested_extra = ref._coherent_attestation_provenance(
                grids[1:],
                operation="coherent-mean-stitch",
                metadata_attested=bool(metadata_attested),
            )
            base_history = (
                attested_history
                if attested_history is not None
                else str(ref.history or "").strip()
            )
            output_extra = (
                dict(attested_extra)
                if attested_extra is not None
                else scalar_convention_extra()
            )
        else:
            base_history = str(ref.history or "").strip()
            output_extra = scalar_convention_extra()
        phase_centers = [sources[number - 1] for number in phase_center_inputs]
        translation = (phase_centers or [ref])[0]._shared_phase_center_translation(phase_centers or grids)
        if translation is not None:
            output_extra["phase_center_translation_json"] = translation
        output_extra.update(ref._shared_range_law(grids))
        if metadata_assumptions:
            output_extra["merge_metadata_assumption_json"] = json.dumps(
                {
                    "schema": "grim.merge-metadata-assumption.v1",
                    "operation": "overlap-merge",
                    "policy": policy,
                    "input_count": len(grids),
                    "unspecified_declarations_by_input": metadata_assumptions,
                    "declarations_inferred": False,
                },
                sort_keys=True,
                separators=(",", ":"),
                allow_nan=False,
            )
        history_entry = (
            f"Stitch ({policy}, inputs={len(grids)}): "
            f"overlap={overlap_count}, equal={equal_count}, "
            f"conflict={conflict_count}, contributors={contributing_count}"
        )
        history = (
            f"{base_history}\n{history_entry}" if base_history else history_entry
        )
        history = "\n".join([history, *_assumption_history(
            metadata_assumptions, "Overlap merge retained unspecified metadata")])
        provenance = dict(report)
        provenance.update(
            {
                "schema": "grim.stitch-provenance.v1",
                "metadata_attested": bool(metadata_attested),
                "input_sources": [str(grid.source_path or "") for grid in grids],
            }
        )
        output_extra["stitch_provenance_json"] = json.dumps(
            provenance,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )

        output_units = dict(ref.units)
        output_units["phase_wrap"] = output_phase_wrap
        stitched = cls(
            az_union,
            el_union,
            f_union,
            p_union,
            rcs_power=stitched_power,
            rcs_phase=stitched_phase,
            rcs_domain="power_phase",
            source_path=ref.source_path,
            history=history,
            units=output_units,
            extra=output_extra,
            _adopt_clean_arrays=_ADOPT_CLEAN_ARRAYS_TOKEN,
        )
        for grid, own_azimuths in zip(sources, azimuths):
            grid._remark_turned_azimuths(grid.azimuths, own_azimuths)
        record_phase_centers(phase_centers, [f"input {number}" for number in phase_center_inputs])
        if bool(return_report):
            return stitched, report
        return stitched

    @classmethod
    @dataset_operation('join_many')
    def join_many(cls, *grids, tol=1e-6, overlap="error", max_output_bytes=None):
        """Join datasets on union axes without silently replacing finite data.

        ``overlap`` may be ``"error"`` (default), ``"first"``, or ``"last"``.
        Equal finite samples are accepted in all modes. ``max_output_bytes`` can
        cap the estimated peak allocation for memory-aware folder workflows.

        Azimuths one turn apart are the same direction: a file from 0 to 355
        and one from -180 to 175 give one circle, in which each direction is
        stored once. Where their samples in one direction differ, they are
        different looks and all azimuths stay as they are stored.
        """
        grids = cls._ensure_grids(grids)
        if overlap not in {"error", "first", "last"}:
            raise ValueError("overlap must be 'error', 'first', or 'last'")
        record_phase_centers(grids)
        period, turn_tol, numbered = _one_numbering(grids, tol)
        if numbered is not None:
            try:
                joined = cls._join(grids, tol=tol, overlap="error", max_output_bytes=max_output_bytes,
                                   azimuths=numbered, azimuth_tol=turn_tol)
            except _SamplesDiffer as differ:
                stored = np.concatenate([grid.azimuths[np.abs(angles - differ.azimuth) <= turn_tol]
                                         for grid, angles in zip(grids, numbered)])
                example = ""
                if np.ptp(stored) > 0.5 * period:
                    unit = str((grids[0].units or {}).get("azimuth", "deg"))
                    example = f", such as {stored.max():.7g} and {stored.min():.7g} {unit},"
                operation_remark(repeated_azimuth=(
                    f"Azimuths a full turn apart{example} were kept side by side, because the samples differ"))
            else:
                for grid, angles in zip(grids, numbered):
                    grid._remark_turned_azimuths(grid.azimuths, angles)
                return joined
        try:
            return cls._join(grids, tol=tol, overlap=overlap, max_output_bytes=max_output_bytes)
        except _SamplesDiffer as differ:
            raise ValueError(str(differ)) from None

    @classmethod
    def _join(cls, grids, *, tol, overlap, max_output_bytes, azimuths=None, azimuth_tol=None):
        """``join_many`` with the azimuths as stored, or with ``azimuths`` from ``in_one_turn``.

        Two files then hold a direction under two numbers, computed from two
        numbers, so solver fields may differ by rounding here.
        """
        turned = azimuths is not None
        if max_output_bytes is None:
            # A caller-scoped policy limit (join_datasets: half of the RAM
            # available now). It bounds this join without entering the
            # recorded parameters, so the history stays reproducible.
            max_output_bytes = _JOIN_POLICY_LIMIT.get()
        inputs = matched_inputs(grids, side_by_side=True)
        sources, grids = grids, [item.labels for item in inputs]
        ref = grids[0]

        def canonical_json_scalar(value):
            try:
                decoded = json.loads(value)
            except (TypeError, ValueError, json.JSONDecodeError):
                return value.strip()
            return json.dumps(
                decoded,
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=True,
            )

        scalar_metadata_fields = (
            (
                "phase_reference",
                "phase references",
                lambda value: " ".join(value.split()).casefold(),
            ),
            (
                "time_convention",
                "time conventions",
                ref._canonical_time_convention,
            ),
            (
                "polarization_basis",
                "polarization bases",
                canonical_basis,
            ),
            (
                "amplitude_convention",
                "amplitude conventions",
                lambda value: " ".join(value.split()).casefold(),
            ),
            (
                "complex_field_domain",
                "complex-field domains",
                lambda value: " ".join(value.split()).casefold(),
            ),
            (
                "combine_role",
                "combination roles",
                lambda value: " ".join(value.split()).casefold(),
            ),
            (
                "assembly_response_role",
                "Assembly response roles",
                lambda value: " ".join(value.split()).casefold(),
            ),
            (
                "assembly_base_sha256",
                "Assembly base identities",
                lambda value: value.strip().casefold(),
            ),
            (
                "assembly_base_response_sha256",
                "Assembly base response identities",
                lambda value: value.strip().casefold(),
            ),
            (
                "assembly_angular_coordinate_contract",
                "Assembly angular-coordinate contracts",
                lambda value: " ".join(value.split()).casefold(),
            ),
            (
                "elevation_coordinate_convention",
                "elevation-coordinate conventions",
                lambda value: " ".join(value.split()).casefold(),
            ),
            (
                "sentri_elevation_convention",
                "SENTRi elevation conventions",
                lambda value: " ".join(value.split()).casefold(),
            ),
            (
                "sentri_coordinate_mapping",
                "SENTRi coordinate mappings",
                lambda value: " ".join(value.split()).casefold(),
            ),
            (
                "feature_provenance_json",
                "feature provenance records",
                canonical_json_scalar,
            ),
        )
        for grid in grids[1:]:
            ref._assert_physical_metadata_compatible(grid)

        metadata_assumptions = {}
        for key, label, canonicalize in scalar_metadata_fields:
            declared = [grid._declared_scalar_metadata(key) for grid in grids]
            declared = [
                "" if grid._metadata_placeholder(value) else value
                for grid, value in zip(grids, declared)
            ]
            nonblank = [value for value in declared if value]
            normalized = {canonicalize(value) for value in nonblank}
            if len(normalized) > 1:
                rendered = ", ".join(
                    f"input {index}={value or '<unspecified>'!r}"
                    for index, value in enumerate(declared, start=1)
                )
                if key in {"phase_reference", "time_convention", "polarization_basis", "amplitude_convention", "complex_field_domain", "feature_provenance_json", "amplitude_version", "assembly_response_role"}:
                    metadata_assumptions[key + _CONFLICTING] = rendered
                else:
                    raise ValueError(
                        f"cannot join grids with different explicit {label}: {rendered}"
                    )
            if nonblank and len(nonblank) != len(grids):
                metadata_assumptions[key] = {
                    "declared_input_indices": [
                        index
                        for index, value in enumerate(declared, start=1)
                        if value
                    ],
                    "unspecified_input_indices": [
                        index
                        for index, value in enumerate(declared, start=1)
                        if not value
                    ],
                }

        preserved_scalar_extra = {}
        for key, _label, canonicalize in scalar_metadata_fields:
            declared = [grid._declared_scalar_metadata(key) for grid in grids]
            declared = [
                "" if grid._metadata_placeholder(value) else value
                for grid, value in zip(grids, declared)
            ]
            nonblank = [value for value in declared if value]
            if not nonblank:
                continue
            if any(not value for value in declared):


                continue
            normalized = {canonicalize(value) for value in nonblank}
            if len(normalized) == 1:
                preserved_scalar_extra[key] = nonblank[0]
        translation = ref._shared_phase_center_translation(grids)
        if translation is not None:
            preserved_scalar_extra["phase_center_translation_json"] = translation
        preserved_scalar_extra.update(ref._shared_range_law(grids))

        if len(grids) == 1:
            az_union = np.array(ref.azimuths, copy=True)
            el_union = np.array(ref.elevations, copy=True)
            f_union = np.array(ref.frequencies, copy=True)
            p_union = np.array(ref.polarizations, copy=True)
        else:
            az_union = (cls._axis_union(azimuths, tol=azimuth_tol) if turned
                        else cls._axis_union([grid.azimuths for grid in grids], tol=tol))
            el_union = cls._axis_union([grid.elevations for grid in grids], tol=tol)
            f_union = cls._axis_union([grid.frequencies for grid in grids], tol=tol)
            p_union = cls._axis_union([grid.polarizations for grid in grids], tol=0.0)
        shape = (len(az_union), len(el_union), len(f_union), len(p_union))

        def aligned_indices(index):
            grid = sources[index]
            az_idx = (_nearest(az_union, azimuths[index]) if turned
                      else cls._indices_for_axis_values(az_union, grid.azimuths, tol=tol))
            el_idx = cls._indices_for_axis_values(el_union, grid.elevations, tol=tol)
            f_idx = cls._indices_for_axis_values(f_union, grid.frequencies, tol=tol)
            p_idx = cls._indices_for_axis_values(p_union, grid.polarizations, tol=0.0)
            if az_idx is None or el_idx is None or f_idx is None or p_idx is None:
                raise ValueError("failed to align a dataset during join")
            for axis_name, indices, source_axis, axis_tol in (
                ("azimuth", az_idx, grid.azimuths, tol),
                ("elevation", el_idx, grid.elevations, tol),
                ("frequency", f_idx, grid.frequencies, tol),
                ("polarization", p_idx, grid.polarizations, 0.0),
            ):
                if len(indices) != np.asarray(source_axis).size:
                    raise ValueError(
                        f"cannot join: an input {axis_name} axis contains "
                        "coordinates that collapse within the matching "
                        f"tolerance ({axis_tol:g}); deduplicate that axis or "
                        "use a smaller tolerance"
                    )
            return az_idx, el_idx, f_idx, p_idx

        def finish(output_extra_items, samples):
            output_extra = dict(preserved_scalar_extra)
            if metadata_assumptions:
                output_extra["merge_metadata_assumption_json"] = json.dumps(
                    {
                        "schema": "grim.merge-metadata-assumption.v1",
                        "operation": "strict-merge",
                        "input_count": len(grids),
                        "one_sided_declarations": metadata_assumptions,
                        "declarations_inferred": False,
                    },
                    sort_keys=True,
                    separators=(",", ":"),
                    allow_nan=False,
                )
            output_extra.update(output_extra_items)
            history = str(ref.history or "").strip()
            history = "\n".join(filter(None, [history, *_assumption_history(
                metadata_assumptions, "Join allowed one-sided metadata as unspecified")]))
            return cls(
                az_union,
                el_union,
                f_union,
                p_union,
                **samples,
                rcs_domain="power_phase",
                source_path=ref.source_path,
                history=history,
                units=dict(ref.units),
                extra=output_extra,
                _adopt_clean_arrays=_ADOPT_CLEAN_ARRAYS_TOKEN,
            )

        complex_domain = cls._complex_join_domain(sources)
        if complex_domain is not None:
            joined = cls._join_complex_fields(
                inputs, shape, complex_domain, aligned_indices, az_union,
                overlap=overlap, max_output_bytes=max_output_bytes, turned=turned,
            )
            return finish({},
                          {"rcs": joined, "rcs_storage_domain": complex_domain})

        raw_inputs = []
        preserve_raw_amplitude = True
        for grid in sources:
            raw_real = grid.extra.get("rcs_amp_real")
            raw_imag = grid.extra.get("rcs_amp_imag")
            if raw_real is None or raw_imag is None:
                preserve_raw_amplitude = False
                break
            try:
                raw_real = np.asarray(raw_real, dtype=np.float64)
                raw_imag = np.asarray(raw_imag, dtype=np.float64)
            except (TypeError, ValueError):
                preserve_raw_amplitude = False
                break
            if (
                raw_real.shape != grid.power.shape
                or raw_imag.shape != grid.power.shape
            ):
                preserve_raw_amplitude = False
                break


            for selection in _bounded_grid_selections(grid.power.shape, _JOIN_MERGE_BLOCK_CELLS):
                modeled = np.isfinite(grid.power[selection])
                raw_finite = np.isfinite(raw_real[selection]) & np.isfinite(raw_imag[selection])
                if np.any(modeled & ~raw_finite):
                    preserve_raw_amplitude = False
                    break
            if not preserve_raw_amplitude:
                break
            raw_inputs.append((raw_real, raw_imag))
        if not preserve_raw_amplitude:
            raw_inputs = []

        out_dtype = np.result_type(*[g.power.dtype for g in sources])
        cell_count = 1
        for dimension in shape:
            cell_count *= int(dimension)
        itemsize = np.dtype(out_dtype).itemsize
        raw_output_bytes = (
            cell_count * 2 * np.dtype(np.float64).itemsize
            if preserve_raw_amplitude else 0
        )
        output_bytes = cell_count * itemsize * 2 + raw_output_bytes


        merge_block_cells = min(cell_count, _JOIN_MERGE_BLOCK_CELLS)
        merge_scratch_bytes = merge_block_cells * (
            8 * itemsize + (48 if preserve_raw_amplitude else 32)
        )
        estimated_peak_bytes = resident_result_bytes(output_bytes + cell_count, aggregate=True) + merge_scratch_bytes
        if max_output_bytes is not None and estimated_peak_bytes > int(max_output_bytes):
            raise MemoryError(
                f"dense joined grid needs about {estimated_peak_bytes / (1024**3):.2f} GiB peak "
                f"({output_bytes / (1024**3):.2f} GiB retained), "
                f"above the configured limit of {int(max_output_bytes) / (1024**3):.2f} GiB"
            )
        joined_power = allocate_result(shape, out_dtype, fill=np.nan)
        joined_phase = allocate_result(shape, out_dtype, fill=np.nan)
        joined_raw_real = (
            allocate_result(shape, np.float64, fill=np.nan)
            if preserve_raw_amplitude else None
        )
        joined_raw_imag = (
            allocate_result(shape, np.float64, fill=np.nan)
            if preserve_raw_amplitude else None
        )

        for grid_index, item in enumerate(inputs):
            grid = item.grid
            az_idx, el_idx, f_idx, p_idx = aligned_indices(grid_index)

            # Derived components: each block slice below reads only that
            # block of the stored field.
            incoming_power = grid.power
            incoming_phase = grid.phase

            pol_block = max(1, min(len(p_idx), _JOIN_MERGE_BLOCK_CELLS))
            freq_block = max(
                1,
                min(len(f_idx), _JOIN_MERGE_BLOCK_CELLS // pol_block),
            )
            remaining = max(
                1,
                _JOIN_MERGE_BLOCK_CELLS // (pol_block * freq_block),
            )
            elev_block = max(1, min(len(el_idx), remaining))
            remaining = max(
                1,
                _JOIN_MERGE_BLOCK_CELLS
                // (pol_block * freq_block * elev_block),
            )
            az_block = max(1, min(len(az_idx), remaining))
            for a_start, a_stop in _azimuth_blocks(az_idx, az_block):
                union_a = az_idx[a_start:a_stop]
                for e_start in range(0, len(el_idx), elev_block):
                    e_stop = min(e_start + elev_block, len(el_idx))
                    union_e = el_idx[e_start:e_stop]
                    for f_start in range(0, len(f_idx), freq_block):
                        f_stop = min(f_start + freq_block, len(f_idx))
                        union_f = f_idx[f_start:f_stop]
                        for p_start in range(0, len(p_idx), pol_block):
                            p_stop = min(p_start + pol_block, len(p_idx))
                            union_p = p_idx[p_start:p_stop]
                            target = _tile_target(union_a, union_e, union_f, union_p)
                            existing_power = joined_power[target]
                            existing_phase = joined_phase[target]
                            block_selection = (
                                slice(a_start, a_stop),
                                slice(e_start, e_stop),
                                slice(f_start, f_stop),
                                slice(p_start, p_stop),
                            )
                            block_power = incoming_power[block_selection]
                            block_phase = item.turned_phase(
                                incoming_phase[block_selection], block_selection)
                            if preserve_raw_amplitude:
                                incoming_raw_real, incoming_raw_imag = raw_inputs[
                                    grid_index
                                ]
                                existing_raw_real = joined_raw_real[target]
                                existing_raw_imag = joined_raw_imag[target]
                                block_raw_real, block_raw_imag = (
                                    item.turned(values[block_selection], block_selection)
                                    for values in (incoming_raw_real, incoming_raw_imag)
                                )

                            both = np.isfinite(existing_power) & np.isfinite(block_power)
                            power_conflict = both & ~np.isclose(
                                existing_power, block_power, rtol=1e-6, atol=1e-12
                            )
                            both_phase = (
                                both
                                & np.isfinite(existing_phase)
                                & np.isfinite(block_phase)
                            )
                            phase_delta = np.abs(
                                np.angle(np.exp(1j * (existing_phase - block_phase)))
                            )
                            both_zero = (
                                both
                                & (existing_power == 0.0)
                                & (block_power == 0.0)
                            )


                            phase_conflict = (
                                both_phase
                                & ~both_zero
                                & (phase_delta > 1e-5)
                            )
                            raw_conflict = np.zeros_like(both)
                            if preserve_raw_amplitude:
                                both_raw = (
                                    both
                                    & np.isfinite(existing_raw_real)
                                    & np.isfinite(existing_raw_imag)
                                    & np.isfinite(block_raw_real)
                                    & np.isfinite(block_raw_imag)
                                )
                                raw_equal = (
                                    np.isclose(
                                        existing_raw_real,
                                        block_raw_real,
                                        rtol=1.0e-12,
                                        atol=1.0e-15,
                                    )
                                    & np.isclose(
                                        existing_raw_imag,
                                        block_raw_imag,
                                        rtol=1.0e-12,
                                        atol=1.0e-15,
                                    )
                                )
                                raw_conflict = both_raw & ~raw_equal & (not turned)
                            conflict = power_conflict | phase_conflict | raw_conflict
                            if overlap == "error" and np.any(conflict):
                                raise _SamplesDiffer(az_union[union_a], conflict)

                            if overlap == "last":
                                take_power = np.isfinite(block_power)
                                take_phase = take_power
                            else:
                                take_power = (
                                    ~np.isfinite(existing_power)
                                    & np.isfinite(block_power)
                                )


                                fill_phase = (
                                    both
                                    & ~power_conflict
                                    & ~np.isfinite(existing_phase)
                                    & np.isfinite(block_phase)
                                )
                                take_phase = take_power | fill_phase
                            existing_power[take_power] = block_power[take_power]
                            existing_phase[take_phase] = block_phase[take_phase]
                            joined_power[target] = existing_power
                            joined_phase[target] = existing_phase
                            if preserve_raw_amplitude:
                                existing_raw_real[take_power] = block_raw_real[
                                    take_power
                                ]
                                existing_raw_imag[take_power] = block_raw_imag[
                                    take_power
                                ]
                                joined_raw_real[target] = existing_raw_real
                                joined_raw_imag[target] = existing_raw_imag


        for selection in _bounded_grid_selections(shape, _JOIN_MERGE_BLOCK_CELLS):
            power_block, phase_block = joined_power[selection], joined_phase[selection]
            finite = np.isfinite(power_block)
            np.maximum(power_block, 0.0, out=power_block, where=finite)
            power_block[~finite] = np.nan
            phase_block[~np.isfinite(phase_block) | ~finite] = np.nan
            if preserve_raw_amplitude:
                joined_raw_real[selection][~finite] = np.nan
                joined_raw_imag[selection][~finite] = np.nan

        raw_extra = {}
        if preserve_raw_amplitude:
            raw_extra["rcs_amp_real"] = joined_raw_real
            raw_extra["rcs_amp_imag"] = joined_raw_imag
            raw_extra["raw_complex_amplitude_preserved"] = True
        return finish(raw_extra, {"rcs_power": joined_power, "rcs_phase": joined_phase})

    @staticmethod
    def _complex_join_domain(grids):
        """Return the storage domain of a complex-native join, or ``None``.

        Every input must hold canonical complex samples (so phase is never
        unknown and the former power/phase fill rules cannot apply) and the
        inputs must agree on what the stored field is: all raw solver fields,
        which share one normalization under the compatible units the join
        already requires, or all normalized physical fields without a
        retained raw pair.  Anything else uses the power/phase merge.
        """
        domains = set()
        for grid in grids:
            grid._ensure_legacy_source_current()
            if grid.storage_kind != "complex":
                return None
            if grid.storage_domain == "physical" and any(
                key in grid.extra for key in ("rcs_amp_real", "rcs_amp_imag")
            ):
                return None
            domains.add(grid.storage_domain)
        return domains.pop() if len(domains) == 1 else None

    @classmethod
    def _join_complex_fields(cls, inputs, shape, domain, aligned_indices, azimuths, *,
                             overlap, max_output_bytes, turned=False):
        """Merge canonical complex inputs into one field without power/phase.

        Conflicts are judged as before: raw solver fields must agree to
        1e-12 relative (the former raw-pair rule), normalized fields to
        1e-6 relative in power and 1e-5 rad in phase, and so must raw fields
        whose azimuths were ``turned``.  Samples are NaN pairs
        where no input has data.  One grid-sized complex array is retained
        instead of power, phase and raw arrays plus a constructor
        conversion, and each input is read one block at a time.
        """
        # Raw solver fields keep their stored precision: crop, flip and the
        # other exact rearrangements do, so a crop-then-join must as well.
        out_dtype = np.result_type(*[item.grid._complex.dtype for item in inputs])
        itemsize = np.dtype(out_dtype).itemsize
        cell_count = 1
        for dimension in shape:
            cell_count *= int(dimension)
        output_bytes = cell_count * itemsize
        merge_block_cells = min(cell_count, _JOIN_MERGE_BLOCK_CELLS)
        merge_scratch_bytes = merge_block_cells * (4 * itemsize + 48)
        estimated_peak_bytes = resident_result_bytes(output_bytes) + merge_scratch_bytes
        if max_output_bytes is not None and estimated_peak_bytes > int(max_output_bytes):
            raise MemoryError(
                f"dense joined grid needs about {estimated_peak_bytes / (1024**3):.2f} GiB peak "
                f"({output_bytes / (1024**3):.2f} GiB retained), "
                f"above the configured limit of {int(max_output_bytes) / (1024**3):.2f} GiB"
            )
        joined = allocate_result(shape, out_dtype, fill=np.nan + 1j * np.nan)

        for index, item in enumerate(inputs):
            az_idx, el_idx, f_idx, p_idx = aligned_indices(index)
            if domain == "raw_field":
                read_block = item.stored
            else:
                # The rcs_slice samples, legacy arrays validated once per input.
                read_block = item.reader()[0]
            pol_block = max(1, min(len(p_idx), _JOIN_MERGE_BLOCK_CELLS))
            freq_block = max(1, min(len(f_idx), _JOIN_MERGE_BLOCK_CELLS // pol_block))
            remaining = max(1, _JOIN_MERGE_BLOCK_CELLS // (pol_block * freq_block))
            elev_block = max(1, min(len(el_idx), remaining))
            remaining = max(1, _JOIN_MERGE_BLOCK_CELLS // (pol_block * freq_block * elev_block))
            az_block = max(1, min(len(az_idx), remaining))
            for a_start, a_stop in _azimuth_blocks(az_idx, az_block):
                for e_start in range(0, len(el_idx), elev_block):
                    e_stop = min(e_start + elev_block, len(el_idx))
                    for f_start in range(0, len(f_idx), freq_block):
                        f_stop = min(f_start + freq_block, len(f_idx))
                        for p_start in range(0, len(p_idx), pol_block):
                            p_stop = min(p_start + pol_block, len(p_idx))
                            target = _tile_target(
                                az_idx[a_start:a_stop], el_idx[e_start:e_stop],
                                f_idx[f_start:f_stop], p_idx[p_start:p_stop],
                            )
                            block = np.asarray(read_block((
                                slice(a_start, a_stop), slice(e_start, e_stop),
                                slice(f_start, f_stop), slice(p_start, p_stop),
                            )))
                            existing = joined[target]
                            incoming_finite = np.isfinite(block.real) & np.isfinite(block.imag)
                            existing_finite = np.isfinite(existing.real) & np.isfinite(existing.imag)
                            both = existing_finite & incoming_finite
                            if overlap == "error" and np.any(both):
                                if domain == "raw_field" and not turned:
                                    conflict = both & ~(
                                        np.isclose(existing.real, block.real, rtol=1.0e-12, atol=1.0e-15)
                                        & np.isclose(existing.imag, block.imag, rtol=1.0e-12, atol=1.0e-15)
                                    )
                                else:
                                    existing_power = existing.real * existing.real + existing.imag * existing.imag
                                    block_power = block.real * block.real + block.imag * block.imag
                                    power_equal = np.isclose(existing_power, block_power, rtol=1.0e-6, atol=1.0e-12)
                                    both_zero = (existing_power == 0.0) & (block_power == 0.0)
                                    phase_delta = np.abs(np.angle(existing * np.conj(block)))
                                    conflict = both & (
                                        ~power_equal | (~both_zero & (phase_delta > 1.0e-5))
                                    )
                                if np.any(conflict):
                                    raise _SamplesDiffer(azimuths[az_idx[a_start:a_stop]], conflict)
                            take = incoming_finite if overlap == "last" else incoming_finite & ~existing_finite
                            if np.any(take):
                                existing[take] = block[take]
                                joined[target] = existing
        return joined

    @classmethod
    @dataset_operation('overlap_many')
    def overlap_many(cls, *grids, tol=1e-6):
        """Return one cropped dataset per input, all on common overlap axes.

        Every input participates equally in one all-selected intersection; no
        input is treated as a reference grid.  Numeric matching and the output
        axis coordinates are therefore independent of input selection order.
        Azimuths one turn apart are the same direction, so a file from 0 to 355
        and one from -180 to 175 have the full circle in common. The results
        then share the numbers of one of the inputs (see ``common_directions``).

        Overlap is enforced cell-wise: if any input is missing data (NaN) at a
        given (az, el, freq, pol) cell, that cell is set to NaN in every output.
        Axis values whose entire slice becomes NaN after this intersection are
        dropped — so e.g. a frequency that one dataset lacks for HH but all
        datasets have for VV will stay on the axis, with HH masked to NaN.
        """
        grids = cls._ensure_grids(grids)
        if len(grids) == 1:
            return [grids[0]]
        for grid in grids[1:]:
            grids[0]._assert_axis_metadata_compatible(grid)

        az_common, az_indices = cls._common_axis_alignment(
            [grid.azimuths for grid in grids], tol=tol
        )
        el_common, el_indices = cls._common_axis_alignment(
            [grid.elevations for grid in grids], tol=tol
        )
        f_common, f_indices = cls._common_axis_alignment(
            [grid.frequencies for grid in grids], tol=tol
        )
        p_common, p_indices = cls._common_axis_alignment(
            [grid.polarizations for grid in grids], tol=0.0
        )
        period = _turn(grids[0])
        turn_tol = max(tol, tolerance(period)) if period else None
        circle = common_directions([grid.azimuths for grid in grids], period, tol=turn_tol) if period else None
        if circle is not None and np.any(same_direction(az_common, circle[0], period, tol=turn_tol) < 0):
            az_common, az_indices = circle
            for grid, rows in zip(grids, az_indices):
                grid._remark_turned_azimuths(grid.azimuths[rows], az_common)

        if (
            az_common.size == 0
            or el_common.size == 0
            or f_common.size == 0
            or p_common.size == 0
        ):
            raise ValueError("no overlap across one or more axes")

        common_shape = (len(az_common), len(el_common), len(f_common), len(p_common))
        missing_any = allocate_result(common_shape, bool, fill=False)
        aligned_samples = []
        for grid_idx, grid in enumerate(grids):
            def read(alignment, grid=grid):
                if grid.storage_kind == "complex" or result_storage_mode() != "memory":
                    return grid._sample_kwargs(alignment)
                power, phase = grid.power_phase_slice(alignment)
                return {"rcs_power": copy_result(power), "rcs_phase": copy_result(phase)}

            samples = FilledLooks(grid, az_indices[grid_idx], (
                el_indices[grid_idx], f_indices[grid_idx], p_indices[grid_idx])).samples(read)
            aligned_samples.append(samples)
            for selection in _bounded_grid_selections(common_shape, _JOIN_MERGE_BLOCK_CELLS):
                missing_any[selection] |= missing_cells({
                    key: samples[key][selection] for key in ("rcs", "rcs_power") if key in samples})

        keeps = [np.zeros(extent, dtype=bool) for extent in common_shape]
        for selection in _bounded_grid_selections(common_shape, _JOIN_MERGE_BLOCK_CELLS):
            finite = ~missing_any[selection]
            for axis in range(4):
                keeps[axis][selection[axis]] |= finite.any(axis=tuple(i for i in range(4) if i != axis))
        az_keep, el_keep, f_keep, p_keep = keeps

        if not (az_keep.any() and el_keep.any() and f_keep.any() and p_keep.any()):
            raise ValueError("no overlap across one or more axes")

        az_sel = np.where(az_keep)[0]
        el_sel = np.where(el_keep)[0]
        f_sel = np.where(f_keep)[0]
        p_sel = np.where(p_keep)[0]
        az_common = az_common[az_sel]
        el_common = el_common[el_sel]
        f_common = f_common[f_sel]
        p_common = p_common[p_sel]

        overlap_grids = []
        final_common_selection = np.ix_(az_sel, el_sel, f_sel, p_sel)
        final_missing = select_result(missing_any, final_common_selection)
        for grid_index, grid in enumerate(grids):
            source_indices = (
                np.asarray(az_indices[grid_index], dtype=int)[az_sel],
                np.asarray(el_indices[grid_index], dtype=int)[el_sel],
                np.asarray(f_indices[grid_index], dtype=int)[f_sel],
                np.asarray(p_indices[grid_index], dtype=int)[p_sel],
            )
            looks = FilledLooks(grid, source_indices[0], source_indices[1:])
            source_axes = (
                np.asarray(grid.azimuths)[source_indices[0]],
                np.asarray(grid.elevations)[source_indices[1]],
                np.asarray(grid.frequencies)[source_indices[2]],
                np.asarray(grid.polarizations)[source_indices[3]],
            )
            relabeled = not all(
                np.array_equal(source, target)
                for source, target in zip(
                    source_axes, (az_common, el_common, f_common, p_common)
                )
            )
            same_looks = relabeled and period and np.array_equal(source_axes[1], el_common) and bool(
                np.all(np.abs(separation(source_axes[0], az_common, period)) <= 1.0e-9))
            overlap_extra = grid._exact_transform_extra(
                looks.select,
                coordinate_change=("overlap-axis-relabel" if relabeled else None),
                line_expansion_looks=(az_common, el_common) if same_looks else None,
            )
            samples = {
                key: select_result(value, final_common_selection)
                if key in {"rcs", "rcs_power", "rcs_phase"} else value
                for key, value in aligned_samples[grid_index].items()
            }
            for selection in _bounded_grid_selections(final_missing.shape, _JOIN_MERGE_BLOCK_CELLS):
                missing = final_missing[selection]
                for raw_key in grid._RAW_AMPLITUDE_EXTRA_KEYS:
                    if raw_key in overlap_extra:
                        overlap_extra[raw_key][selection][missing] = np.nan
                if "rcs" in samples:
                    samples["rcs"][selection][missing] = np.nan + 1j * np.nan
                else:
                    samples["rcs_power"][selection][missing] = np.nan
                    if "rcs_phase" in samples:
                        samples["rcs_phase"][selection][missing] = np.nan
            overlap_grids.append(
                cls(
                    az_common,
                    el_common,
                    f_common,
                    p_common,
                    **samples,
                    rcs_domain="power_phase",
                    source_path=grid.source_path,
                    history=grid.history,
                    units=dict(grid.units),
                    extra=overlap_extra,
                    _adopt_clean_arrays=_ADOPT_CLEAN_ARRAYS_TOKEN,
                )
            )

        return overlap_grids
