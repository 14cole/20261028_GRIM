"""Pair-level fixtures, an independent reference, and a driver for shipping's thin_gap_moments.

  python pairs.py make <fixtures.npz>                        build the fixture table (seeded)
  python pairs.py ref <fixtures.npz> <out.npz> [i0 i1]       my reference for pairs i0..i1
  GRIM_ROOT=<tree> python pairs.py run <fixtures.npz> <out.npz> <native|numpy> <single|batch> [part nparts every]
  python pairs.py merge <out.npz> <part files...>
The reference never imports GHOST: local frame in 60-digit arithmetic from the stored floats, then composite
Gauss-Legendre graded dyadically toward the foot point (inner) and toward the ends and foot crossings (outer)."""
import sys, json, time
import numpy as np
from scipy.special import hankel2e, j0, j1, y0, y1
import mpmath as mp
mp.mp.dps = 60
DEG = 3
CAP = 3 << 30          # address-space cap for one shipping call
LIMIT = 45.0           # seconds for one shipping call


def motion(points, angle_deg, shift):
    a = np.deg2rad(angle_deg); R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    return points @ R.T + shift


def build(shape, L, ratio, gap, h, tilt, T, angle, reverse, obs_is_outer):
    """Inner panel on the x axis from 0 to L; outer panel of length ratio L.  Returns obs (p0,p1), src (p0,p1)."""
    inner = np.array([[0., 0.], [L, 0.]])
    start = np.array([L * (1 + gap), h * L]) if shape == "end" else np.array([0.2 * L, h * L])
    outer = np.array([start, start + ratio * L * np.array([np.cos(tilt), np.sin(tilt)])])
    shift = T * L * np.array([np.cos(0.7), np.sin(0.7)])
    inner, outer = motion(inner, angle, shift), motion(outer, angle, shift)
    if reverse: inner, outer = inner[::-1], outer[::-1]
    return (outer, inner) if obs_is_outer else (inner, outer)


def normal_of(p):
    d = p[1] - p[0]; return np.array([d[1], -d[0]]) / np.hypot(*d)


def make(path):
    rng = np.random.default_rng(20261201); rows = []
    H = [0, 1e-12, 1e-9, 1e-7, 3e-6, 6e-6, 8e-6, 1e-5, 1e-4, 1e-3, 1e-2, 4e-2]; TT = [0, 1, 1e2, 1e4, 1e6]
    def add(family, shape, L, ratio, gap, h, tilt, T, angle, reverse, obs_outer, kL, lossy, deriv_obs, degree):
        obs, src = build(shape, L, ratio, gap, h, tilt, T, angle, reverse, obs_outer); k = kL / L * (1 - 0.1j if lossy else 1)
        rows.append(dict(family=family, shape=shape, L=L, ratio=ratio, gap=gap, h=h, tilt=tilt, T=T, angle=angle, reverse=reverse, obs_outer=obs_outer, kL=kL,
                         lossy=lossy, deriv_obs=deriv_obs, degree=degree, o0=obs[0], o1=obs[1], s0=src[0], s1=src[1], on=normal_of(obs), sn=normal_of(src), k=k))
    # translation ladders: every base shape, selected heights, all translations
    for shape in ("end", "face"):
        for ratio in (0.3, 0.7, 1.0):
            for h in (0, 1e-7, 8e-6, 1e-5, 1e-4):
                if shape == "face" and h == 0: continue
                for T in TT:
                    for lossy in (False, True):
                        add("ladder", shape, 1e-2, ratio, 1e-3, h, 0.0, T, 17.0, False, True, 3.0, lossy, True, 3)
    # random subset of the full product
    for _ in range(700):
        shape = rng.choice(["end", "face"]); h = float(rng.choice(H))
        if shape == "face" and h == 0: h = 1e-7
        add("random", str(shape), float(rng.choice([1e-4, 1e-2, 1.0, 1e2])), float(rng.choice([0.3, 0.7, 1.0])), float(rng.choice([1e-2, 1e-3, 1e-4])), h,
            float(rng.choice([0, 1e-7, 1e-5, 1e-3])) if shape == "end" else 0.0, float(rng.choice(TT)), float(rng.choice([0, 17, 45, 89.9])), bool(rng.integers(2)),
            bool(rng.integers(2)), float(rng.choice([0.3, 3, 30])), bool(rng.integers(2)), bool(rng.integers(2)), int(rng.choice([1, 3])))
    # should still refuse: touching within roundoff
    for h, gap in ((1e-14, 1e-14), (1e-15, 1e-15), (0.0, 1e-15)):
        add("refuse", "end", 1e-2, 0.7, gap, h, 0.0, 0.0, 17.0, False, True, 3.0, False, True, 3)
    for h in (1e-13, 1e-15):
        add("refuse", "face", 1e-2, 0.7, 1e-3, h, 0.0, 0.0, 17.0, False, True, 3.0, False, True, 3)
    # Codex's counterexample (patchcheck/REVIEW.md), at its original and translated origins, plus further translations
    for origin in ((2., -2 / 3), (3., -1.), (30., -10.), (300., -100.), (0., 0.)):
        for k in (81.0, 126.2 - 4.2j):
            for deriv in (True, False):
                v = .001 * np.array([np.cos(np.deg2rad(219.)), np.sin(np.deg2rad(219.))]); n = np.array([-v[1], v[0]]); o = np.array(origin); dx = .042; hh = 7e-6
                x = np.array([o + (1 + dx) * v + hh * n, o + (1.6 + dx) * v + 1.3 * hh * n])[::-1]; y = np.array([o, o + v])[::-1]
                rows.append(dict(family="codex", shape="end", L=1e-3, ratio=0.6, gap=dx, h=hh, tilt=0.0, T=float(np.hypot(*origin) / 1e-3), angle=219.0, reverse=True, obs_outer=True,
                                 kL=abs(k) * 1e-3, lossy=bool(np.imag(k)), deriv_obs=deriv, degree=3, o0=x[0], o1=x[1], s0=y[0], s1=y[1], on=normal_of(x), sn=normal_of(y), k=complex(k)))
    keys = rows[0].keys(); np.savez(path, **{key: np.array([r[key] for r in rows]) for key in keys}); print(len(rows), "pairs")


