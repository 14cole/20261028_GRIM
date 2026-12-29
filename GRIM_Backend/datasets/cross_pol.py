"""The V direction in which a dataset stores its cross-pol samples.

GHOST, SENTRi and the Assembly builder store V toward decreasing elevation;
GRIM's conic conversion stores it toward increasing elevation. H is the same in
both, so VV and HH agree, and VH and HV have opposite signs. Two such datasets
must be brought to one direction before their samples are combined.
Operations that combine samples channel by channel also match the channels of
their inputs by name here, because files store them in different orders, and
use only those that all inputs have: a PO result has no HV, a SENTRi file has.
"""
from __future__ import annotations

import copy
import json
import warnings

import numpy as np

from GRIM_Backend.datasets.constants import CONIC_VH_BASIS_CONVENTION
from GRIM_Backend.datasets.operations import operation_remark
from GRIM_Backend.datasets.phase_centers import record_phase_centers

_CROSS_POL_LABELS = ("HV", "VH")
_V_DOWN_BASES = frozenset({"earth v/h", "radar earth-frame v/h", "vv/hh/vh"})
_CONVENTIONS = "coherent_source_conventions_json"


def cross_pol_labels(grid) -> list[str]:
    return [
        str(label)
        for label in np.asarray(grid.polarizations).ravel()
        if str(label).strip().upper() in _CROSS_POL_LABELS
    ]


def basis_v_direction(basis) -> str | None:
    """The V direction of a stored basis text: "up", "down", or None if it is not recognized."""
    text = " ".join(str(basis or "").split()).casefold()
    if text == CONIC_VH_BASIS_CONVENTION.casefold():
        return "up"
    return "down" if text in _V_DOWN_BASES else None


def v_direction(grid) -> str | None:
    """"up", "down", or None without a recognized declaration."""
    return basis_v_direction(grid._declared_scalar_metadata("polarization_basis"))


def canonical_basis(basis) -> str:
    """Equal for texts that word the same basis differently."""
    return basis_v_direction(basis) or " ".join(str(basis or "").split()).casefold()


def _cross_pol_indices(grid) -> list[int]:
    return [index for index, label in enumerate(np.asarray(grid.polarizations).ravel())
            if str(label).strip().upper() in _CROSS_POL_LABELS]


def _declare_basis(grid, basis, extra) -> tuple[dict, dict]:
    units = copy.deepcopy(grid.units or {})
    if "polarization_basis" in units:
        units["polarization_basis"] = basis
    return units, {**extra, "polarization_basis": basis}


def with_polarization_basis(grid, basis):
    """The same field in the V/H basis whose V points the other way.

    A ratio of two fields stays as it is: the signs of both cancel in it.
    """

    cross = _cross_pol_indices(grid) if has_signed_cross_pol(grid) else []
    samples = grid._sample_kwargs()
    extra = grid._exact_transform_extra(preserve_all=True)
    for values in (
        samples.get("rcs"), extra.get("rcs_amp_real"), extra.get("rcs_amp_imag")
    ):
        if values is not None:
            for index in cross:
                np.negative(values[..., index], out=values[..., index])
    phase = samples.get("rcs_phase")
    if phase is not None:
        for index in cross:
            turned = phase[..., index]
            phase[..., index] = np.where(turned > 0, turned - np.pi, turned + np.pi)
    units, extra = _declare_basis(grid, basis, extra)
    return grid._new_grid(
        grid.azimuths,
        grid.elevations,
        grid.frequencies,
        grid.polarizations,
        **samples,
        rcs_domain="power_phase",
        units=units,
        extra=extra,
        _adopt_clean_arrays=True,
    )


def has_signed_cross_pol(grid) -> bool:
    """Whether VH or HV shows the V direction: not in a ratio, where it cancels, nor without phase."""
    return (bool(cross_pol_labels(grid)) and grid.linear_quantity() != "power_ratio"
            and grid.phase_coverage() != "none")


def opposite_v_directions(grids, directions, *, side_by_side=False) -> tuple[int | None, list[int], list[int]]:
    """The first input that declares V, those opposite to it, and undeclared ones.

    Undeclared inputs count only where they matter: beside data with V toward
    increasing elevation. Nothing is reported unless two inputs hold cross-pol
    samples whose sign shows the direction of V. ``side_by_side`` is for results
    that keep the channels of all inputs under the first one's basis: one such
    input is enough.
    """

    if "up" not in directions:
        return None, [], []
    has_cross = [has_signed_cross_pol(grid) for grid in grids]
    if sum(has_cross) < (1 if side_by_side else 2):
        return None, [], []
    first = next(index for index, value in enumerate(directions) if value)
    return (
        first,
        [index for index, value in enumerate(directions)
         if value is not None and value != directions[first]],
        [index for index, value in enumerate(directions)
         if value is None and has_cross[index]],
    )


