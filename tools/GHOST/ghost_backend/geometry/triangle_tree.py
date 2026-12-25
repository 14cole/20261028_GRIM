"""Box tree over triangles, searched for many queries at once.

The searches only discard triangles that cannot matter. Callers apply their own
exact distance or intersection test to the pairs that come back, so the tree
never changes an answer.
"""
import numpy as np

# Search this many (query, box) pairs at once, unless one query needs more.
_PAIR_LIMIT = 1 << 17
_QUERY_BLOCK = 2048


def morton_codes(centres):
    """30-bit codes that put nearby triangles next to each other."""
    low = centres.min(axis=0)
    span = centres.max(axis=0) - low
    scaled = np.clip((centres - low) / np.where(span > 0.0, span, 1.0), 0.0, 1.0)
    cells = np.floor(scaled * 1023.0).astype(np.uint64)

    def spread(value):
        for shift, mask in ((16, 0x30000ff), (8, 0x300f00f), (4, 0x30c30c3), (2, 0x9249249)):
            value = (value | (value << np.uint64(shift))) & np.uint64(mask)
        return value

    return (spread(cells[:, 0]) | (spread(cells[:, 1]) << np.uint64(1))
            | (spread(cells[:, 2]) << np.uint64(2)))


class TriangleTree:
    """Complete binary tree of axis-aligned boxes, one triangle per leaf.

    Node ``i`` has children ``2i`` and ``2i + 1``. Searches yield ``(query,
    triangle)`` index pairs, in query order.
    """

    def __init__(self, triangles):
        count = len(triangles)
        self.order = np.argsort(morton_codes(triangles.mean(axis=1)), kind="stable")
        self.base = 1 << (count - 1).bit_length()
        # Unused nodes stay NaN, which fails every box test.
        self.low = np.full((2 * self.base, 3), np.nan)
        self.high = np.full((2 * self.base, 3), np.nan)
        self.low[self.base:self.base + count] = triangles.min(axis=1)[self.order]
        self.high[self.base:self.base + count] = triangles.max(axis=1)[self.order]
        level = self.base // 2
        while level:
            for box, merge in ((self.low, np.fmin), (self.high, np.fmax)):
                box[level:2 * level] = merge(box[2 * level:4 * level:2],
                                             box[2 * level + 1:4 * level:2])
            level //= 2

    def _search(self, count, keep, cancel_check=None):
        blocks = [(start, min(start + _QUERY_BLOCK, count))
                  for start in range(0, count, _QUERY_BLOCK)][::-1]
        while blocks:
            if cancel_check is not None and cancel_check():
                raise InterruptedError("Surface search canceled.")
            start, stop = blocks.pop()
            queries = np.arange(start, stop)
            nodes = np.ones(len(queries), dtype=np.intp)
            while True:
                kept = np.flatnonzero(keep(queries, nodes))
                queries, nodes = queries[kept], nodes[kept]
                if not len(nodes):
                    break
                if nodes[0] >= self.base:
                    yield queries, self.order[nodes - self.base]
                    break
                if 2 * len(nodes) > _PAIR_LIMIT and stop - start > 1:
                    # Too many boxes at once: do each half on its own.
                    middle = (start + stop) // 2
                    blocks += [(middle, stop), (start, middle)]
                    break
                queries = np.repeat(queries, 2)
                nodes = np.repeat(2 * nodes, 2)
                nodes[1::2] += 1

    def within(self, points, limits, cancel_check=None):
        """Triangles whose box lies within each point's distance limit."""
        limit_squared = np.square(limits)

        def keep(queries, nodes):
            position = points.take(queries, axis=0)
            gap = np.maximum(self.low.take(nodes, axis=0) - position,
                             position - self.high.take(nodes, axis=0))
            np.maximum(gap, 0.0, out=gap)
            return np.einsum("ij,ij->i", gap, gap) <= limit_squared[queries]

        return self._search(len(points), keep, cancel_check)

    def swept(self, starts, deltas, directions, minimum, tolerance, cancel_check=None):
        """Triangles whose box is met by rays leaving ``starts + s*deltas``, 0<=s<=1.

        Each query has its own ray direction. Boxes that end before the distance
        ``minimum``, given per query, are skipped; ``tolerance`` widens every box.
        """
        # A ray parallel to a face gets a huge rate instead of an infinite one: the
        # box then spans all distances if the ray runs inside it and none if not.
        rate = 1.0 / np.where(np.abs(directions) < 1e-15, 1e-300, directions)
        upper = starts + np.maximum(deltas, 0.0) + tolerance
        lower = starts + np.minimum(deltas, 0.0) - tolerance

        def keep(queries, nodes):
            scale = rate.take(queries, axis=0)
            with np.errstate(over="ignore"):
                first = (self.low.take(nodes, axis=0) - upper.take(queries, axis=0)) * scale
                second = (self.high.take(nodes, axis=0) - lower.take(queries, axis=0)) * scale
            near, far = np.minimum(first, second), np.maximum(first, second)
            enter = np.maximum(np.maximum(near[:, 0], near[:, 1]), near[:, 2])
            leave = np.minimum(np.minimum(far[:, 0], far[:, 1]), far[:, 2])
            return leave >= np.maximum(enter, minimum.take(queries))

        return self._search(len(starts), keep, cancel_check)
