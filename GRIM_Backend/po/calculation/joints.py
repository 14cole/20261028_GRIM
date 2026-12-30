"""The edges of solids that touch each other, as if they were one solid.

A CAD assembly draws the end faces that a joint hides as well, and the rim of each is a sharp edge
of its solid. The radar sees the outer skin alone, which goes on from one solid to the other.
See GRIM_Backend/docs/PO_SOLVER_METHOD.md.
"""
import math
from typing import NamedTuple

import numpy as np

from GRIM_Backend.geometry.orientation import same_corners
from GRIM_Backend.po.calculation.small_roundings import JOINED, step_height

# Per body size: the play of a joint at most, and how far one solid may stand out over the other and
# still be level with it.
_PLAY, _LEVEL = 1e-3, 2.5e-4
# So much of that height behind the place where a solid begins to cover a face, it is looked for.
_INSIDE = 0.01
# An edge that another solid touches is looked at in so many pieces.
_CUTS = 4
# A bend is one from this many radians on.
_BENT = 1e-3
# The skin behind a step beside an edge leans to that edge by less than this sine.
_BESIDE_IT = 0.3
_dot = lambda a, b: np.einsum("...j,...j->...", a, b)


def met(points, normals, limit, others, faces, more, cancel_check, apart=None):
    """Where lines through ``points`` along their ``normals`` meet the mesh ``others``.

    Returns the way to the nearest triangle and its number, each first for those that face
    like the point, with these unit normals ``faces``, and then for those that face the other
    way. Only up to ``limit`` of the point and ``more`` of the triangle; else inf and -1.
    ``apart`` holds the solid of each point and of each triangle, if they must differ.
    """
    ways, found = np.full((2, len(points)), np.inf), np.full((2, len(points)), -1)
    for point, face, way in _crossings(points, normals, limit, others, more, cancel_check, apart):
        alike = _dot(normals[point], faces[face])
        for side, facing in enumerate((alike >= 0.5, alike <= -0.5)):
            some = np.flatnonzero(facing)
            some = some[np.lexsort((np.abs(way[some]), point[some]))]
            some = some[np.diff(point[some], prepend=-1) > 0]
            ways[side, point[some]], found[side, point[some]] = way[some], face[some]
    return ways, found


def _crossings(points, lines, limit, others, more, cancel_check, apart=None):
    """The points and the triangles that the line through each meets, and the way there; see ``met``."""
    if not len(points):
        return
    for point, face in others.triangles_near(points, limit + more.max(), cancel_check):
        corner, second, third = np.moveaxis(others.tris[face], 1, 0)
        one, two, line, offset = second - corner, third - corner, lines[point], points[point] - corner
        plane = np.cross(one, two)
        slope = -_dot(line, plane)
        with np.errstate(divide="ignore", invalid="ignore"):
            way = _dot(offset, plane) / slope
            u, v = _dot(offset, np.cross(line, two)) / slope, _dot(np.cross(offset, one), line) / slope
            hit = ((u >= -1e-9) & (v >= -1e-9) & (u + v <= 1.0 + 1e-9)
                   & (np.abs(way) <= limit[point] + more[face]))
        if apart is not None:
            hit &= apart[0][point] != apart[1][face]
        yield point[hit], face[hit], way[hit]


def _sides(corner):
    """The triangle sides, 3 * triangle + first corner, with those between the same two corners in a
    group; where each group begins; its count; and which sides run from the lower corner to the higher."""
    begin, end = corner.ravel(), corner[:, [1, 2, 0]].ravel()
    low = np.minimum(begin, end)
    place = low * (int(corner.max()) + 1) + np.maximum(begin, end)
    order = np.argsort(place, kind="stable")
    start = np.flatnonzero(np.diff(place[order], prepend=-1))
    return order, start, np.diff(start, append=len(order)), begin == low