def _source_basis(grid) -> str | None:
    """The declared basis, or for a combined result the one its inputs had.

    A result names no basis when its inputs word the same direction
    differently, or when one of them names none.
    """

    declared = grid._declared_scalar_metadata("polarization_basis")
    if declared:
        return declared
    recorded = grid._coherent_source_convention_values("polarization_basis")
    return recorded[0] if len({basis_v_direction(value) for value in recorded}) == 1 else None


def _sign_notes(grids, names, first, opposite, undeclared) -> list[str]:
    names = names or [f"input {index}" for index in range(1, len(grids) + 1)]
    opposite = [index for index in opposite if has_signed_cross_pol(grids[index])]
    notes = []
    if opposite:
        several = len(opposite) > 1
        notes.append(
            ", ".join(names[index] for index in opposite)
            + f" store{'' if several else 's'} V in the opposite direction from "
            f"{names[first]}; the sign of {'their' if several else 'its'} VH/HV "
            "was changed (VV and HH are unaffected)"
        )
    if undeclared:
        notes.append(
            "check the sign of VH/HV: no recognized V/H basis is stored in "
            + ", ".join(names[index] for index in undeclared)
            + ", and another input uses GRIM's conic basis, whose V is opposite "
            "to that of GHOST and SENTRi"
        )
    return notes


def common_channels(grids) -> list[str]:
    """The channels that all inputs have, in the order of the first one."""

    first, *others = stored = [grid.polarizations.tolist() for grid in grids]
    channels = [channel for channel in first if all(channel in own for own in others)]
    if not channels:
        raise ValueError("the datasets have no channel in common: "
                         + " | ".join(dict.fromkeys(", ".join(own) for own in stored)))
    return channels


def left_out_channels(grids, names=None) -> str:
    """The channels that only some inputs have, and which inputs lack them; "" if there are none."""

    names = names or [f"input {index}" for index in range(1, len(grids) + 1)]
    stored = [grid.polarizations.tolist() for grid in grids]
    lacking = {}
    for channel in dict.fromkeys(channel for own in stored for channel in own):
        without = tuple(name for name, own in zip(names, stored) if channel not in own)
        if without:
            lacking.setdefault(without, []).append(channel)
    return "; ".join(
        f"{', '.join(channels)} (not in "
        + (", ".join(without) if len(without) <= 3 else f"{len(without)} of {len(grids)} inputs") + ")"
        for without, channels in lacking.items())


def channels_to_combine(grids) -> list[str]:
    """The channels of a result whose inputs are combined channel by channel."""

    channels = common_channels(grids)
    left_out = left_out_channels(grids)
    if left_out:
        operation_remark(channels_left_out=left_out)
        warnings.warn(f"Only {', '.join(channels)} combined; left out {left_out}.", UserWarning, stacklevel=3)
    return channels


def _opposite_inputs(grids, bases, side_by_side):
    # A channel that is left out needs no sign.
    if not side_by_side and not set(_CROSS_POL_LABELS).intersection(common_channels(grids)):
        return None, [], []
    return opposite_v_directions(
        grids, [basis_v_direction(basis) for basis in bases], side_by_side=side_by_side)


def cross_pol_sign_notes(grids, names=None, *, side_by_side=False) -> list[str]:
    """What combining these datasets does about opposite V directions."""

    names = None if names is None else [f"'{name}'" for name in names]
    bases = [_source_basis(grid) for grid in grids]
    return _sign_notes(grids, names, *_opposite_inputs(grids, bases, side_by_side))


def inputs_with_opposite_v(grids, names=None, *, side_by_side=False) -> tuple[str | None, list[int]]:
    """The basis that a result of these inputs has, and the inputs with V opposite to it.

    An operation that calls this has to change the sign of their VH and HV. The
    change, and an undeclared basis that may need one, are recorded with it.
    """

    bases = [_source_basis(grid) for grid in grids]
    first, opposite, undeclared = _opposite_inputs(grids, bases, side_by_side)
    notes = _sign_notes(grids, names, first, opposite, undeclared)
    if notes:
        operation_remark(cross_pol_sign="; ".join(notes))
    return (None if first is None else bases[first]), opposite


