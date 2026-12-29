"""fixed.py: trial changes to find_round_body of v265, in memory only. use(...) with 'choice' (finding 1: which cut), 'mixed' (coated layers), 'gap' (sleeve with a gap as large as its thickness)"""
import inspect
from bod import rb, np, math
SRC=inspect.getsource(rb.find_round_body); MEET=inspect.getsource(rb._meeting)
def swap(s,a,b): assert s.count(a)==1,(s.count(a),a); return s.replace(a,b)
def use(*what):
    s,m=SRC,MEET
    if 'choice' in what or 'bareonly' in what:
        # each triangle counts with the part of it that is on the outline, not by its corners
        if 'choice' in what: s=swap(s,"""        partly = np.flatnonzero(near.any(axis=1) & ~on)""","""        partly = np.flatnonzero(near.any(axis=1))""")
        if 'choice' in what: s=swap(s,"""        return float((weight[on].sum() + seen) / _surface(line).sum()), on""","""        return float(seen / _surface(line).sum()), on""")
        # and only skin that a round body can have: no sides of fins
        s=swap(s,"""    best = None
    for axis, foot in _likely_axes""","""    def round_skin(axis, foot):
        middle = points[corner].mean(axis=1) - foot
        around = np.cross(axis, middle)
        around /= np.maximum(np.linalg.norm(around, axis=1), 1e-300)[:, None]
        return np.abs(np.einsum("ij,ij->i", normals, around)) < 0.2

    best = None
    for axis, foot in _likely_axes""")
        s=swap(s,"""        for lines, flat in cuts(axis, foot):
            shown, _ = shown_by(lines[0][0], flat[corner[some]], part)""","""        bare = round_skin(axis, foot)
        for lines, flat in cuts(axis, foot):
            shown, _ = shown_by(lines[0][0], flat[corner[some]], part * bare[some])""")
        s=swap(s,"""                        2.0 * shown_by(found[0], around[corner[some]], part)[0] - 1.0)""","""                        2.0 * shown_by(found[0], around[corner[some]], part * bare[some])[0] - 1.0)""")
    if 'five' in what: s=swap(s,'< 0.05 * area[on].sum()','< 1e-3 * area[on].sum()')
    if 'mixed' in what:
        s=swap(s,"""                     float(area[on][other].sum() / area[on].sum()),""","""                     _missing(line, skin[faces], flat[corner[on]], skin[on], area[on]),""")
        def _missing(line,kind,corners,skin,area):
            """share of the outline that is not in the mesh in the material that it has there"""
            spots=(rb._IN_A_TRIANGLE@corners); away,piece=rb._nearest_piece(line,spots.reshape(-1,2)); same=((away<rb._ON_THE_BODY)&(kind[piece]==np.repeat(skin,len(rb._IN_A_TRIANGLE)))).reshape(len(corners),-1).mean(1)
            have=np.bincount(np.zeros(len(area),int),area*same)[0]; return max(0.,1-float(have/rb._surface(line).sum()))
        rb._missing=_missing
    if 'gap' in what:
        m=swap(m,"""play = min(_PLAY, 0.5 * away.max()) if number == last else _PLAY""","""play = min(_PLAY, max(0.5 * away.max(), 0.5 * (away.max() + away[min(int(away.argmax()) + 1, len(away) - 1):].min(initial=away.max())))) if number == last else _PLAY""")
    exec(compile(s,'trial','exec'),vars(rb)); exec(compile(m,'trial2','exec'),vars(rb))
