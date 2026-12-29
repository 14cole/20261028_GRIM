"""My own helpers: meshes, GRIM's PO in CAD axes, brute-force ray tracing, and a full-wave solution."""
import math, struct, sys
import os; os.makedirs("out", exist_ok=True)
import numpy as np

C0 = 299792458.0


def rot(axis, deg):
    a = np.asarray(axis, float); a = a / np.linalg.norm(a)
    t = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def quad(p, q, r, s, n=1, m=1):
    """Quad p,q,r,s (counterclockwise seen from outside) cut n x m, two triangles each."""
    p, q, r, s = (np.asarray(x, float) for x in (p, q, r, s))
    u, v = np.linspace(0, 1, n + 1), np.linspace(0, 1, m + 1)
    at = lambda a, b: (1 - a) * (1 - b) * p + a * (1 - b) * q + a * b * r + (1 - a) * b * s
    out = []
    for i in range(n):
        for j in range(m):
            a, b, c, d = at(u[i], v[j]), at(u[i + 1], v[j]), at(u[i + 1], v[j + 1]), at(u[i], v[j + 1])
            out += [[a, b, c], [a, c, d]]
    return np.array(out)


def box(lo, hi, n=(1, 1, 1)):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    nx, ny, nz = n
    return np.concatenate([
        quad((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1), nx, ny),
        quad((x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0), nx, ny),
        quad((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), ny, nz),
        quad((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), ny, nz),
        quad((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1), nx, nz),
        quad((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), nx, nz)])


def both_sides(tri):
    return np.concatenate([tri, tri[:, ::-1]])


def revolve(line, sides, turn0=0.0, stagger=False):
    """Body of revolution about z from points (radius, height), top to bottom, outward triangles."""
    line = np.asarray(line, float)
    out = []
    for i in range(len(line) - 1):
        (r0, z0), (r1, z1) = line[i], line[i + 1]
        for j in range(sides):
            a, b = (turn0 + 2 * math.pi * (j + s) / sides for s in (0, 1))
            p = lambda r, z, t: (r * math.cos(t), r * math.sin(t), z)
            A, B, C, D = p(r0, z0, a), p(r0, z0, b), p(r1, z1, a), p(r1, z1, b)
            if r1 > 0: out.append([A, C, D])
            if r0 > 0: out.append([A, D, B])
    return np.array(out, float)


def write_stl(path, tri):
    tri = np.asarray(tri, np.float32)
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]).astype(np.float32)
    rec = np.zeros(len(tri), np.dtype([("n", "<3f4"), ("v", "<9f4"), ("a", "<u2")]))
    rec["n"], rec["v"] = n, tri.reshape(-1, 9)
    with open(path, "wb") as f:
        f.write(b"\0" * 80 + struct.pack("<I", len(tri)) + rec.tobytes())
    return str(path)


def looks(az, el):
    """Unit vectors to the radar, V (toward decreasing elevation) and H (toward increasing azimuth), CAD axes."""
    a, e = np.radians(np.broadcast_arrays(np.asarray(az, float), np.asarray(el, float)))
    a, e = a.ravel(), e.ravel()
    d = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], 1)
    h = np.stack([-np.sin(a), np.cos(a), 0 * a], 1)
    v = np.stack([np.cos(a) * np.sin(e), np.sin(a) * np.sin(e), -np.cos(e)], 1)
    return d, v, h


def grim(tri, az, el, ghz, bounces=1, impedance=None, skin=None, shape=None, body=None, workers=1, full=False):
    """GRIM's (VV, HH, VH) for pairs of az and el (CAD axes, meters): (look, frequency, 3)."""
    from GRIM_Backend.geometry.frames import to_axis_frame, CAD2AXIS
    from GRIM_Backend.po.calculation.mesh_estimate import MeshBody, MeshShape
    d, v, h = looks(az, el)
    if body is None:
        shape = MeshShape(to_axis_frame(np.asarray(tri, float)), skin=skin) if shape is None else shape
        body = MeshBody(shape, bounces=bounces)
    dd = d @ CAD2AXIS.T
    f = body.fields(dd, ghz, impedance=impedance, workers=workers)
    from ghost_backend.assembly.line_expansion import _pol_unit_vectors
    vt, ht = _pol_unit_vectors(dd)
    v, h = v @ CAD2AXIS.T, h @ CAD2AXIS.T
    S = np.empty(f.shape[:2] + (2, 2), complex)
    S[..., 0, 0], S[..., 1, 1], S[..., 0, 1], S[..., 1, 0] = f[..., 0], f[..., 1], f[..., 2], f[..., 2]
    B = np.empty((len(dd), 2, 2))
    B[:, 0, 0], B[:, 0, 1] = (vt * v).sum(1), (vt * h).sum(1)
    B[:, 1, 0], B[:, 1, 1] = (ht * v).sum(1), (ht * h).sum(1)
    R = np.einsum("nai,nfab,nbj->nfij", B, S, B)
    out = np.stack([R[..., 0, 0], R[..., 1, 1], R[..., 0, 1]], -1)
    return (out, body) if full else out