class MatchedInput:
    """An input of an operation, read block by block the way its result stores samples.

    ``grid`` is the input itself. ``labels`` is what the metadata of the result
    derive from: the input, or a grid that declares the changed basis and has
    no samples. With ``channels``, blocks have only these, in that order. The
    sign of VH and HV and the order are changed in each block that is read, so
    a changed copy of the whole input is never in memory. ``shape`` is that of
    the result.
    """

    def __init__(self, grid, basis=None, channels=None):
        self.grid = self.labels = grid
        self.polarizations = grid.polarizations if channels is None else np.asarray(channels)
        self.shape = (*grid.shape[:3], len(self.polarizations))
        self._turned = np.zeros(len(grid.polarizations), dtype=bool)
        self._order = None
        if basis is not None:
            self.labels = _labels_with_basis(grid, basis)
            self._turned[_cross_pol_indices(grid)] = True
        if channels is not None and not np.array_equal(channels, grid.polarizations):
            own = grid.polarizations.tolist()
            self._order = np.array([own.index(channel) for channel in channels])
            self._turned = self._turned[self._order]

    def _own(self, selection):
        """Where the input itself stores a block of the result."""
        return selection if self._order is None else (*selection[:3], self._order[selection[3]])

    def stored(self, selection):
        """One block of the stored complex samples, in whatever normalization they have."""
        return self.turned(self.grid._complex[self._own(selection)], selection)

    def power(self, selection):
        """One block of linear power, which has no V direction."""
        return self.grid.power_slice(self._own(selection))

    def turned(self, values, selection):
        """One block of the field, or of its real or imaginary part, with the sign changed."""
        channels = self._turned[selection[3]]
        if channels.any():
            values = np.array(values)  # not in place: it may be a view of the input
            values[..., channels] = -values[..., channels]
        return values

    def turned_phase(self, phase, selection):
        channels = self._turned[selection[3]]
        if channels.any():
            phase = np.array(phase)
            turned = phase[..., channels]
            phase[..., channels] = np.where(turned > 0, turned - np.pi, turned + np.pi)
        return phase

    def reader(self, **options):
        """The input's bounded complex reader, with the sign and the channel order changed."""
        read, *properties = self.grid._bounded_complex_slice_reader(**options)
        return (lambda selection: self.turned(read(self._own(selection)), selection), *properties)


def _labels_with_basis(grid, basis):
    units, extra = _declare_basis(grid, basis, {
        key: value for key, value in (grid.extra or {}).items()
        if key not in grid._RAW_AMPLITUDE_EXTRA_KEYS})
    if _CONVENTIONS in extra:
        # It lists what the inputs declared; the samples no longer have that.
        record = json.loads(str(np.asarray(extra[_CONVENTIONS]).reshape(()).item()))
        if "polarization_basis" in record.get("declared_values", {}):
            record["declared_values"]["polarization_basis"] = [basis]
            extra[_CONVENTIONS] = json.dumps(
                record, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return grid._new_grid(
        grid.azimuths, grid.elevations, grid.frequencies, grid.polarizations,
        np.broadcast_to(np.complex64(complex(np.nan, np.nan)), grid.shape),
        units=units, extra=extra, _adopt_clean_arrays=True,
    )


def matched_inputs(grids, *, side_by_side=False) -> list[MatchedInput]:
    """Read all inputs in one V direction: the channels that all have, in the order of the first one.

    With ``side_by_side`` the operation places the channels itself, and every
    input is read in its own order. It also has to call ``record_phase_centers``
    itself if samples of several inputs keep their phase in the result.
    """

    grids = list(grids)
    if not side_by_side:
        record_phase_centers(grids)
    basis, opposite = inputs_with_opposite_v(grids, side_by_side=side_by_side)
    channels = None if side_by_side else channels_to_combine(grids)
    return [MatchedInput(grid, basis if index in opposite else None, channels)
            for index, grid in enumerate(grids)]


def power_inputs(grids) -> list[MatchedInput]:
    """Read the power of all inputs: the channels that all have, in the order of the first one."""

    channels = channels_to_combine(grids)
    return [MatchedInput(grid, channels=channels) for grid in grids]
