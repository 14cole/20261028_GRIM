"""Storage each compressed format would need for one of GHOST's own coefficient matrices, from exact singular values.

  python formats.py <prefix>.matrix.npz <GHz> <out.json> [--leaf 128]

The matrix is the one GHOST hands to its hierarchical operator (tol.py --dump-matrix), scaled by the same row/column
multipliers GHOST uses for rank selection. Every block of m x w entries is truncated so its discarded Frobenius norm is at
most tol * ||S||_F * sqrt(m w) / n, so the whole operator is within tol * ||S||_F in every format. Storage counts 16 bytes
per complex entry and nothing else (no indexes). Formats:
  h_block   strong admissibility (min diameter <= distance), each admissible cluster pair its own low-rank block
  h_list    same, but all admissible partners of one row cluster compressed together (GHOST's layout)
  hodlr     weak admissibility: sibling blocks low rank, diagonal leaves dense
  h2        strong admissibility with nested row and column bases
  hss       weak admissibility with nested bases (what recursive skeletonization stores)
"""
import json, sys, time
import numpy as np
from scipy.linalg import svdvals
path, ghz, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]; LEAF = int(sys.argv[sys.argv.index("--leaf") + 1]) if "--leaf" in sys.argv else 128
d = np.load(path); A = d["A"] * d["rows"][:, None] * d["cols"][None, :]; xy = d["xy"]; n = len(A); TOLS = (1e-4, 1e-6, 1e-9, 1e-12)
fro = np.linalg.norm(A); wavelength = 0.299792458 / ghz; t0 = time.perf_counter()

# cluster tree over distinct points (coincident unknowns stay together), median split of the longer box side
pts, inverse = np.unique(np.round(xy, 12), axis=0, return_inverse=True); inverse = inverse.ravel(); per_point = n / len(pts)
members = [np.flatnonzero(inverse == i) for i in range(len(pts))]
class Node:
    def __init__(self, ids, level):
        self.p = ids; self.level = level; self.idx = np.concatenate([members[i] for i in ids]); box = pts[ids]; self.lo, self.hi = box.min(0), box.max(0)
        self.diam = float(np.linalg.norm(self.hi - self.lo)); self.kids = []
        if len(ids) * per_point > LEAF:
            axis = int(np.argmax(self.hi - self.lo)); order = ids[np.argsort(pts[ids, axis], kind="stable")]; h = len(order) // 2
            self.kids = [Node(order[:h], level + 1), Node(order[h:], level + 1)]
root = Node(np.arange(len(pts)), 0)
def dist(a, b): return float(np.linalg.norm(np.maximum(0, np.maximum(a.lo - b.hi, b.lo - a.hi))))
def admissible(a, b): return min(a.diam, b.diam) <= dist(a, b)
def nodes(t):
    yield t
    for c in t.kids: yield from nodes(c)
ALL = list(nodes(root)); leaves = [t for t in ALL if not t.kids]

def ranks(block):
    """rank at each tolerance for the Frobenius-tail rule"""
    m, w = block.shape
    if not m or not w: return {t: 0 for t in TOLS}
    s = svdvals(block, check_finite=False); tail = np.sqrt(np.cumsum(s[::-1] ** 2))[::-1]        # tail[i] = norm of s[i:]
    return {t: int(np.count_nonzero(tail > t * fro * np.sqrt(m * w) / n)) for t in TOLS}

# block partition for strong admissibility
far = {id(t): [] for t in ALL}; near = []
def split(a, b):
    if admissible(a, b): far[id(a)].append(b); return
    if not a.kids and not b.kids: near.append((a, b)); return
    if a.kids and (not b.kids or len(a.idx) >= len(b.idx)):
        for c in a.kids: split(c, b)
    else:
        for c in b.kids: split(a, c)
