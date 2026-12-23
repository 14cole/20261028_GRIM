"""Triangle-exact geometric visibility along straight line pieces.

For a fixed look, ray/triangle barycentric coordinates and ray distance are
affine in position along a line. Clipping those inequalities finds shadow
intervals, including arbitrarily short intervals missed by point sampling.
"""
import hashlib
import numpy as np


def _cache_cost(value):
    return 128 + sum(a.nbytes for a in value if isinstance(a, np.ndarray))


def _decode(value):
    if isinstance(value[0], int):
        count = value[0]
        return tuple(np.frombuffer(a.tobytes(), dtype=a.dtype) for a in
                     (np.arange(count, dtype=np.intp), np.zeros(count), np.ones(count)))
    return value


def _union(intervals):
    # Merged intervals are lists and new leaf hits are tuples; compare as numbers.
    merged = []
    for lo, hi in sorted((float(lo), float(hi)) for lo, hi in intervals):
        if merged and lo <= merged[-1][1]:
            merged[-1][1] = max(hi, merged[-1][1])
        else:
            merged.append([lo, hi])
    return merged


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
    # Convex skin lies under both planes; a valley follows the higher one.
    share = np.where(ridge, first / np.where(ridge, first - last, 1.0), 0.0)
    crest = a_low + share * (a_high - a_low)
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


def visible_intervals(occluder, starts, ends, direction, cancel_check=None):
    if cancel_check is not None and cancel_check():
        raise InterruptedError("Line visibility canceled.")
    starts, ends = np.asarray(starts, float), np.asarray(ends, float)
    direction = np.asarray(direction, float)
    if (starts.ndim != 2 or starts.shape[1] != 3 or ends.shape != starts.shape
            or not np.all(np.isfinite(starts)) or not np.all(np.isfinite(ends))
            or direction.shape != (3,) or not np.all(np.isfinite(direction))
            or np.linalg.norm(direction) <= 1e-15):
        raise ValueError("Line visibility requires matching finite (n,3) endpoints and a nonzero look.")
    direction = direction / np.linalg.norm(direction)
    digest = hashlib.sha256()
    for array in (starts, ends, direction, np.asarray([occluder.bias])):
        digest.update(np.ascontiguousarray(array).tobytes())
    key = digest.digest()
    with occluder._bvh_lock:
        cached = occluder._line_visibility_cache.get(key)
        if cached is not None:
            occluder._line_visibility_cache.move_to_end(key)
            return _decode(cached)
    occluder.prepare_acceleration(cancel_check=cancel_check)
    owners, lower, upper = [], [], []
    tolerance = 4e-9 * occluder.diag
    for offset in range(0, len(starts), 128):
        if cancel_check is not None and cancel_check():
            raise InterruptedError("Line visibility canceled.")
        p = starts[offset:offset+128]
        delta = ends[offset:offset+128] - p
        blocked = [[] for _ in p]
        stack = [(1, np.arange(len(p)))]
        terms_cache = {}
        while stack:
            if cancel_check is not None and cancel_check():
                raise InterruptedError("Line visibility canceled.")
            node, rows = stack.pop()
            # A conservative ray/box test against the segment-expanded box.
            lo = occluder._bvh_lo[node] - np.maximum(delta[rows], 0) - tolerance
            hi = occluder._bvh_hi[node] - np.minimum(delta[rows], 0) + tolerance
            near = np.full(len(rows), occluder.bias)
            far = np.full(len(rows), np.inf)
            keep = np.ones(len(rows), bool)
            for axis in range(3):
                if abs(direction[axis]) < 1e-15:
                    keep &= (p[rows, axis] >= lo[:, axis]) & (p[rows, axis] <= hi[:, axis])
                else:
                    a = (lo[:, axis]-p[rows, axis])/direction[axis]
                    b = (hi[:, axis]-p[rows, axis])/direction[axis]
                    near = np.maximum(near, np.minimum(a,b))
                    far = np.minimum(far, np.maximum(a,b))
            rows = rows[keep & (far >= near)]
            if not len(rows):
                continue
            rows = np.asarray([r for r in rows if blocked[r] != [[0.0, 1.0]]], dtype=int)
            if not len(rows):
                continue
            if node < occluder._bvh_base:
                stack.extend([(2*node, rows), (2*node+1, rows)])
                continue
            terms = occluder._leaf_direction_terms(node, direction, terms_cache)
            if terms is None:
                continue
            tri0, edge1, edge2, h, inverse, determinant_valid = terms
            s = p[rows, None, :] - tri0
            ds = delta[rows, None, :]
            u = np.einsum('rtj,tj->rt', s, h)*inverse
            du = np.einsum('rj,tj->rt', delta[rows], h)*inverse
            q = np.cross(s, edge1)
            dq = np.cross(ds, edge1)
            v = np.einsum('rtj,j->rt', q, direction)*inverse
            dv = np.einsum('rtj,j->rt', dq, direction)*inverse
            distance = np.einsum('rtj,tj->rt', q, edge2)*inverse
            dd = np.einsum('rtj,tj->rt', dq, edge2)*inverse
            low, high = np.zeros_like(u), np.ones_like(u)
            valid = np.broadcast_to(determinant_valid, u.shape).copy()
            for value, slope, strict in ((u,du,False),(v,dv,False),(1-u-v,-du-dv,False),
                                         (distance-occluder.bias,dd,True)):
                flat = slope == 0
                valid &= ~(flat & ((value <= 0) if strict else (value < -1e-12)))
                crossing = np.divide(-value, slope, out=np.zeros_like(value), where=~flat)
                low = np.maximum(low, np.where(slope > 0, crossing, 0))
                high = np.minimum(high, np.where(slope < 0, crossing, 1))
            valid &= high > low
            for j, row in enumerate(rows):
                hits = valid[j]
                if np.any(hits):
                    blocked[row] = _union(blocked[row] + list(zip(low[j,hits], high[j,hits])))
        for row, intervals in enumerate(blocked):
            position = 0.0
            for lo, hi in intervals:
                if lo > position:
                    owners.append(offset+row); lower.append(position); upper.append(lo)
                position = max(position, hi)
            if position < 1:
                owners.append(offset+row); lower.append(position); upper.append(1.0)
    result = tuple(np.frombuffer(array.tobytes(), dtype=array.dtype) for array in
                   (np.asarray(owners, dtype=np.intp), np.asarray(lower, float), np.asarray(upper, float)))
    # Fully visible lines are common. Store that fact compactly so a modest
    # look sweep fits the cache and reuses visibility across frequencies.
    cached_value = result
    if len(result[0]) == len(starts) and np.all(result[1] == 0) and np.all(result[2] == 1):
        cached_value = (len(starts), None, None)
    size = _cache_cost(cached_value)
    with occluder._bvh_lock:
        while occluder._line_visibility_cache and (occluder._line_visibility_bytes+size > 16*1024**2 or len(occluder._line_visibility_cache) >= 4096):
            _, old = occluder._line_visibility_cache.popitem(last=False)
            occluder._line_visibility_bytes -= _cache_cost(old)
        if size <= 16*1024**2:
            if key not in occluder._line_visibility_cache:
                occluder._line_visibility_cache[key] = cached_value
                occluder._line_visibility_bytes += size
    return result
