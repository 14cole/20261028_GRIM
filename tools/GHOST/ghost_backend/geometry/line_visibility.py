"""Triangle-exact geometric visibility along straight line pieces.

For a fixed look, ray/triangle barycentric coordinates and ray distance are
affine in position along a line. Clipping those inequalities finds shadow
intervals, including arbitrarily short intervals missed by point sampling.
"""
import numpy as np


def skin_height_along_pieces(starts, ends, normals, parameters, skin_points,
                             skin_normals, breaks):
    """Highest skin along each straight line piece, measured from the piece.

    A line on a curved, faceted skin runs slightly below the facets between its
    ends. Traced from there, the facet it lies on would shadow it, so each piece
    is lifted along its normal by the height returned here before tracing.

    One straight segment is described by ``starts``/``ends``, its increasing
    sample ``parameters`` (0 to 1), and the nearest skin point and facet normal
    at every sample. ``breaks`` holds the piece boundaries (0 to 1) and
    ``normals`` the unit normal of each piece. Between two samples the skin is
    bounded by the two sampled facet planes, so a ridge between samples counts.

    Returns ``(highest, lowest)``: signed heights along each piece's normal.
    """
    start, end = np.asarray(starts, float), np.asarray(ends, float)
    normals = np.asarray(normals, float)
    t = np.asarray(parameters, float)
    points, facets = np.asarray(skin_points, float), np.asarray(skin_normals, float)
    breaks = np.asarray(breaks, float)
    # Split at both the samples and the piece boundaries.
    cuts = np.unique(np.concatenate([t, breaks]))
    cuts = cuts[np.concatenate([[True], np.diff(cuts) > 1e-12])]
    cuts[0], cuts[-1] = 0.0, 1.0
    low, high = cuts[:-1], cuts[1:]
    middle = 0.5 * (low + high)
    piece = np.clip(np.searchsorted(breaks, middle, side="right") - 1, 0, len(normals) - 1)
    left = np.clip(np.searchsorted(t, middle, side="right") - 1, 0, len(t) - 2)
    n = normals[piece]

    def plane_height(sample):
        """Height of one sampled facet plane at both ends of every interval."""
        facet, point = facets[sample], points[sample]
        along = np.sum(facet * n, axis=1)
        steep = np.abs(along) < 0.2     # nearly parallel to the normal: use the point
        divisor = np.where(steep, 1.0, along)
        result = []
        for at in (low, high):
            position = start + (end - start) * at[:, None]
            offset = point - position
            flat = point - (start + (end - start) * t[sample][:, None])
            result.append(np.where(steep, np.sum(flat * n, axis=1),
                                   np.sum(offset * facet, axis=1) / divisor))
        return result

    a_low, a_high = plane_height(left)
    b_low, b_high = plane_height(left + 1)
    first, last = a_low - b_low, a_high - b_high
    ridge = (first < 0.0) & (last > 0.0)
    # Convex skin lies under both planes: it peaks where they cross, or at an end
    # where the skin falls away from it. A valley follows the higher plane.
    share = np.where(ridge, first / np.where(ridge, first - last, 1.0), 0.0)
    crest = np.maximum(a_low + share * (a_high - a_low), np.maximum(a_low, b_high))
    top = np.where(ridge, crest, np.maximum(np.maximum(a_low, b_low),
                                            np.maximum(a_high, b_high)))
    # Where the planes do not cross inside the interval, each is trusted only
    # at its own sample.
    apart = ~ridge & (first * last > 0.0)
    top = np.where(apart, np.maximum(a_low, b_high), top)
    bottom = np.where(ridge, np.minimum(a_low, b_high),
                      np.where(apart, np.minimum(a_low, b_high),
                               np.minimum(np.maximum(a_low, b_low), np.maximum(a_high, b_high))))
    highest = np.full(len(normals), -np.inf)
    lowest = np.full(len(normals), np.inf)
    np.maximum.at(highest, piece, top)
    np.minimum.at(lowest, piece, bottom)
    return highest, lowest


