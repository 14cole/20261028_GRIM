"""Disposable alternatives for GRIM c7edff98. Only the current Python process sees them."""
import contextlib
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"R2"))
import regressions as checks
from regressions import m, np
from GRIM_Backend.po.calculation import joints, coated_skin


class CheckedJoints(joints.Joints):
    """At most one extra vectorized contact query for each straddled cutoff."""

    def as_one(self, edges, wavelengths, in_doubt):
        self.cutoffs = np.unique(np.maximum(0.5 * joints.JOINED * wavelengths, self.level))
        return super().as_one(edges, wavelengths, in_doubt)

    def _narrowed(self, low, high, gap, some, points, into, normals, rise, part):
        # Stock bisection, keeping both bounds. The lower bound was tested and missed.
        while len(some) and (high - low).max() > 0.25 * self.level:
            middle = 0.5 * (low + high)
            on, way = self._covered(points[some] + middle[:, None] * into[some],
                                    into[some], normals[some], rise[some], part[some])
            low, high = np.where(on, low, middle), np.where(on, middle, high)
            gap[some[on]] = way[on]
        # Query the actual cutoff. A hit becomes the new upper bound, including its gap.
        for cutoff in self.cutoffs:
            cross = np.flatnonzero((low < cutoff) & (cutoff < high))
            if not len(cross):
                continue
            i = some[cross]
            on, way = self._covered(points[i] + cutoff * into[i], into[i], normals[i], rise[i], part[i])
            high[cross[on]] = cutoff
            gap[i[on]] = way[on]
        return high


_Base = coated_skin.CoatedEdges


class Grouped(_Base):
    """Only columns with identical zero status on both faces share a grazing grid."""

    def __init__(self, angles, impedance, cancel_check=None):
        z = np.asarray(impedance, complex)
        zero = z == 0.
        group = 2 * zero[0] + zero[1]
        if not len(group) or np.all(group == group[0]):
            super().__init__(angles, z, cancel_check)
            return
        self.impedance, self.metal = z, zero.all(axis=0)
        for key in np.unique(group):
            ix = np.flatnonzero(group == key)
            sub = _Base(angles, z[:, ix], cancel_check)
            if not hasattr(self, 'table'):
                self.angles, self.step = sub.angles, sub.step
                self.table = np.empty((*sub.table.shape[:2], len(group), 2), complex)
            self.table[:, :, ix, :] = sub.table
            del sub


@contextlib.contextmanager
def trial(contact=True, grouping=True):
    with contextlib.ExitStack() as stack:
        if contact:
            stack.enter_context(patch.object(m, "Joints", CheckedJoints))
        if grouping:
            stack.enter_context(patch.object(coated_skin, "CoatedEdges", Grouped))
        yield
