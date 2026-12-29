"""Array evaluation of inverse-design and thickness grids for PEC reflection.

Neighboring grid designs share their lower layers. Each block evaluates those
layers once and broadcasts them under every choice above, instead of cascading
one complete stack per design. The slab matrices and cached wave terms are the
ones used by ``compute_metal_loss_db_many``.
"""
from __future__ import annotations

import numpy as np

from .compute import (CANCEL_DECAY, INCH_TO_M, _scaled_layer_matrix_many, ambient_wave_impedance,
                      lossless_decay, refuse_cancelled_decay)
from .inverse_workflow import StopInverseSearch
from .requirements import requirement_gap

# Complex samples per working array: about 1 MB, so blocks stay in CPU cache.
BLOCK_SAMPLES = 65_536
# Reflection samples per block, bounding the wait for progress, Stop and
# recovery saves when there are many angles or tolerance cases.
BLOCK_RESPONSES = 4_000_000
_MIN_BLOCK_DESIGNS = 64
# Layers between rescaling p and q. Each conductive layer or sheet multiplies
# them by up to about 1e9, so long stacks would overflow without it.
_RESCALE_LAYERS = 4


class InverseGridKernel:
    """Score consecutive designs of a ``DesignGrid`` in ``grid.design`` order."""

    def __init__(self, grid, frequencies, angles, polarizations, scales, wave_terms):
        """``wave_terms(pol, angle, eps_scale, mu_scale)`` returns prepared terms."""
        self.grid = grid
        self.frequencies = frequencies
        self.nf = len(frequencies)
        self.scales = list(scales)
        self.nominal = next((i for i, scale in enumerate(self.scales)
                             if all(abs(v - 1.0) < 1e-12 for v in scale)), 0)
        self.conditions = [(ambient_wave_impedance(angle, pol),
                            [wave_terms(pol, angle, e, m) for _t, e, m in self.scales])
                           for pol in polarizations for angle in angles]
        responses = self.nf * len(self.scales) * len(self.conditions)
        self.block_designs = max(1, min(
            BLOCK_SAMPLES // self.nf,
            max(_MIN_BLOCK_DESIGNS, BLOCK_RESPONSES // responses)))
        # Layers below ``split`` vary completely inside every block. The split
        # layer contributes ``chunk`` consecutive choices; those above are fixed.
        self.stride = 1
        self.split = len(grid.axes) - 1
        while self.split > 0 and self.stride * grid.axes[self.split].count <= self.block_designs:
            self.stride *= grid.axes[self.split].count
            self.split -= 1
        self.chunk = max(1, self.block_designs // self.stride)
        self.lower_values = [self._values(layer, 0, grid.axes[layer].count)
                             for layer in range(self.split + 1, len(grid.axes))]

    def _values(self, layer, first, stop):
        """Allowed thicknesses in meters, or sheet resistances, as a column."""
        axis = self.grid.axes[layer]
        values = np.array([axis.value(i) for i in range(first, stop)])[:, None]
        return values if self.grid.kinds[layer] == 'rs' else values * INCH_TO_M

    def _block(self, index):
        """Return the first design and every layer's values for ``index``'s block."""
        above, within = divmod(index, self.stride * self.grid.axes[self.split].count)
        first = within // self.stride // self.chunk * self.chunk
        stop = min(first + self.chunk, self.grid.axes[self.split].count)
        start = index - within + first * self.stride
        values = [self._values(self.split, first, stop), *self.lower_values]
        for layer in range(self.split - 1, -1, -1):
            above, choice = divmod(above, self.grid.axes[layer].count)
            values.insert(0, self._values(layer, choice, choice + 1))
        return start, values

    def _reflection_db(self, z0, terms, thickness_scale, values):
        """PEC-backed |Gamma| in dB for every design in a block, by frequency."""
        # The input impedance is z0*p/q. Keeping the pair avoids dividing by a
        # vanishing q at a quarter-wave resonance.
        p = np.zeros((1, self.nf), dtype=complex)
        q = np.ones((1, self.nf), dtype=complex)
        self._refuse_cancelled_decay(z0, terms, thickness_scale, values)
        layers = zip(reversed(self.grid.kinds), reversed(terms), reversed(values))
        for done, (kind, term, value) in enumerate(layers, start=1):
            # (choices, 1, frequency) against (1, designs below, frequency)
            if kind == 'rs':
                q = p * (z0 / value)[:, None] + q
                p = np.broadcast_to(p, q.shape)
            else:
                a, b, c, _scale = _scaled_layer_matrix_many(
                    term.upper, term.lower, term[1], value * thickness_scale)
                a, b, c = a[:, None], (b / z0)[:, None], (c * z0)[:, None]
                p, q = a * p + b * q, c * p + a * q
            p, q = p.reshape(-1, self.nf), q.reshape(-1, self.nf)
            if done % _RESCALE_LAYERS == 0:  # only p/q matters
                size = np.maximum(np.abs(p), np.abs(q))
                p, q = p / size, q / size
        reflected, incident = p - q, p + q
        with np.errstate(divide='ignore', invalid='ignore'):
            power = ((reflected.real**2 + reflected.imag**2)
                     / (incident.real**2 + incident.imag**2))
        if not np.all(np.isfinite(power)):
            raise ValueError('A design in the grid produced nonfinite reflection.')
        return 10.0 * np.log10(np.maximum(power, 1e-30))

    def _refuse_cancelled_decay(self, z0, terms, thickness_scale, values):
        bulk = [kind != 'rs' for kind in self.grid.kinds]
        if sum(lossless_decay(term[1]) * float(value.max()) * thickness_scale
               for is_bulk, term, value in zip(bulk, terms, values) if is_bulk) <= CANCEL_DECAY:
            return
        # One row per design of the block, in the order of the grid.
        rows = [column.reshape(-1, 1) for column in np.meshgrid(*values, indexing='ij')]
        refuse_cancelled_decay(self.frequencies, [
            _scaled_layer_matrix_many(term.upper, term.lower, term[1], row * thickness_scale) if is_bulk else None
            for is_bulk, term, row in zip(bulk, terms, rows)], rows, (0.0,), z0)

    def block_reflection(self, index, check_stop):
        """Return the block's first design and dB reflection for ``index``'s block.

        The array is (design, condition, tolerance case, frequency), with
        conditions ordered by polarization and then angle.
        """
        start, values = self._block(index)
        designs = int(np.prod([len(v) for v in values]))
        loss_db = np.empty((designs, len(self.conditions), len(self.scales), self.nf))
        for condition, (z0, terms_by_scale) in enumerate(self.conditions):
            for case, ((thickness_scale, _e, _m), terms) in enumerate(zip(self.scales, terms_by_scale)):
                check_stop()
                loss_db[:, condition, case] = self._reflection_db(z0, terms, thickness_scale, values)
        return start, loss_db

    def score(self, index, score_mode, requirement_db, stop_requested):
        """Return score rows from ``index`` to the end of its block.

        Columns: score, nominal mean, worst mean, average mean, best mean.
        """
        start, values = self._block(index)
        designs = int(np.prod([len(v) for v in values]))
        total = np.zeros((designs, len(self.scales)))
        worst = np.full(designs, -np.inf)
        for z0, terms_by_scale in self.conditions:
            for case, ((thickness_scale, _e, _m), terms) in enumerate(zip(self.scales, terms_by_scale)):
                if stop_requested():
                    raise StopInverseSearch()
                loss_db = self._reflection_db(z0, terms, thickness_scale, values)
                total[:, case] += loss_db.sum(axis=1)
                np.maximum(worst, loss_db.max(axis=1), out=worst)
        means = total / (self.nf * len(self.conditions))
        rows = np.column_stack((np.zeros(designs), means[:, self.nominal], means.max(axis=1),
                                means.mean(axis=1), means.min(axis=1)))
        if requirement_db is not None:
            rows[:, 0] = [requirement_gap(requirement_db, value) for value in worst]
        else:
            rows[:, 0] = rows[:, 2 if 'worst' in score_mode.lower() else 3]
        return rows[index - start:]