split(root, root)
near_bytes = 16 * sum(len(a.idx) * len(b.idx) for a, b in near)
res = dict(matrix=path, ghz=ghz, unknowns=n, leaf=LEAF, leaves=len(leaves), levels=max(t.level for t in ALL), dense_bytes=16 * n * n, near_bytes=near_bytes, formats={}, rank_table=[])
B = lambda t: {x: 0 for x in TOLS}
hb, hl = B(0), B(0)
for t in ALL:
    partners = far[id(t)]
    if not partners: continue
    m = len(t.idx); cols = np.concatenate([p.idx for p in partners]); block = A[np.ix_(t.idx, cols)]; rk = ranks(block)
    for x in TOLS: hl[x] += 16 * min(rk[x] * (m + len(cols)), m * len(cols))
    res["rank_table"].append(dict(kind="list", level=t.level, m=m, w=len(cols), diam_wavelengths=t.diam / wavelength, ranks={str(x): rk[x] for x in TOLS}))
    start = 0
    for p in partners:
        w = len(p.idx); rk = ranks(block[:, start:start + w]); start += w
        for x in TOLS: hb[x] += 16 * min(rk[x] * (m + w), m * w)
res["formats"]["h_block"] = {str(x): near_bytes + hb[x] for x in TOLS}; res["formats"]["h_list"] = {str(x): near_bytes + hl[x] for x in TOLS}
print("h done", round(time.perf_counter() - t0), flush=True)

# HODLR
hod = B(0); diag = 16 * sum(len(t.idx) ** 2 for t in leaves)
for t in ALL:
    if t.kids:
        a, b = t.kids
        for p, q in ((a, b), (b, a)):
            rk = ranks(A[np.ix_(p.idx, q.idx)]); m, w = len(p.idx), len(q.idx)
            for x in TOLS: hod[x] += 16 * min(rk[x] * (m + w), m * w)
            res["rank_table"].append(dict(kind="hodlr", level=p.level, m=m, w=w, diam_wavelengths=p.diam / wavelength, ranks={str(x): rk[x] for x in TOLS}))
res["formats"]["hodlr"] = {str(x): diag + hod[x] for x in TOLS}
print("hodlr done", round(time.perf_counter() - t0), flush=True)

# nested bases: rank of each cluster against everything its basis must reach
def nested(reach, couple):
    """reach(t) -> column index set the basis of t must span; couple -> list of (a, b) cluster pairs joined by a small matrix"""
    rr, cr = {}, {}
    for t in ALL:
        if t is root: continue
        cols = reach(t)
        rr[id(t)] = ranks(A[np.ix_(t.idx, cols)]) if len(cols) else {x: 0 for x in TOLS}
        cr[id(t)] = ranks(A[np.ix_(cols, t.idx)]) if len(cols) else {x: 0 for x in TOLS}
        res["rank_table"].append(dict(kind=reach.__name__, level=t.level, m=len(t.idx), w=len(cols), diam_wavelengths=t.diam / wavelength, ranks={str(x): rr[id(t)][x] for x in TOLS}))
    total = B(0)
    for x in TOLS:
        s = 0
        for t in ALL:
            if t is root: continue
            for r in (rr, cr):
                k = min(r[id(t)][x], len(t.idx))
                s += len(t.idx) * k if not t.kids else sum(min(r[id(c)][x], len(c.idx)) for c in t.kids) * k     # leaf basis or transfer matrix
        for a, b in couple: s += min(rr[id(a)][x], len(a.idx)) * min(cr[id(b)][x], len(b.idx))
        total[x] = 16 * s
    return total
parent = {}
for t in ALL:
    for c in t.kids: parent[id(c)] = t
def far_reach(t):
    cols = []; u = t
    while u is not None:
        cols += [p.idx for p in far[id(u)]]; u = parent.get(id(u))
    return np.concatenate(cols) if cols else np.empty(0, int)
mask = np.ones(n, bool)
def complement(t):
    mask[:] = True; mask[t.idx] = False; return np.flatnonzero(mask)
h2 = nested(far_reach, [(a, b) for a in ALL for b in far[id(a)]]); res["formats"]["h2"] = {str(x): near_bytes + h2[x] for x in TOLS}
print("h2 done", round(time.perf_counter() - t0), flush=True)
hss = nested(complement, [(p, q) for t in ALL if t.kids for p, q in ((t.kids[0], t.kids[1]), (t.kids[1], t.kids[0]))]); res["formats"]["hss"] = {str(x): diag + hss[x] for x in TOLS}
res["seconds"] = time.perf_counter() - t0
json.dump(res, open(out, "w"), indent=1)
print(out, "n", n, "dense MiB %.0f" % (16 * n * n / 2**20), "near MiB %.0f" % (near_bytes / 2**20))
for f, v in res["formats"].items(): print("  %-8s" % f, "  ".join("%s: %7.1f MiB" % (x, v[x] / 2**20) for x in v))
