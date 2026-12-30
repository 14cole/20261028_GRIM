"""Polar axes on which curves stay at their levels when the scale changes."""
import numpy as np
from matplotlib.projections.polar import PolarAxes


class GrimPolarAxes(PolarAxes):
    class PolarTransform(PolarAxes.PolarTransform):
        # Matplotlib keeps the places of a curve's samples, but doesn't work them out again for a new smallest level.
        pass_through = True

        def _invalidate_internal(self, level, invalidating_node):
            super()._invalidate_internal(self._INVALID_FULL, invalidating_node)

        def transform_path_non_affine(self, path):
            """Curves and bands run to the center where they are below the smallest level.

            Matplotlib leaves such samples out, and with them a peak between two of them. Markers there stay hidden.
            """
            smallest, level = self._axis.get_rorigin(), path.vertices[:, 1]
            below = np.isfinite(level) & ((level - smallest) * self._axis.get_rsign() < 0)
            if below.any():
                path = path.deepcopy()
                path.vertices[below, 1] = smallest
            return super().transform_path_non_affine(path)