def _around(triangles, sides, up):
    """The place of each triangle, going around the side that a row of them shares, from 0 on; those
    that lie on each other have the same. The outside follows after a triangle that is ``up``, and lies
    before the others."""
    face, corner = sides // 3, sides % 3
    apex = triangles[face, (corner + 2) % 3]
    first, last = triangles[face, corner][:, 0], triangles[face, (corner + 1) % 3][:, 0]
    along = np.where(up[:, :1], 1.0, -1.0) * (last - first)
    along /= np.linalg.norm(along, axis=1)[:, None]
    away = apex - first[:, None]
    away -= _dot(away, along[:, None])[:, :, None] * along[:, None]
    # Both directions are as long as the way to the first one.
    angle = np.arctan2(_dot(away, np.cross(along, away[:, 0])[:, None]), _dot(away, away[:, :1]))
    angle = np.mod(angle + _BENT, 2.0 * math.pi)
    order = np.argsort(angle, axis=1)
    number = np.empty(sides.shape, int)
    np.put_along_axis(number, order, np.cumsum(
        np.diff(np.take_along_axis(angle, order, axis=1), axis=1, prepend=0.0) > _BENT, axis=1), axis=1)
    return number - number.min(axis=1)[:, None]


def _linked(count, first, second):
    """A number for each of ``count`` things, the same for those that these pairs link."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    return connected_components(coo_matrix(
        (np.ones(len(first)), (first, second)), shape=(count, count)), directed=False)[1]


def in_part_alone(triangles, corner, shared):
    """Which of the ``shared`` faces, which two solids both draw, are only a part of where the two touch.

    Without them they would be one solid with a slit, whose sides lie on each other.
    """
    found = np.zeros(len(corner), bool)
    order, start, count, up = _sides(corner)
    row = np.repeat(np.arange(len(start)), count)
    rest = ~shared[order // 3]
    ends = np.flatnonzero((np.bincount(row, rest) == 2) & (count > 2))
    if not len(ends):
        return found
    sides = order[rest & np.isin(row, ends)].reshape(-1, 2)
    slit = ends[np.ptp(_around(triangles, sides, up[sides]), axis=1) == 0]
    if len(slit):
        mine = ~rest
        linked = _linked(len(corner) + len(start), order[mine] // 3, len(corner) + row[mine])
        found = shared & np.isin(linked[:len(corner)], linked[len(corner) + slit])
    return found


def with_own_corners(triangles, corner):
    """These vertex numbers, but with own ones for each closed solid that others touch with their faces.

    Where they touch, more than two triangles meet at a side. Going around it, one leads into a solid
    and the next one out of it. Where two lie on each other, a solid ends before the next one begins.
    """
    order, start, count, up = _sides(corner)
    pairs = [order[start[count == 2][:, None] + np.arange(2)]]
    split = False
    for many in np.unique(count[(count > 2) & (count % 2 == 0)]):
        sides = order[start[count == many][:, None] + np.arange(many)]
        number, out = _around(triangles, sides, up[sides]), up[sides]
        left = number.max(axis=1) < many - 1
        for into in (~out, out):        # as drawn, or all of it drawn from inside
            by = np.argsort(2 * number + into, axis=1)
            one, way, at = (np.take_along_axis(value, by, axis=1) for value in (sides, into, number))
            # From the first that leads in.
            late = ~way[:, 0]
            one[late], way[late], at[late] = (np.roll(value[late], -1, axis=1) for value in (one, way, at))
            fits = left & np.all(way == (np.arange(many) % 2 == 0), axis=1) & np.all(at[:, ::2] != at[:, 1::2], axis=1)
            pairs.append(one[fits].reshape(-1, 2))
            left &= ~fits
            split |= bool(fits.any())
    if not split:
        return corner
    pairs = np.concatenate(pairs)
    solid = _linked(len(corner), *(pairs // 3).T)
    paired = np.zeros(corner.size, bool)
    paired[pairs] = True
    # A skin that is drawn twice is one solid, not two.
    number = same_corners(corner)[0]
    once = np.bincount(number)[number] == 1
    whole = (np.bincount(solid[np.arange(corner.size) // 3], ~paired) == 0) & (np.bincount(solid, once) > 0)
    return np.unique(corner + (int(corner.max()) + 1) * np.where(whole, np.arange(len(whole)) + 1, 0)[solid][:, None],
                     return_inverse=True)[1].reshape(corner.shape)


class _Beyond(NamedTuple):
    """The skin of another solid that goes on beside each edge, one row for each."""

    level: np.ndarray           # there is one, and it runs along the edge
    edge: np.ndarray            # with the other face of the edge it makes an edge
    face: np.ndarray            # a triangle of it
    normal: np.ndarray
    turn: np.ndarray            # by how much it turns away there
    height: np.ndarray          # how far it rises over the middle of the edge
    begins: np.ndarray          # where, halfway across the play between the two
    reach: np.ndarray           # the edge is one where this much, from the first on and before the second,
                                # is joined; it lies on the far side of a step then


def _taken(edges, rows):
    return edges._replace(**{name: getattr(edges, name)[rows] for name in edges._fields
                             if getattr(edges, name) is not None})


class Joints:
    """What the solids of a mesh do where they touch.

    An edge is none where another solid lies against the skin right beside it, or holds that skin:
    the outside goes on over the other solid. If it turns there, or has another coating, that is the
    edge, and as the other solid ends there too, each of the two has half of it. A step that is lower
    than what is joined in one edge is none either, as in one solid.
    """

    def __init__(self, shape, occluder, lift, bends, cancel_check=None):
        """``bends`` are the turns in degrees from which on a crease and an edge count."""
        self.shape, self.occluder, self.lift, self.cancel_check = shape, occluder, lift, cancel_check
        self.crease, self.edge = (math.radians(bend) + 1e-5 for bend in bends)
        self.play, self.level = _PLAY * shape.extent, _LEVEL * shape.extent
        self.touch = shape.part_count > 1

    def hidden_bends(self):
        """Which bends of the mesh lie in a joint, so that the skin outside does not go over them."""
        shape, bends = self.shape, self.shape.roundings
        hidden = np.zeros(len(bends.turn), bool)
        if self.touch:
            some = np.flatnonzero(np.abs(bends.turn) > _BENT)
            for side in (bends.first, bends.second):
                # Beside the bend, as the play may leave the corner itself free.
                face, start = side[some] // 3, bends.middle[some]
                into = shape.triangles[face].mean(axis=1) - start
                far = np.maximum(np.linalg.norm(into, axis=1), 1e-300)[:, None]
                some = some[self._covered(start + np.minimum(self.play / far, 1.0) * into, into / far,
                                          shape.plane_normals[face], shape.sag[face], shape.part[face])[0]]
            hidden[some] = True
        return hidden

    def as_one(self, edges, wavelengths, in_doubt):
        """These edges as one solid has them, and the height of the steps that are none, per wavelength.

        ``wavelengths`` are those that the shares of the edges are for, and ``in_doubt`` is how far a
        look along a face fades in.
        """
        none = np.zeros(len(wavelengths))
        some = np.flatnonzero(~edges.free)
        if not self.touch or not len(some):
            return edges, none
        reach = np.maximum(0.5 * JOINED * wavelengths, self.level)
        along, normals = edges.along[some], edges.faces[some]
        into = np.stack([np.cross(normals[:, 0], along), np.cross(along, normals[:, 1])], axis=1)
        place = (np.arange(_CUTS) + 0.5) / _CUTS - 0.5
        moved = (place * edges.length[some, None])[:, :, None] * along[:, None]
        foot, gap = self._feet(edges.middle[some, None] + moved, into, normals, edges.clear[some],
                               edges.part[some], reach.max())
        touched = np.isfinite(foot).any(axis=(1, 2))
        if not touched.any():
            return edges, none
        # Each of them in short pieces.
        rows = np.repeat(some[touched], _CUTS)
        foot, gap, moved = foot[touched].reshape(-1, 2), gap[touched].reshape(-1, 2), moved[touched].reshape(-1, 3)
        into = np.repeat(into[touched], _CUTS, axis=0)
        short = _taken(edges, rows)
        short = short._replace(middle=short.middle + moved, seen_from=short.seen_from + moved,
                               length=short.length / _CUTS)
        skins = [self._beyond(short, side, foot[:, side], gap[:, side], into[:, side]) for side in (0, 1)]
        for side, skin in enumerate(skins):
            # Such a skin at an angle, as that of a body at the front edge of a swept fin, ends no step.
            foot[(foot[:, side] > 0.0) & ~skin.level, side] = np.inf
        skins = self._over_steps(short, foot, skins)
        over = foot[:, :, None] <= reach
        # Where no piece of an edge is near enough for a wavelength, it stays in one piece there, as if this
        # were the only one.
        cut = over.any(axis=1).reshape(-1, _CUTS, len(reach)).any(axis=1)
        whole = edges.share.copy()
        whole[some[touched]] *= ~cut
        rest = np.ones(len(whole), bool)
        rest[some[touched]] = ~cut.all(axis=1)
        found = [_taken(edges._replace(share=whole), rest),
                 short._replace(share=short.share * (np.repeat(cut, _CUTS, axis=0) & ~over.any(axis=1)))]
        joined = np.stack([skin.edge[:, None] & over[:, side] & ~over[:, 1 - side]
                           & (skin.reach[:, :1] <= reach) & (skin.reach[:, 1:] > reach)
                           for side, skin in enumerate(skins)], axis=1)
        parts = self._parts_of(short, skins, joined)
        for side, skin in enumerate(skins):
            kept = np.flatnonzero(joined[:, side].any(axis=1))
            found.append(self._turned(
                _taken(short, kept)._replace(share=short.share[kept] * parts[kept, side]), side,
                _Beyond(*(one[kept] for one in skin)), in_doubt))
        height = np.where(over, np.where(np.isfinite(foot), foot, 0.0)[:, :, None], 0.0).max(axis=1)
        steps = [step_height(high[high > 0.0], short.length[high > 0.0], wavelength)
                 for high, wavelength in zip(height.T, wavelengths)]
        return edges._replace(**{name: np.concatenate([getattr(one, name) for one in found])
                                 for name in edges._fields if getattr(edges, name) is not None}), np.array(steps)

    def _feet(self, points, into, normals, rise, part, farthest):
        """How far from the edge, along each of its two faces, another solid covers them, up to
        ``farthest``; 0 for right beside it, and inf for none. And how far off that solid is there."""
        many = (*points.shape[:2], 2)
        flat = lambda value: np.broadcast_to(value, (*many, *value.shape[3:])).reshape(-1, *value.shape[3:])
        points, into, normals = (flat(value) for value in (points[:, :, None], into[:, None], normals[:, None]))
        rise, part = flat(rise[:, None]), flat(part[:, None, None])
        foot = np.full(len(points), np.inf)
        on, gap = self._covered(points + self.level * into, into, normals, rise, part)
        foot[on] = 0.0
        left = np.flatnonzero(~on)
        row, way = self._beginnings(points[left], into[left], normals[left], rise[left], part[left], farthest)
        while len(row):
            first = np.diff(row, prepend=-1) > 0
            some, start = left[row[first]], way[first]
            on, off = self._covered(points[some] + (start + _INSIDE * self.level)[:, None] * into[some], into[some],
                                    normals[some], rise[some], part[some])
            foot[some[on]], gap[some[on]] = np.where(start[on] <= self.level, 0.0, start[on]), off[on]
            next_ = ~first & np.isinf(foot[left[row]])
            row, way = row[next_], way[next_]
        return foot.reshape(many), gap.reshape(many)

    def _beginnings(self, points, into, normals, rise, part, farthest):
        """Where another solid may begin to cover the face that goes on ``into`` from each point: rows of the
        point and the way from it, both in order.

        That is where skin that looks at the face comes near enough, or where the line right above the face
        goes into a solid.
        """
        shape, rows, ways = self.shape, [np.zeros(0, int)], [np.zeros(0)]
        half, beside = 0.5 * farthest, np.cross(into, normals)
        for point, face in self.occluder.triangles_near(
                points + half * into, half + self.play + rise + shape.sag.max(), self.cancel_check):
            some = shape.part[face] != part[point]
            point, face = point[some], face[some]
            corner = self.occluder.tris[face] - points[point][:, None]
            off = _dot(corner, beside[point][:, None])
            some = (off.min(axis=1) <= 0.0) & (off.max(axis=1) >= 0.0)
            point, face, corner, off = point[some], face[some], corner[some], off[some]
            # Where the sides of the triangle cross the plane of the line and the normal: how far along, how high.
            next_ = np.roll(off, -1, axis=1)
            with np.errstate(divide="ignore", invalid="ignore"):
                share = np.where(off == next_, 0.0, off / (off - next_))[:, :, None]
            place = np.where((off * next_ <= 0.0)[:, :, None],
                             corner + share * (np.roll(corner, -1, axis=1) - corner), np.nan)
            along, high = _dot(place, into[point][:, None]), _dot(place, normals[point][:, None])

            def crossed(height):
                """How far along each of the three lines between those places is this high."""
                ahead, above = np.roll(along, -1, axis=1), np.roll(high, -1, axis=1)
                with np.errstate(divide="ignore", invalid="ignore"):
                    part = (height[:, None] - high) / (above - high)
                return along + np.where((part >= 0.0) & (part <= 1.0), part, np.nan) * (ahead - along)

            over, under = (self.play + rise)[point] + shape.sag[face], -rise[point] - shape.sag[face] - self.lift
            near = np.concatenate([np.where((high <= over[:, None]) & (high >= under[:, None]), along, np.nan),
                                   crossed(over), crossed(under)], axis=1)
            enters = crossed(np.full(len(point), self.lift))
            for place, some in ((near, _dot(normals[point], shape.plane_normals[face]) <= -0.5),
                                (enters, _dot(into[point], shape.plane_normals[face]) < 0.0)):
                way, end = np.fmin.reduce(place, axis=1), np.fmax.reduce(place, axis=1)
                some = np.flatnonzero(some & (end >= -self.lift) & (way <= farthest))
                rows.append(point[some])
                ways.append(np.maximum(way[some], 0.0))
        row, way = np.concatenate(rows), np.concatenate(ways)
        order = np.lexsort((way, row))
        return row[order], way[order]

    def _covered(self, points, into, normals, rise, part):
        """Whether another solid lies against the skin at these points or holds it, and how far off it is."""
        shape = self.shape
        (_, way), (_, face) = met(points, normals, self.play + rise, self.occluder, shape.plane_normals, shape.sag,
                                  self.cancel_check, (part, shape.part))
        # Flat triangles that stand for curved skins may cut into each other.
        on = (face >= 0) & (way >= -rise - shape.sag[face] - self.lift)
        way[~on] = 0.0
        # In a closed solid a ray meets skin from behind first. Another solid that lies against that skin
        # would hide it, but not on every side. The start is right outside of the face: a solid that is flush
        # with it does not cover it.
        points = points + self.lift * normals
        for line in (normals, -normals, into, -into):
            left = np.flatnonzero(~on)
            face, far = self.occluder.nearest(points[left], line[left], self.occluder.bias, self.cancel_check)
            on[left] = ((face >= 0) & shape.closed[face] & (shape.part[face] != part[left])
                        & (_dot(line[left], shape.plane_normals[face]) > 0.0))
            some = np.flatnonzero((face >= 0) & ~on[left])
            left = left[some]
            on[left] = self._ends_there(points[left] + far[some, None] * line[left], line[left], part[left])
        return on, way

    def _ends_there(self, points, lines, part):
        """Whether another closed solid ends where these lines meet the first skin, seen from inside.

        Where two solids lie on each other, that skin can be the one of the next solid.
        """
        shape, found = self.shape, np.zeros(len(points), bool)
        crossed = list(_crossings(points, lines, np.full(len(points), self.lift), self.occluder, shape.sag,
                                  self.cancel_check, (part, shape.part)))
        if crossed:
            point, face, way = (np.concatenate(each) for each in zip(*crossed))
            order = np.lexsort((way, shape.part[face], point))
            point, face = point[order], face[order]
            # The first skin of each solid.
            first = (np.diff(point, prepend=-1) > 0) | (np.diff(shape.part[face], prepend=-1) != 0)
            inside = first & shape.closed[face] & (_dot(lines[point], shape.plane_normals[face]) > 0.0)
            found[point[inside]] = True
        return found

    def _beyond(self, edges, side, foot, gap, into):
        """The skin of the other solid that goes on where it covers the face ``side`` of these edges."""
        shape, along, part = self.shape, edges.along, edges.part
        own, up = edges.faces[:, 1 - side], edges.faces[:, side]
        touched = np.isfinite(foot)
        begins = edges.middle + gap[:, None] * up + np.where(touched, foot, 0.0)[:, None] * into

        def through(points, lines, tried):
            """The skin on these lines that passes through the place where it begins, how high over it, and
            where the lines meet it."""
            face, height, place = np.full(len(points), -1), np.zeros(len(points)), points.copy()
            points, lines = points[tried], lines[tried]
            (way, _), (some, _) = met(points, lines, np.full(len(points), 3.0 * self.level), self.occluder,
                                      shape.normals, shape.sag, self.cancel_check, (part[tried], shape.part))
            place[tried] += np.where(some < 0, 0.0, way)[:, None] * lines
            height[tried] = _dot(place[tried] - begins[tried], shape.normals[some])
            face[tried] = np.where(np.abs(height[tried]) <= self.level + shape.sag[some] + self.lift, some, -1)
            return face, height, place

        between = (own + up) / np.maximum(np.linalg.norm(own + up, axis=1), 1e-9)[:, None]
        face, height, place = through(begins + self.level * up, between, np.flatnonzero(touched))
        # Or skin that leans over the covered face, as a flare does behind the end of a tube.
        left = np.flatnonzero(touched & (face < 0))
        for value, other in zip((face, height, place), through(begins + self.level * up, -into, left)):
            value[left] = other[left]
        away = np.cross(own, along) * (1.0 if side == 0 else -1.0)
        normal = shape.normals[face]
        turn = np.arctan2(_dot(normal, away), _dot(normal, own))
        over = np.cos(turn)[:, None] * own + np.sin(turn)[:, None] * away
        level = (face >= 0) & (np.abs(_dot(normal, along)) < _BESIDE_IT)
        bent = level & (turn > self.edge)
        some = np.flatnonzero(level & (turn > self.crease) & ~bent)
        bent[some] = self._single(face[some], edges.face[some, 1 - side], along[some], turn[some])
        edge = bent | level & (np.abs(turn) <= self.edge) & (shape.skin[face] != edges.skins[:, 1 - side])
        # A skin that goes on over the joint as well, such as that of a pipe, only covers it. But one that goes
        # on inside of a solid there, such as that of a cone whose end goes into a tube, begins at the corner.
        before, _, there = through(begins + self.level * (np.sin(turn)[:, None] * own - np.cos(turn)[:, None] * away),
                                   over, np.flatnonzero(edge))
        some = np.flatnonzero(before >= 0)
        plane, sag = shape.plane_normals[before[some]], shape.sag[before[some]]
        held = self._covered(there[some], np.cross(plane, along[some]), plane, 2.0 * sag,
                             shape.part[before[some]])[0] & bent[some]
        edge[some[~held]] = False
        # Nor is it an edge if the other face goes on flush over a thin layer: that one has the edge.
        some = np.flatnonzero(edge & (np.abs(turn) > self.edge))
        (_, _), (flush, _) = met(
            (edges.middle + (gap[:, None] + 4.0 * self.lift) * up)[some], own[some], np.full(len(some), self.lift),
            self.occluder, shape.normals, shape.sag, self.cancel_check, (part[some], shape.part))
        edge[some[(flush >= 0) & (_dot(own[some], shape.normals[flush]) > math.cos(self.edge))]] = False
        # Nor with a skin that a solid covers as well.
        some = np.flatnonzero(edge)
        plane, sag = shape.plane_normals[face[some]], shape.sag[face[some]]
        edge[some[self._covered(place[some], np.cross(plane, along[some]), plane, 2.0 * sag,
                                shape.part[face[some]])[0]]] = False
        return _Beyond(level, edge, face, over, np.where(bent, turn, 0.0),
                       np.maximum(height + _dot(begins - edges.middle, over), 0.0),
                       begins - 0.5 * gap[:, None] * up, np.tile([0.0, np.inf], (len(foot), 1)))

    def _over_steps(self, edges, foot, skins):
        """These skins, with the edges that two solids make together at a step from one to the other.

        Each of the two edges of the step takes the skin that the other one stands on for its own going on.
        Where both are near, they are one edge between the two outer faces.
        """
        from scipy.spatial import cKDTree

        shape = self.shape
        row, side = np.nonzero(np.stack([skin.level & ~skin.edge for skin in skins], axis=1) & np.isfinite(foot))
        if not len(row):
            return skins
        begins = np.stack([skin.begins for skin in skins], axis=1)[row, side]
        near = self.level + 2.0 * shape.sag[np.stack([skin.face for skin in skins], axis=1)[row, side]]
        pairs = cKDTree(begins).query_pairs(0.5 * edges.length[row].max() + 2.0 * near.max(), output_type="ndarray")
        one, two = np.concatenate([pairs, pairs[:, ::-1]]).T
        apart, along = begins[one] - begins[two], edges.along[row]
        beside = _dot(apart, along[two])
        off = np.linalg.norm(apart - beside[:, None] * along[two], axis=1)
        beside = np.maximum(np.abs(beside) - 0.5 * edges.length[row[two]], 0.0)
        fits = ((edges.part[row[one]] != edges.part[row[two]]) & (np.abs(_dot(along[one], along[two])) > 0.95)
                & (off <= near[one] + near[two]) & (beside <= near[one] + near[two])
                # Not one whose outer face is covered as well, such as that of a tube inside a thin ring.
                & (foot[row[two], 1 - side[two]] > foot[row[two], side[two]])
                # The step lies between the two covered faces. Those that lie against each other have none.
                & (_dot(edges.faces[row[one], side[one]], edges.faces[row[two], side[two]]) > -0.9))
        one, two, off = one[fits], two[fits], (off + beside)[fits]
        # The lowest step first, as a run with lower frequencies finds higher ones as well; then the nearest edge.
        step = foot[row[two], side[two]]
        order = np.lexsort((step, one))
        lowest = step[order][np.maximum.accumulate(np.where(
            np.diff(one[order], prepend=-1) > 0, np.arange(len(order)), 0))]
        order = order[step[order] <= lowest + self.level]
        order = order[np.lexsort((off[order], one[order]))]
        order = order[np.diff(one[order], prepend=-1) > 0]
        one, two = one[order], two[order]
        other, face = row[two], 1 - side[two]
        # The outer face of the other edge, and by how much the skin turns away to it.
        mine, away = edges.faces[row[one], 1 - side[one]], edges.faces[row[one], side[one]]
        normal = edges.faces[other, face]
        away = away - _dot(away, mine)[:, None] * mine
        away /= np.maximum(np.linalg.norm(away, axis=1), 1e-9)[:, None]
        turn = np.arctan2(_dot(normal, away), _dot(normal, mine))
        new = []
        for number, skin in enumerate(skins):
            some = np.flatnonzero((side[one] == number) & (turn > self.crease))
            at, with_ = row[one[some]], other[some]
            height = np.maximum(_dot(edges.middle[with_] - edges.middle[at], normal[some]), 0.0)
            values = dict(edge=True, face=edges.face[with_, face[some]], normal=normal[some], turn=turn[some],
                          height=height,
                          reach=np.stack([foot[with_, side[two[some]]], foot[with_, face[some]]], axis=1))
            fields = {name: getattr(skin, name).copy() for name in values}
            for name, value in values.items():
                fields[name][at] = value
            new.append(skin._replace(**fields))
        return new

    def _parts_of(self, edges, skins, joined):
        """How much of the edges that are ``joined`` with another skin, by side and wavelength, belongs to
        their own solid: where the other solid has the same edge, each of the two has half of it."""
        from scipy.spatial import cKDTree

        parts = joined.astype(float)
        row, side = np.nonzero(joined.any(axis=2))
        if not len(row):
            return parts
        counts, solid = joined[row, side], edges.part[row]
        along, half = edges.along[row], 0.5 * edges.length[row]
        begins = np.stack([skin.begins for skin in skins], axis=1)[row, side]
        face = np.stack([skin.face for skin in skins], axis=1)[row, side]
        near, goes_on = self.level + 2.0 * self.shape.sag[face], self.shape.part[face]
        # The longer of two finds the shorter one.
        others = cKDTree(begins).query_ball_point(begins, 2.0 * half + near + near.max())
        one, two = np.repeat(np.arange(len(row)), [len(each) for each in others]), np.concatenate(others).astype(int)
        apart = begins[two] - begins[one]
        off = np.linalg.norm(apart - _dot(apart, along[two])[:, None] * along[two], axis=1)
        fits = ((half[two] <= half[one]) & (goes_on[one] == solid[two]) & (goes_on[two] == solid[one])
                & (off <= near[one] + near[two]) & (np.abs(_dot(along[one], along[two])) > 0.95))
        one, two = one[fits], two[fits]
        one, two = np.unique(np.stack([np.concatenate([one, two]), np.concatenate([two, one])]), axis=1)
        # How much of this edge lies beside that one.
        beside = _dot(begins[two] - begins[one], along[one])
        share = np.clip(np.minimum(beside + half[two], half[one]) - np.maximum(beside - half[two], -half[one]),
                        0.0, None) / (2.0 * half[one])
        both = np.zeros(counts.shape)
        np.add.at(both, one, share[:, None] * counts[two])
        parts[row, side] *= 1.0 - 0.5 * np.minimum(both, 1.0)
        return parts

    def _turned(self, edges, side, skin, in_doubt):
        """These edges between their other face and that skin."""
        shape, own = self.shape, edges.faces[:, 1 - side]
        out = (own + skin.normal) / np.linalg.norm(own + skin.normal, axis=1)[:, None]
        lift = np.linalg.norm(edges.seen_from - edges.middle, axis=1)[:, None]
        edges.faces[:, side], edges.skins[:, side], edges.face[:, side] = skin.normal, shape.skin[skin.face], skin.face
        edges.doubt[:, side], edges.clear[:, side] = in_doubt, 2.0 * shape.sag[skin.face] + skin.height
        swap = edges.skins[:, 0] < edges.skins[:, 1]
        for both in (edges.faces, edges.doubt, edges.skins, edges.clear, edges.face):
            both[swap] = both[swap, ::-1]
        return edges._replace(
            along=np.where(swap, -1.0, 1.0)[:, None] * edges.along, seen_from=edges.middle + lift * out,
            angle=math.pi + skin.turn)

    def _single(self, one, other, along, turn):
        """Whether the skin at a crease between these triangles does not go on bending beside it, as
        that of a curve drawn with flat triangles does."""
        found = np.ones(len(turn), bool)
        if not len(turn):
            return found
        bends, count = self.shape.roundings, len(self.shape.triangles)
        size, first, second = np.abs(bends.turn), bends.first // 3, bends.second // 3
        flat = size < 0.1 * self.crease
        patch = _linked(count, first[flat], second[flat])
        bent = np.flatnonzero(~flat & (size <= self.edge))
        owner = np.concatenate([patch[first[bent]], patch[second[bent]]])
        order = np.argsort(owner, kind="stable")
        owner, bent = owner[order], np.tile(bent, 2)[order]
        for beside in (patch[one], patch[other]):
            for each in np.unique(beside):
                some = np.flatnonzero(beside == each)
                near = bent[slice(*np.searchsorted(owner, [each, each + 1]))]
                most = (np.abs(along[some] @ bends.side[near].T) * size[near]).max(axis=1, initial=0.0)
                found[some] &= most <= 0.25 * turn[some]
        return found
