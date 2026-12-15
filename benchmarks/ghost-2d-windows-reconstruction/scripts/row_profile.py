"""Concentration of the dense discrepancy on fixed direct-compressed VV and HH vectors.

Uses the same 1-norm and the same row and column scaling as the reference.
This reads precomputed arrays, never solves for a new vector.
"""

import numpy as np
from common import load, write


def record(path, factor, first, xx, b, exact, retained, dense_errors, y):
    rows, cols, norm = factor._condition_scaling
    assert np.isfinite(norm) and norm > 0 and np.all(rows > 0) and np.all(cols > 0)
    existing = load(path) if path.exists() else []
    assert len(existing) == first
    for i in range(0, xx.shape[1], 16):
        factor.checkpoint()
        sl = slice(i, i + 16)
        den = norm * np.sum(abs(xx[:, sl]) * cols[:, None], axis=0) + np.sum(
            abs(b[:, sl]) / rows[:, None], axis=0
        )
        assert np.isfinite(den).all() and np.all(den > 0)
        phys, equil = factor.backward_errors_by_column(xx[:, sl], b[:, sl], exact[:, sl])
        np.testing.assert_allclose(equil, dense_errors[sl], rtol=1e-12, atol=0)
        nref = np.linalg.norm(y[:, sl], axis=0)
        assert np.all(nref > 0)
        relative = np.linalg.norm(xx[:, sl] - y[:, sl], axis=0) / nref
        assert np.isfinite(relative).all()
        difference = exact[:, sl] - retained[:, sl]
        full = abs(exact[:, sl]) / rows[:, None]
        kept = abs(retained[:, sl]) / rows[:, None]
        discrepancy = abs(difference) / rows[:, None]
        np.testing.assert_allclose(full.sum(axis=0) / den, dense_errors[sl], rtol=1e-12, atol=0)
        for j in range(len(den)):

            def concentration(x):
                mass = x.sum()
                if not mass:
                    return -1, 0.0, 0, 0
                sorted_values = np.sort(x)[::-1]
                cumulative = np.cumsum(sorted_values)
                q50, q90 = 1 + np.searchsorted(cumulative, np.array([0.5, 0.9]) * mass)
                return int(x.argmax()), float(x.max() / mass), int(q50), int(q90)

            row, share, n50, n90 = concentration(discrepancy[:, j])
            dense_row, dense_share, dense50, dense90 = concentration(full[:, j])
            existing.append(
                dict(
                    angle=first + i + j,
                    n=len(rows),
                    physical=float(phys[j]),
                    equilibrated=float(dense_errors[i + j]),
                    relative_x_L2=float(relative[j]),
                    equil_den=float(den[j]),
                    dense=float(full[:, j].sum() / den[j]),
                    retained=float(kept[:, j].sum() / den[j]),
                    discrepancy=float(discrepancy[:, j].sum() / den[j]),
                    dense_row=dense_row,
                    dense_share=dense_share,
                    dense_n50=dense50,
                    dense_n90=dense90,
                    discrepancy_row=row,
                    discrepancy_share=share,
                    discrepancy_n50=n50,
                    discrepancy_n90=n90,
                )
            )
    from norm_check import save

    save(path, first, exact)
    write(path, existing)