def db(F):
    return 10 * np.log10(np.maximum(4 * np.pi * np.abs(F) ** 2, 1e-30))


# ---------------------------------------------------------------- brute-force rays (flat faces)
def hit_all(tri, o, d, tmin, chunk=4000):
    """Nearest triangle and distance for each ray, by testing every triangle (Moeller-Trumbore)."""
    a, e1, e2 = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    best, face = np.full(len(o), np.inf), np.full(len(o), -1)
    for i in range(0, len(o), chunk):
        O, D = o[i:i + chunk, None], d[i:i + chunk, None]
        p = np.cross(D, e2[None])
        det = (p * e1[None]).sum(-1)
        with np.errstate(divide="ignore", invalid="ignore"):
            inv = 1.0 / det
            s = O - a[None]
            u = (s * p).sum(-1) * inv
            q = np.cross(s, e1[None])
            v = (q * D).sum(-1) * inv
            t = (q * e2[None]).sum(-1) * inv
        ok = (np.abs(det) > 0) & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > tmin)
        t = np.where(ok, t, np.inf)
        j = t.argmin(1)
        best[i:i + chunk] = t[np.arange(len(j)), j]
        face[i:i + chunk] = np.where(np.isfinite(best[i:i + chunk]), j, -1)
    return face, best


def sbr(tri, az, el, ghz, rays=300, bounces=60, R=None, per_bounce=False):
    """My own shooting and bouncing rays: an even grid of parallel rays on flat faces, all bounces.

    At every place where a ray lands on the front of a face that the radar sees, the physical-optics
    current radiates back; the ray's tube has the same cross-section everywhere (flat faces).
    Outward triangles. Returns (VV, HH, HV, VH) per look, one frequency.
    """
    d_, v_, h_ = looks(az, el)
    k = 2 * math.pi * ghz * 1e9 / C0
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]
    ext = np.ptp(tri.reshape(-1, 3), axis=0).max(); mid = 0.5 * (tri.reshape(-1, 3).min(0) + tri.reshape(-1, 3).max(0))
    lift = 1e-7 * ext
    res = np.zeros((len(d_), bounces if per_bounce else 1, 4), complex)
    for L, (d, v, h) in enumerate(zip(d_, v_, h_)):
        ang = 0.3; e1 = math.cos(ang) * v + math.sin(ang) * h; e2 = np.cross(d, e1)
        c = tri.reshape(-1, 3) - mid
        lo = np.array([(c @ e1).min(), (c @ e2).min()]); hi = np.array([(c @ e1).max(), (c @ e2).max()])
        step = (hi - lo).max() / rays
        g1, g2 = (np.arange(lo[i] + 0.5 * step, hi[i], step) for i in (0, 1))
        G1, G2 = np.meshgrid(g1, g2, indexing="ij")
        top = (c @ d).max() + 0.05 * ext
        o = mid + G1.ravel()[:, None] * e1 + G2.ravel()[:, None] * e2 + top * d
        D = np.tile(-d, (len(o), 1)); s = -(o @ d)          # phase path counted from the plane through the origin
        E = np.stack([np.tile(v, (len(o), 1)), np.tile(h, (len(o), 1))], 1)          # field sent as V, as H
        da = step * step
        for b in range(bounces):
            f, t = hit_all(tri, o, D, lift)
            on = f >= 0
            o, D, E, s, f, t = o[on], D[on], E[on], s[on], f[on], t[on]
            front = (D * n[f]).sum(1) < -1e-9
            o, D, E, s, f, t = (x[front] for x in (o, D, E, s, f, t))
            if not len(o): break
            p = o + t[:, None] * D; s = s + t; N = n[f]
            sees = N @ d > 1e-9
            if b > 0 and sees.any():
                w = np.flatnonzero(sees)
                clear = hit_all(tri, p[w] + 10 * lift * N[w], np.tile(d, (len(w), 1)), lift)[0] < 0
                sees[w] = clear
            w = np.flatnonzero(sees)
            c_ = -(D[w] * N[w]).sum(1)
            # J = 2 n x H, H = D x E ; backscattered amplitude for receive polarization r
            Hf = np.cross(D[w][:, None], E[w]); J = 2 * np.cross(N[w][:, None], Hf)
            ph = np.exp(1j * k * (p[w] @ d - s[w])) * da / c_
            for q, (rec, sent) in enumerate(((v, 0), (h, 1), (h, 0), (v, 1))):
                res[L, b if per_bounce else 0, q] += (-1j * k / (4 * math.pi)) * -1 * -((J[:, sent] @ rec) * ph).sum()
            o = p + lift * N
            E = -E + 2 * np.einsum("npj,nj->np", E, N)[..., None] * N[:, None]
            D = D - 2 * (D * N).sum(1)[:, None] * N
    return res if per_bounce else res[:, 0]
