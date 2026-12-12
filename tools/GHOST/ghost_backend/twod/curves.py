"""Straight segments from known circular arcs. Input polylines are never fitted."""
import math
import operator

from ghost_backend.twod.constants import MAX_PANELS_DEFAULT


def circular_arc_pairs(radius, *, center=(0., 0.), start_deg=0., sweep_deg=360.,
                       segments=None, max_sagitta=None, max_segments=MAX_PANELS_DEFAULT):
    """Return geometry point_pairs in the original length units.

    Supply a segment count or a maximum chord deviation (sagitta). Positive
    sweep is counterclockwise. Use a negative sweep for clockwise contours.
    This controls the geometry only, independently of panel density.
    """
    radius = float(radius)
    x, y = map(float, center)
    start, sweep = float(start_deg), float(sweep_deg)
    if not all(map(math.isfinite, (x, y, radius, start, sweep))) or radius <= 0 or not 0 < abs(sweep) <= 360:
        raise ValueError('Expected a finite circular arc, positive radius and sweep in (0, 360] degrees in magnitude.')
    if (segments is None) == (max_sagitta is None):
        raise ValueError('Specify exactly one of segments and max_sagitta.')
    closed = abs(sweep) == 360.
    extent = math.radians(sweep)
    minimum = 3 if closed else max(1, math.ceil(abs(sweep)/180))
    limit = operator.index(max_segments)
    if segments is None:
        error = float(max_sagitta)
        if not math.isfinite(error) or error <= 0.:
            raise ValueError('Maximum chord deviation must be positive and finite.')
        # R*(1-cos(delta/2)) = 2R*sin(delta/4)**2 avoids cancellation.
        step = 4*math.asin(math.sqrt(.5*min(1., error/radius)))
        if step == 0 or step*limit < abs(extent):
            raise ValueError('The chord tolerance exceeds the segment budget.')
        segments = max(minimum, math.ceil(abs(extent)/step))
    count = operator.index(segments)
    if not minimum <= count <= limit:
        raise ValueError(f'Use between {minimum} and {limit} segments for this arc.')
    origin = math.radians(math.remainder(start, 360.))
    points = [(x + radius*math.cos(origin + extent*i/count),
               y + radius*math.sin(origin + extent*i/count)) for i in range(count+1)]
    if closed:
        points[-1] = points[0]
    if (any(not math.isfinite(v) for point in points for v in point)
            or any(a == b for a, b in zip(points, points[1:]))):
        raise ValueError('Arc points cannot be resolved at the given coordinate scale.')
    return [dict(x1=x1, y1=y1, x2=x2, y2=y2)
            for (x1, y1), (x2, y2) in zip(points, points[1:])]