def load(path):
    z = np.load(path); return [{key: z[key][i] for key in z.files} for i in range(len(z["L"]))]


# ---- reference -------------------------------------------------------------------------------------------------
def _graded(p, q, depth, order):
    """Gauss nodes and weights on [p, q] (arrays), graded dyadically toward p."""
    t, w = np.polynomial.legendre.leggauss(order); t, w = .5 * (t + 1), .5 * w
    edges = np.r_[0., 2.0 ** -np.arange(depth, -1, -1.)]                       # 0, 2^-depth, ..., 1
    lo, wd = edges[:-1], np.diff(edges); frac = (lo[:, None] + wd[:, None] * t).ravel(); fw = (wd[:, None] * w).ravel()
    span = (q - p)[..., None]; return p[..., None] + span * frac, span * fw


def _kern(k, r, want_k):
    k = complex(k)
    if k.imag == 0:
        kr = k.real * r; g = .25 * y0(kr) + .25j * j0(kr); d = (.25 * k.real * y1(kr) + .25j * k.real * j1(kr)) if want_k else None
    else:
        a = k * r; ph = np.exp(-1j * a); g = .25j * hankel2e(0, a) * ph; d = .25j * k * hankel2e(1, a) * ph if want_k else None
    return g, d


def reference(row, order=16, extra=0):
    """S, K monomial blocks [obs power, src power] (degree 3) from the stored floats."""
    F = lambda v: [mp.mpf(float(x)) for x in v]
    o0, o1, s0, s1 = F(row["o0"]), F(row["o1"]), F(row["s0"]), F(row["s1"]); n = F(row["on"] if row["deriv_obs"] else row["sn"])
    a = [o1[0] - o0[0], o1[1] - o0[1]]; b = [s1[0] - s0[0], s1[1] - s0[1]]; c = [o0[0] - s0[0], o0[1] - s0[1]]
    Lb = mp.sqrt(b[0] ** 2 + b[1] ** 2); La = mp.sqrt(a[0] ** 2 + a[1] ** 2); e = [b[0] / Lb, b[1] / Lb]
    dot = lambda u, v: u[0] * v[0] + u[1] * v[1]; crs = lambda u, v: u[1] * v[0] - u[0] * v[1]          # height = d_y e_x - d_x e_y
    A0, A1, H0, H1 = (float(x) for x in (dot(c, e), dot(a, e), crs(c, e), crs(a, e))); N0, N1, N2 = (float(x) for x in (dot(n, c), dot(n, a), dot(n, b)))
    Lb, La = float(Lb), float(La)
    # closest approach, for the grading depth
    cand = [np.hypot(A0 + x * A1 - y * Lb, H0 + x * H1) for x in (0., 1.) for y in (0., 1.)]
    for x in (0., 1.):
        t = A0 + x * A1
        if 0 <= t <= Lb: cand.append(abs(H0 + x * H1))
    for y in (0., 1.):                                                              # src end projected on the obs panel
        den = A1 * A1 + H1 * H1; x = -((A0 - y * Lb) * A1 + H0 * H1) / den
        if 0 <= x <= 1: cand.append(np.hypot(A0 + x * A1 - y * Lb, H0 + x * H1))
    dmin = min(cand)
    if not dmin > 0: return None
    depth = int(min(50, np.ceil(np.log2(max(La, Lb) / dmin)) + 6)) + extra
    # outer breakpoints: ends and the foot crossings of the source ends
    br = [0., 1.]
    if A1 != 0:
        for y in (0., Lb):
            x = (y - A0) / A1
            if 1e-15 < x < 1 - 1e-15: br.append(x)
    br = np.unique(br); xs, ws = [], []
    for lo, hi in zip(br[:-1], br[1:]):
        mid = .5 * (lo + hi)
        for p, q in ((lo, mid), (hi, mid)):
            x, w = _graded(np.array(p), np.array(q), depth, order); xs.append(x.ravel()); ws.append(abs(w).ravel())
    xi, wx = np.concatenate(xs), np.concatenate(ws) * La
    t = A0 + xi * A1; hgt = H0 + xi * H1; u0, u1 = -t, Lb - t
    inside = (t > 0) & (t < Lb); left = t <= 0
    z = np.zeros_like(t)
    p1 = np.where(inside, z, np.where(left, u0, u1)); q1 = np.where(inside, u0, np.where(left, u1, u0))
    p2 = z; q2 = np.where(inside, u1, z)
    S = np.zeros((DEG + 1, DEG + 1), complex); K = np.zeros_like(S)
    for p, q in ((p1, q1), (p2, q2)):
        for i0 in range(0, len(xi), 512):
            sl = slice(i0, i0 + 512); u, w = _graded(p[sl], q[sl], depth, order); w = abs(w)
            r = np.sqrt(u * u + (hgt[sl] ** 2)[:, None]); eta = (t[sl][:, None] + u) / Lb
            g, d = _kern(row["k"], np.maximum(r, 1e-300), True)
            ndot = N0 + xi[sl][:, None] * N1 - eta * N2
            v = np.where(r > 0, -d / np.maximum(r, 1e-300) * ndot, 0) * (1.0 if row["deriv_obs"] else -1.0)
            g = np.where(w > 0, g, 0); v = np.where(w > 0, v, 0)
            ep = np.stack([eta ** m for m in range(DEG + 1)], -1) * w[..., None]            # (P, Q, 4)
            xp = np.stack([xi[sl] ** m for m in range(DEG + 1)], -1) * wx[sl][:, None]       # (P, 4)
            S += np.einsum("pa,pqb,pq->ab", xp, ep, g); K += np.einsum("pa,pqb,pq->ab", xp, ep, v)
    return np.stack([S, K])


