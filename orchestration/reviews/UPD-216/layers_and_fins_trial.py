"""layers_and_fins_trial.py CHECKOUT: writes the orchestrator's trial for what other_solids.py finds into GRIM_Backend/po/calculation/round_body.py."""
import sys
path = sys.argv[1] + '/GRIM_Backend/po/calculation/round_body.py'; text = open(path, newline='').read()
def put(old, new):
    global text
    assert text.count(old) == 1, old; text = text.replace(old, new)
# A layer thinner than the play is never clear of what it lies on: half of how far it goes away from it is enough.
put('''        meets = (away < _PLAY) & (toward >= -0.5 * away - 1e-6)
        if number == last:
            clear = np.flatnonzero(away >= _PLAY)
''', '''        # A layer thinner than the play never gets clear of what it lies on.
        play = min(_PLAY, 0.5 * away.max()) if number == last else _PLAY
        meets = (away < play) & (toward >= -0.5 * away - 1e-6)
        if number == last:
            clear = np.flatnonzero(away >= play)
''')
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
open(path, 'w', newline='').write(text)
