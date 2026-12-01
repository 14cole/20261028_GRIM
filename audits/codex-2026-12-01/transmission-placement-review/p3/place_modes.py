"""Two one-condition ablations of Claude 8a05f68 multi.place."""
import numpy as np
from multi import C0, _segdist

def place(chains, media, ghz, depth, rule=True, hw=0.5, *, project=True, bisect=True):
    """Geometry-only breakpoints (PLAN.md).  Returns panel starts, ends, left, right and a record of what the rule added."""
    lam0 = C0 / (ghz * 1e9); n_of = lambda r: 1.0 if r <= 0 else abs(np.sqrt(complex(media[r][0]) * complex(media[r][1])))
    edges = []
    for ic, (pts, left, right) in enumerate(chains):
        pts = [np.asarray(p, float) for p in pts]
        edges += [(a, b, left, right, ic) for a, b in zip(pts[:-1], pts[1:])]
    verts = np.unique(np.round(np.array([p for e in edges for p in e[:2]]), 12), axis=0)
    starts, ends, lefts, rights, cids = [], [], [], [], []; rec = dict(projections=0, facing_bisections=0)
    for ie, (a, b, left, right, ic) in enumerate(edges):
        L = np.linalg.norm(b - a); tau = (b - a) / L; h = hw * lam0 / max(n_of(left), n_of(right)); n = max(1, int(np.ceil(L / h))); piece = L / n
        grade = piece * 0.5 ** np.arange(1, depth + 1); s = [np.arange(n + 1) * piece, grade, L - grade]
        if rule and project:
            for V in verts:
                foot = float(np.dot(V - a, tau)); dist = float(np.linalg.norm(V - a - foot * tau))
                if 1e-12 < dist < 0.5 * piece and 1e-9 * L < foot < L * (1 - 1e-9):
                    m = int(np.ceil(np.log2(piece / dist))) + 2; g = piece * 0.5 ** np.arange(1, m + 1); x = np.r_[foot, foot - g, foot + g]
                    s.append(x[(x > 0) & (x < L)]); rec["projections"] += 1
        s = np.unique(np.concatenate(s)); s = s[np.r_[True, np.diff(s) > 1e-9]]; s[-1] = L      # merge breakpoints closer than 1 nm (GHOST's node tolerance)
        others = [(c, d) for j, (c, d, *_ ) in enumerate(edges) if j != ie and min(np.linalg.norm(c - a), np.linalg.norm(c - b), np.linalg.norm(d - a), np.linalg.norm(d - b)) > 1e-12]
        def emit(s0, s1, level):
            p, q = a + s0 * tau, a + s1 * tau
            if rule and bisect and level < 12 and others:
                g = min(_segdist(p, q, c, d) for c, d in others)
                if s1 - s0 > 2 * g and g > 0:
                    rec["facing_bisections"] += 1; mid = 0.5 * (s0 + s1); emit(s0, mid, level + 1); emit(mid, s1, level + 1); return
            starts.append(p); ends.append(q); lefts.append(left); rights.append(right); cids.append(ic)
        for s0, s1 in zip(s[:-1], s[1:]): emit(s0, s1, 0)
    return np.array(starts), np.array(ends), np.array(lefts), np.array(rights), rec, np.array(cids)

