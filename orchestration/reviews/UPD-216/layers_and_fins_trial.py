"""layers_and_fins_trial.py CHECKOUT: writes the trial for what other_solids.py and random_solids.py find into GRIM_Backend/po/calculation/round_body.py
(as it stands in commit 0611442e). The line that the change needs without the edge rule is not in it: `self._longest = longest` in MeshBody.__init__.
"""
import sys
path = sys.argv[1] + '/GRIM_Backend/po/calculation/round_body.py'; text = open(path, newline='').read()
def put(old, new):
    global text
    assert text.count(old) == 1, old; text = text.replace(old, new)
# The way along an outline is compared with the other outline itself, not with dots on it: along two flat faces the dots of both come to lie on each
# other only slowly, and the way went on past the corner, up to the axis. A layer thinner than the play never gets clear of what it lies on: half of
# how far it goes away from it is enough.
begin, end = text.index("    points, piece = _dotted(line, 0.25 * _PLAY)\n"), text.index("def _joined(lines):\n")
text = text[:begin] + '''    points, piece = _dotted(line, 0.25 * _PLAY)
    side = np.diff(line, axis=0)[piece]
    onward = side / np.maximum(np.linalg.norm(side, axis=1), 1e-300)[:, None]
    outward = np.stack([-onward[:, 1], onward[:, 0]], 1)
    best = None
    for number, other in others.items():
        dots, on = _dotted(other, 0.25 * _PLAY)
        # The nearest point of the other outline itself, on the pieces around the nearest dot; of two alike the later one.
        around = np.clip(on[cKDTree(dots).query(points)[1]][:, None] + [1, 0, -1], 0, len(other) - 2)
        along, begin = other[around + 1] - other[around], other[around]
        share = np.einsum("ijk,ijk->ij", points[:, None] - begin, along) / np.maximum(
            np.einsum("ijk,ijk->ij", along, along), 1e-300)
        spots = begin + np.clip(share, 0.0, 1.0)[..., None] * along
        away = np.linalg.norm(spots - points[:, None], axis=2)
        nearest = np.arange(len(points)), away.argmin(axis=1)
        away, spots, around = away[nearest], spots[nearest], around[nearest]
        toward = np.einsum("ij,ij->i", spots - points, outward)
        ahead = np.einsum("ij,ij->i", spots - points, onward)
        # A layer thinner than the play never gets clear of what it lies on.
        play = min(_PLAY, 0.5 * away.max()) if number == last else _PLAY
        # What lies behind has been passed: where a sleeve begins at a joint, three solids meet.
        meets = (away < play) & (np.minimum(toward, ahead) >= -0.5 * away - 1e-6)
        meets[0] &= last is None
        if number == last:
            clear = np.flatnonzero(away >= play)
            meets[:clear[0] if len(clear) else len(meets)] = False
        if not meets.any():
            continue
        first = int(np.argmax(meets))
        if best is not None and first >= best[0]:
            continue
        # In single precision two faces on each other are up to some 1e-7 apart.
        while first + 1 < len(points) and away[first + 1] < away[first] - 2e-6:
            first += 1
        best = first, (piece[first], points[first], number, around[first], spots[first])
    return best and best[1]


''' + text[end:]
# The edges and tips of many thin fins are not all the way around: finer sectors, and each triangle over all the directions that it covers.
put('''        one, two = across(axis)
        seen = np.concatenate([points[corner[left]] - foot, middle[left][:, None]], axis=1)
        turn = np.floor((np.arctan2(seen @ two, seen @ one) / (2.0 * math.pi) % 1.0) * 24).astype(int) % 24
        parts = np.bincount(turn.ravel(), np.repeat(0.25 * area[left], 4), minlength=24)
        return 24 * float(np.sort(parts)[5]), flat[corner[left], 1]
''', '''        one, two = across(axis)
        seen, begin = points[corner[left]] - foot, np.arctan2(middle[left] @ two, middle[left] @ one)
        turn = np.mod(np.arctan2(seen @ two, seen @ one) - begin[:, None] + math.pi, 2.0 * math.pi) - math.pi
        turn[flat[corner[left], 0] < _SAME] = 0.0
        low, high = turn.min(axis=1), turn.max(axis=1)
        turn = (begin + low)[:, None] + (high - low)[:, None] * (np.arange(9) + 0.5) / 9
        turn = np.floor(turn / (2.0 * math.pi) % 1.0 * 72).astype(int) % 72
        parts = np.bincount(turn.ravel(), np.repeat(area[left] / 9, 9), minlength=72)
        return 72 * float(np.sort(parts)[17]), flat[corner[left], 1]
''')
# A ring around a short part of the body stays with the estimate, as fins do.
put('''    if left > _MOST_LEFT * _surface(line).sum():
        ends = np.concatenate([line[:, 1], heights.ravel()])
''', '''    ends = np.concatenate([line[:, 1], heights.ravel()])
    if left > _MOST_LEFT * _surface(line).sum() and (
            np.ptp(heights) > 0.5 * np.ptp(line[:, 1]) or np.ptp(ends) > 1.02 * np.ptp(line[:, 1])):
''')
put('''            solids = round_ones(lines, around)
            if len(solids) < 2:
''', '''            solids = round_ones(lines, around)
            longest = solids[0][0]
            solids = solids[:1] + [each for each in solids[1:] if not (
                each[0][0, 0] > 0.0 and np.ptp(each[0][:, 1]) < 0.5 * np.ptp(longest[:, 1])
                and longest[:, 1].min() <= each[0][:, 1].min() and each[0][:, 1].max() <= longest[:, 1].max()
                and _nearest_piece(longest, each[0])[0].min() > _PLAY)]
            if len(solids) < 2:
''')
# Of two faces that lie on each other, the way may have gone a little past the corner where the other one begins. That left a fold.
put('''        next_line, next_faces = lines[other]
        if np.linalg.norm(spot - there) > _SAME:
''', '''        next_line, next_faces = lines[other]
        ahead, back = line[piece + 1] - line[piece], next_line[begin + 1] - there
        if 0.0 < np.linalg.norm(back) < _PLAY and back @ ahead < -0.9 * np.linalg.norm(back) * np.linalg.norm(ahead):
            there, begin = next_line[begin + 1], begin + 1
            if begin == len(next_line) - 1:
                begin = 0
            spot = line[piece] + np.clip((there - line[piece]) @ ahead / (ahead @ ahead), 0.0, 1.0) * ahead
        if np.linalg.norm(spot - there) > _SAME:
''')
# The reader drops the triangles that two solids have in common. What is left can run along one flat face and back along the other one.
put('''    lines = [_unfolded(line, faces) for line, faces in lines]
''', '''    lines = [_without_spikes(*_unfolded(line, faces)) for line, faces in lines]
''')
put('''def _dotted(line, step):
''', '''def _without_spikes(line, faces):
    """The outline without the ways along a face and back, and without pieces of next to no length."""
    side = np.diff(line, axis=0)
    long = np.linalg.norm(side, axis=1)
    if (long > 1e-6).all() and (np.einsum("ij,ij->i", side[1:], side[:-1]) > -0.9999 * long[1:] * long[:-1]).all():
        return line, faces
    line, faces, now = list(line), list(faces), 1
    while now < len(line) - 1:
        before, after = line[now] - line[now - 1], line[now + 1] - line[now]
        one, two = math.hypot(*before), math.hypot(*after)
        if min(one, two) > 1e-6 and before @ after > -0.9999 * one * two:
            now += 1
            continue
        del line[now], faces[now - 1 if one <= two else now]
        now = max(now - 1, 1)
    return np.array(line), np.array(faces)


def _dotted(line, step):
''')
put('''    points, found = np.concatenate([points[:1], points[1:][kept]]), found[kept]
''', '''    points, found = _without_spikes(np.concatenate([points[:1], points[1:][kept]]), found[kept])
''')
open(path, 'w', newline='').write(text)