class LineVisibility:
    """Visible parts of straight line pieces, for every look.

    Nearly every piece is wholly visible or wholly hidden from a look, which
    takes one bit. Only pieces that a shadow edge crosses store intervals, so
    a full look grid stays small and is traced once for all frequencies.
    """

    def __init__(self, shape, whole, looks, pieces, low, high):
        self.shape = shape                  # (pieces, looks)
        self._whole = whole                 # packed bits, one row per look
        self._pieces, self._low, self._high = pieces, low, high
        self._first = np.searchsorted(looks, np.arange(shape[1] + 1))
        self._looks = looks

    @property
    def nbytes(self):
        return sum(array.nbytes for array in (
            self._whole, self._looks, self._pieces, self._low, self._high, self._first))

    def looks(self, start, stop):
        """``(whole, pieces, columns, low, high)`` for looks start to stop.

        ``whole[piece, column]`` marks fully visible pieces. The other arrays
        list visible intervals, as fractions of the piece, of the partly
        visible ones. Pieces in neither are hidden or face away.
        """
        whole = np.unpackbits(self._whole[start:stop], axis=1, count=self.shape[0],
                              bitorder="little").astype(bool).T
        part = slice(self._first[start], self._first[stop])
        return (whole, self._pieces[part], self._looks[part] - start,
                self._low[part], self._high[part])


def _uncovered(queries, low, high):
    """Gaps in 0 to 1 that each query's blocked intervals leave open."""
    order = np.lexsort((low, queries))
    queries, low, high = queries[order], low[order], high[order]
    first = np.flatnonzero(np.diff(queries, prepend=-1))
    group = np.repeat(np.arange(len(first)), np.diff(first, append=len(queries)))
    # Farthest end so far within each query. Ranking the ends first keeps the
    # running maximum exact while separating the queries.
    by_end = np.argsort(high, kind="stable")
    rank = np.empty(len(high), dtype=np.int64)
    rank[by_end] = np.arange(len(high))
    reached = np.maximum.accumulate(group * len(high) + rank) - group * len(high)
    reached = high[by_end][reached]
    before = np.roll(reached, 1)
    before[first] = 0.0
    last = np.append(first[1:], len(queries)) - 1
    inner, tail = low > before, reached[last] < 1.0
    owners = np.concatenate([queries[inner], queries[last][tail]])
    begin = np.concatenate([before[inner], reached[last][tail]])
    end = np.concatenate([low[inner], np.ones(int(tail.sum()))])
    order = np.lexsort((begin, owners))
    return owners[order], begin[order], end[order]


def trace_lines(occluder, starts, ends, directions, facing_normals=None, edge_on=None,
                cancel_check=None, progress_callback=None):
    """Trace every piece from every look; see ``Occluder.visible_lines``."""
    starts, ends = np.asarray(starts, float), np.asarray(ends, float)
    directions = np.atleast_2d(np.asarray(directions, float))
    if (starts.ndim != 2 or starts.shape[1] != 3 or ends.shape != starts.shape
            or not np.all(np.isfinite(starts)) or not np.all(np.isfinite(ends))
            or directions.ndim != 2 or directions.shape[1] != 3
            or not np.all(np.isfinite(directions))
            or np.any(np.linalg.norm(directions, axis=1) <= 1e-15)):
        raise ValueError("Line visibility requires matching finite (n,3) endpoints and nonzero looks.")
    directions = directions / np.linalg.norm(directions, axis=1)[:, None]
    deltas = ends - starts
    shape = (len(starts), len(directions))
    block = max(1, occluder._RAY_BLOCK // max(1, len(starts)))
    bits, partial = [], []
    for start in range(0, len(directions), block):
        looks = directions[start:start + block]
        if facing_normals is None:
            whole = np.ones((len(looks), len(starts)), dtype=bool)
        else:
            normals = np.asarray(facing_normals, float)
            rise = looks @ normals.T
            whole = rise > 0.0
            if edge_on is not None:
                height, angle = edge_on
                level = np.abs(rise) <= np.sin(np.radians(angle))
                whole |= level
        look, piece = np.nonzero(whole)
        origins, rays = starts[piece], looks[look]
        if facing_normals is not None and edge_on is not None:
            at = np.flatnonzero(level[look, piece])
            skin = normals[piece[at]]
            origins[at] += height * skin
            rays[at] -= rise[look[at], piece[at], None] * skin
            rays[at] /= np.linalg.norm(rays[at], axis=1)[:, None]
        for query, low, high in occluder.crossings(
                origins, deltas[piece], rays, occluder.bias, 1e-12, cancel_check):
            whole[look[query], piece[query]] = False
            if not len(query):
                continue
            query, low, high = _uncovered(query, low, high)
            partial.append(((start + look[query]).astype(np.int32),
                            piece[query].astype(np.int32), low, high))
        bits.append(np.packbits(whole, axis=1, bitorder="little"))
        if progress_callback is not None:
            progress_callback(min(start + block, len(directions)), len(directions))
    if not partial:
        partial = [(np.empty(0, np.int32), np.empty(0, np.int32), np.empty(0), np.empty(0))]
    return LineVisibility(shape, np.concatenate(bits),
                          *(np.concatenate(column) for column in zip(*partial)))