def run_ref(fx, out, i0=0, i1=None):
    rows = load(fx); i1 = len(rows) if i1 is None else i1; res = np.full((len(rows), 2, 4, 4), np.nan, complex); spread = np.full((len(rows), 2), np.nan); t0 = time.time()
    for i in range(i0, min(i1, len(rows))):
        lo, hi = (12, 16) if rows[i]["kL"] < 10 else (30, 40)          # long panels in wavelengths need the higher orders
        a = reference(rows[i], lo, 0)
        if a is None: continue
        b = reference(rows[i], hi, 3); res[i] = b
        nb = np.linalg.norm(b.reshape(2, -1), axis=1); spread[i] = np.linalg.norm((a - b).reshape(2, -1), axis=1) / np.maximum(nb, 1e-300)
        if i % 50 == 0: print(i, time.time() - t0, spread[i], flush=True)
    np.savez(out, ref=res, spread=spread)


# ---- shipping driver -------------------------------------------------------------------------------------------
def run_ship(fx, out, kernels, mode):
    import os
    sys.path.insert(0, os.path.join(os.environ["GRIM_ROOT"], "tools", "GHOST"))
    from ghost_backend.twod.assembly import thin_gap as tg
    from ghost_backend.twod.assembly.native import near as native
    if kernels == "numpy": native.ENABLED = False
    rows = load(fx); res = np.full((len(rows), 2, 4, 4), np.nan, complex); status = np.zeros(len(rows), int); msg = {}; qual = np.zeros(len(rows), bool); secs = np.zeros(len(rows))
    def call(idx):
        r = [rows[i] for i in idx]; st = lambda key: np.array([x[key] for x in r], float)
        return tg.thin_gap_moments((st("o0"), st("o1"), st("on")), (st("s0"), st("s1"), st("sn")), complex(r[0]["k"]), bool(r[0]["deriv_obs"]), degree=int(r[0]["degree"]))
    for i, r in enumerate(rows):
        gap = min(np.hypot(*(p - q)) for p in (r["o0"], r["o1"]) for q in (r["s0"], r["s1"]))       # endpoint gap is enough for the flag
        qual[i] = bool(tg.qualifies(r["o0"][None], r["o1"][None], r["s0"][None], r["s1"][None], np.array([gap]))[0])
    if mode == "single":
        groups = [[i] for i in range(len(rows))]
    else:                                                    # mixed batches of the pairs that returned singly: same k, convention and degree; shuffled
        ok = np.load(out.replace("_batch", "_single"))["status"] == 1
        keys = {}
        for i, r in enumerate(rows):
            if ok[i]: keys.setdefault((complex(r["k"]), bool(r["deriv_obs"]), int(r["degree"])), []).append(i)
        rng = np.random.default_rng(5); groups = [list(rng.permutation(v)) for v in keys.values()]
    import pickle, select, signal, resource
    def isolated(idx):
        """One call in a forked child with a 3 GB address-space cap and a 45 s limit.  Returns (code, payload)."""
        rd, wr = os.pipe(); pid = os.fork()
        if pid == 0:
            os.close(rd); resource.setrlimit(resource.RLIMIT_AS, (CAP, CAP))
            try: ans = (1, call(idx))
            except FloatingPointError as exc: ans = (2, str(exc)[:160])
            except MemoryError: ans = (3, "memory cap")
            except BaseException as exc: ans = (5, repr(exc)[:160])
            try:
                with os.fdopen(wr, "wb") as fh: pickle.dump(ans, fh)
            finally: os._exit(0)
        os.close(wr); buf = b""; end = time.time() + LIMIT; ans = None
        with os.fdopen(rd, "rb") as fh:
            while True:
                left = end - time.time()
                if left <= 0 or not select.select([fh], [], [], left)[0]: os.kill(pid, signal.SIGKILL); ans = (4, "time limit"); break
                chunk = os.read(fh.fileno(), 1 << 20)
                if not chunk: break
                buf += chunk
        _, st = os.waitpid(pid, 0)
        if ans is None:
            try: ans = pickle.loads(buf)
            except Exception: ans = (3, "killed, signal %d" % (st & 127))
        return ans
    part, nparts, every = (int(x) for x in sys.argv[6:9]) if len(sys.argv) > 6 else (0, 1, 1)      # this worker's share; every-th pair only
    groups = [g for g in groups if mode == "batch" or g[0] % every == 0][part::nparts]
    done = 0
    for idx in groups:
        t0 = time.perf_counter(); code, got = isolated(idx); d = int(rows[idx[0]]["degree"]) + 1
        for j, i in enumerate(idx):
            status[i] = code
            if code == 1: res[i, :, :d, :d] = got[j]
        if code != 1: msg[int(idx[0])] = got
        for i in idx: secs[i] = (time.perf_counter() - t0) / len(idx)
        done += 1
        if done % 100 == 0 or secs[idx[0]] * len(idx) > 30: print("group", done, "of", len(groups), "first pair", int(idx[0]), "code", code, "seconds %.1f" % (secs[idx[0]] * len(idx)), flush=True)
    np.savez(out, res=res, status=status, qualifies=qual, seconds=secs); json.dump(msg, open(out.replace(".npz", ".msg.json"), "w"), indent=0)
    print(out, "status counts", np.bincount(status, minlength=6).tolist(), "seconds %.1f" % secs.sum(), flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "make": make(sys.argv[2])
    elif sys.argv[1] == "ref": run_ref(sys.argv[2], sys.argv[3], *(int(x) for x in sys.argv[4:6]))
    elif sys.argv[1] == "merge":
        z = [np.load(p) for p in sys.argv[3:]]; out = {key: z[0][key].copy() for key in z[0].files}
        for a in z[1:]:
            m = a["status"] != 0
            for key in ("res", "status", "seconds"): out[key][m] = a[key][m]
        np.savez(sys.argv[2], **out); print(sys.argv[2], "status counts", np.bincount(out["status"], minlength=6).tolist(), "seconds %.1f" % out["seconds"].sum())
    else: run_ship(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
