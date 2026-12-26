"""How often GHOST's own random check would reject one compressed matrix.

    python acceptance.py airfoil 8 --seeds 60      # about six minutes

GHOST accepts a hierarchical (Compressed) matrix after measuring its error on
rows drawn with a fresh random seed. This builds the matrix once, as a normal
Compressed solve does, and repeats only that check with fixed seeds.
"""
import argparse
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pipeline
from ghost_backend.compressed import hmatrix


class _Done(BaseException):
    pass


def check(geometry, frequency, seeds):
    """Array (seed, polarization, [largest row error, rejected])."""
    original, found = hmatrix._sample, []

    def sample(oracle, targets, count, *, validation=False):
        if not validation:
            return original(oracle, targets, count)
        for seed in range(1, seeds+1):
            with patch.object(hmatrix.secrets, 'randbits', lambda bits: seed):
                original(oracle, targets, count, validation=True)
            row = []
            for target in targets:
                try:
                    target._validate(); rejected = False
                except hmatrix.HMatrixRejected:
                    rejected = True
                row.append((max(target.sampled_row_error, target.scaled_sampled_row_error), rejected))
            found.append(row)
        raise _Done
    with patch.object(hmatrix, '_sample', sample):
        try:
            pipeline.run(geometry, frequency, 'compressed', 1)
        except _Done:
            pass
    if not found:
        raise RuntimeError('The matrix never reached the random check.')
    return np.array(found)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('geometry'); p.add_argument('frequency', type=float); p.add_argument('--seeds', type=int, default=60)
    a = p.parse_args()
    r = check(a.geometry, a.frequency, a.seeds)
    for k in range(r.shape[1]):
        print('polarization {}: largest sampled error {:.1e} (median) to {:.1e}, limit {:.0e}; rejected {:.0f} of {}'.format(
            k+1, np.median(r[:, k, 0]), r[:, k, 0].max(), hmatrix.OPERATOR_ERROR_LIMIT, r[:, k, 1].sum(), len(r)))
    print('solves that would fall back to tiles: {:.0f} of {}'.format(r[:, :, 1].any(1).sum(), len(r)))
