"""Explicit geometry preparation for repeated queries on an immutable mesh."""
import operator

import numpy as np


def _integer_ids(values):
    # Keep mixed Python sequences intact until each item has been checked.
    # NumPy otherwise promotes [1, True] to integers and [1, .5] to floats.
    try:
        items = np.asarray(values, dtype=object)
        if items.ndim != 1:
            raise IndexError('Expected a one-dimensional sequence of node IDs.')
        if any(isinstance(i, (bool, np.bool_)) for i in items):
            raise IndexError('Boolean values are not node IDs.')
        return np.fromiter(map(operator.index, items), np.int64, count=len(items))
    except (TypeError, ValueError, OverflowError) as exc:
        raise IndexError('Node IDs must be integers in range.') from exc


class AssemblyGeometry:
    def __init__(self, mesh):
        self.mesh = mesh
        self.elements = tuple(mesh.elements)
        self.centers = np.asarray([e.center for e in self.elements], float).reshape(-1, 2)
        self.lengths = np.asarray([e.length for e in self.elements], float)
        width = len(self.elements[0].node_ids) if self.elements else 2
        self.node_ids = np.asarray([e.node_ids for e in self.elements], int).reshape(-1, width)
        self.p0 = np.asarray([e.p0 for e in self.elements], float).reshape(-1, 2)
        # Keep the actual endpoint for integration. Reconstructing it as
        # p0 + segment may change a bit near a snapped endpoint.
        self.p1 = np.asarray([e.p1 for e in self.elements], float).reshape(-1, 2)
        self.panel_index = np.asarray([e.panel_index for e in self.elements], np.int64)
        self.segments = np.asarray([e.p1-e.p0 for e in self.elements], float).reshape(-1, 2)
        self.normals = np.asarray([e.normal for e in self.elements], float).reshape(-1, 2)
        if self.elements:
            points = np.asarray([p for e in self.elements for p in (e.p0, e.p1)])
            self.domain_upper = float(np.linalg.norm(np.ptp(points, axis=0)))*(1+1e-12)+1e-12
        else:
            self.domain_upper = 0.
        for array in (self.centers, self.lengths, self.node_ids, self.p0, self.p1, self.panel_index,
                      self.segments, self.normals):
            array.flags.writeable = False

    def elements_touching(self, *node_sets):
        """Element mask of every element with a node in any of the node-id sets.

        A node-to-element incidence built once makes this proportional to the
        query, not to the mesh, for repeated compressed tile queries.
        """
        if not hasattr(self, '_incidence'):
            flat = self.node_ids.reshape(-1)
            order = np.argsort(flat, kind='stable')
            counts = np.bincount(flat, minlength=len(self.mesh.nodes))
            starts = np.r_[0, np.cumsum(counts)]
            elements = order // max(1, self.node_ids.shape[1])
            # Fixed-width incidence for ordinary meshes. Repeating the last
            # entry is exact because the scatter sets a Boolean flag. Keep
            # variable-length ranges for isolated nodes and large junctions.
            if len(counts) and counts.min() > 0 and counts.max() <= 4:
                width = int(counts.max())
                table = np.empty((width, len(counts)), dtype=elements.dtype)
                for j in range(width):
                    table[j] = elements[np.minimum(starts[:-1] + j, starts[1:] - 1)]
                table.flags.writeable = False
                self._incidence = (None, table)
            else:
                self._incidence = (starts, elements)
        starts, elements = self._incidence
        mask = np.zeros(len(self.elements), bool)
        for ids in node_sets:
            # np.asarray drops the mask and would expose hidden node IDs.
            if isinstance(ids, np.ma.MaskedArray):
                raise IndexError('Masked arrays cannot specify node IDs.')
            if not isinstance(ids, np.ndarray) or ids.dtype.kind == 'O':
                ids = _integer_ids(ids)
            if ids.ndim != 1 or (ids.size and ids.dtype.kind not in 'iu'):
                raise IndexError('Expected a one-dimensional array of integer node IDs.')
            if not ids.size:
                continue
            if ids.dtype != np.int64:
                # Widen narrow integers before computing ids + 1 below.
                ids = np.asarray(ids, dtype=np.int64)
            # Negative IDs would wrap to a different node when indexing the table.
            if ids.min() < 0:
                raise IndexError('Node IDs must be nonnegative.')
            if starts is None:
                for neighbors in elements:
                    mask[neighbors[ids]] = True
                continue
            lo, hi = starts[ids], starts[ids + 1]
            lengths = hi - lo
            total = int(lengths.sum())
            if total:
                positions = np.repeat(lo - np.r_[0, np.cumsum(lengths)[:-1]], lengths) + np.arange(total)
                mask[elements[positions]] = True
        return mask

    def validate(self, mesh):
        if mesh is not self.mesh or len(mesh.elements) != len(self.elements):
            raise ValueError('Prepared assembly geometry belongs to another mesh.')
