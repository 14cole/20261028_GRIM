"""The body estimate of a tilted metal box against a full-wave 3-D solution, with cross-pol.

    full_wave_box.py CHECKOUT

GHOST's own reference solver only does round bodies, which have no cross-pol on a waterline cut. So this
solves the electric-field integral equation on a box with edge (RWG) functions, time exp(+jwt). It first
checks itself against the exact series of a sphere. The estimate is read from the finished file, made from
a mesh in inches, and compared with this script's own look, V and H vectors: CAD axes +x right, +y nose,
+z up; here azimuth counts from the nose toward the left side; V toward decreasing elevation, H toward increasing
azimuth, as in SENTRi. About 45 seconds.
"""
import math
import struct
import sys
import tempfile
from pathlib import Path

root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root), str(root / "tools/GHOST")]

import numpy as np
from scipy.linalg import lu_factor, lu_solve
from scipy.sparse import coo_matrix
from scipy.special import spherical_jn, spherical_yn

from GRIM_Backend.datasets.grid import RcsGrid
from ghost_backend.assembly.mesh_estimate import estimate_body_from_mesh

C0 = 299792458.0
GHZ = 10.0
K = 2.0 * math.pi * GHZ * 1e9 / C0
WAVE = C0 / (GHZ * 1e9)
# Four points per triangle, exact to third order.
BARY = np.array([[1 / 3, 1 / 3, 1 / 3], [0.6, 0.2, 0.2], [0.2, 0.6, 0.2], [0.2, 0.2, 0.6]])
SHARE = np.array([-27 / 48, 25 / 48, 25 / 48, 25 / 48])


def static_part(points, tri):
    """Integrals of 1/R and r'/R over each triangle, one point per triangle (Wilton 1984)."""
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    height = np.einsum("ij,ij->i", points - tri[:, 0], normal)
    foot = points - height[:, None] * normal
    scalar, vector = np.zeros(len(points)), np.zeros((len(points), 3))
    for a in range(3):
        head, tail = tri[:, a], tri[:, (a + 1) % 3]
        along = tail - head
        along /= np.linalg.norm(along, axis=1)[:, None]
        out = np.cross(along, normal)
        low = np.einsum("ij,ij->i", head - foot, along)
        high = np.einsum("ij,ij->i", tail - foot, along)
        p0 = np.einsum("ij,ij->i", head - foot, out)
        near2 = p0 ** 2 + height ** 2
        r_low, r_high = np.sqrt(low ** 2 + near2), np.sqrt(high ** 2 + near2)
        tiny = near2 < 1e-24
        near2 = np.where(tiny, 1.0, near2)
        with np.errstate(divide="ignore", invalid="ignore"):
            f = np.log((r_high + high) / (r_low + low))
        # The same logarithm the other way around where both ends lie behind.
        behind = (high < 0) & (low < 0)
        with np.errstate(divide="ignore", invalid="ignore"):
            f = np.where(behind, np.log((r_low - low) / (r_high - high)), f)
        f = np.where(tiny, 0.0, f)
        d = np.abs(height)
        beta = (np.arctan2(p0 * high, near2 + d * r_high) - np.arctan2(p0 * low, near2 + d * r_low))
        scalar += p0 * f - d * np.where(tiny, 0.0, beta)
        vector += 0.5 * out * (near2 * f + high * r_high - low * r_low)[:, None]
    return scalar, vector + foot * scalar[:, None]


class FullWave:
    def __init__(self, triangles):
        points, corner = np.unique(np.round(triangles.reshape(-1, 3), 9), axis=0, return_inverse=True)
        corner = corner.reshape(-1, 3)
        self.tri = tri = points[corner]
        count = len(tri)
        self.area = area = 0.5 * np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
        # Local function a belongs to the side opposite corner a.
        sides = np.sort(np.stack([corner[:, [1, 2]], corner[:, [2, 0]], corner[:, [0, 1]]], 1).reshape(-1, 2), axis=1)
        _unique, edge, uses = np.unique(sides, axis=0, return_inverse=True, return_counts=True)
        assert np.all(uses == 2), "closed bodies only"
        edge = edge.ravel()
        first = np.zeros(len(uses), int)
        first[edge[::-1]] = np.arange(len(edge))[::-1]
        sign = np.where(first[edge] == np.arange(len(edge)), 1.0, -1.0)
        length = np.linalg.norm(tri[:, [1, 2, 0]] - tri[:, [2, 0, 1]], axis=2).ravel()
        self.gather = gather = coo_matrix((sign * length, (np.arange(3 * count), edge)), (3 * count, len(uses))).tocsr()
        self.at = np.einsum("qa,tax->tqx", BARY, tri)
        source = self.at.reshape(-1, 3)
        middle, size = tri.mean(1), np.sqrt(area).max()
        matrix = np.zeros((len(uses), len(uses)), complex)
        for start in range(0, count, 48):
            rows = np.arange(start, min(count, start + 48))
            test = self.at[rows].reshape(-1, 3)
            away = np.linalg.norm(test[:, None] - source[None], axis=2)
            near = np.repeat(np.linalg.norm(middle[rows][:, None] - middle[None], axis=2) < 4.0 * size, 4, axis=0)
            with np.errstate(divide="ignore", invalid="ignore"):
                green = np.exp(-1j * K * away) / away
                smooth = np.where(away < 1e-12, -1j * K, (np.exp(-1j * K * away) - 1.0) / away)
            green = np.where(np.repeat(near, 4, axis=1), smooth, green).reshape(len(test), count, 4) * SHARE * area[:, None]
            zero = green.sum(axis=2)
            one = np.einsum("psq,sqx->psx", green, self.at)
            p, s = np.nonzero(near)
            add0, add1 = static_part(test[p], tri[s])
            zero[p, s] += add0
            one[p, s] += add1
            zero, one = (x.reshape((len(rows), 4) + x.shape[1:]) / (4.0 * math.pi) for x in (zero, one))
            weight = SHARE * area[rows][:, None]
            block = np.zeros((len(rows), 3, count, 3), complex)
            charge = np.einsum("tq,tqs->ts", weight, zero) / (area[rows][:, None] * area[None])
            for a in range(3):
                arm = (self.at[rows] - tri[rows, a][:, None]) * weight[..., None] / (2.0 * area[rows])[:, None, None]
                for b in range(3):
                    current = one - tri[None, None, :, b] * zero[..., None]
                    block[:, a, :, b] = (np.einsum("tqx,tqsx->ts", arm, current) / (2.0 * area)
                                         - charge / K ** 2)
            block = block.reshape(3 * len(rows), 3 * count)
            local = gather[3 * start:3 * start + 3 * len(rows)]
            matrix += local.T @ (gather.T @ block.T).T
        self.solver = lu_factor(0.5 * (matrix + matrix.T))

    def excited(self, looks, vector):
        """Tested incident fields, or the far field of every function."""
        wave = np.exp(1j * K * np.einsum("tqx,lx->ltq", self.at, looks)) * SHARE
        local = []
        for a in range(3):
            arm = self.at - self.tri[:, a][:, None]
            local.append(0.5 * np.einsum("ltq,tqx,lx->lt", wave, arm, vector))
        return self.gather.T @ np.stack(local, 2).reshape(len(looks), -1).T

    def fields(self, looks, v, h):
        in_v, in_h = self.excited(looks, v), self.excited(looks, h)
        out_v, out_h = lu_solve(self.solver, in_v), lu_solve(self.solver, in_h)
        return -np.stack([(in_v * out_v).sum(0), (in_h * out_h).sum(0), (in_h * out_v).sum(0)], 1) / (4.0 * math.pi)


def box(sides, step):
    """A closed box, each side cut into squares of about ``step``, two triangles each."""
    found = []
    for axis in range(3):
        u, w = (axis + 1) % 3, (axis + 2) % 3
        nu, nw = (max(2, round(sides[a] / step)) for a in (u, w))
        gu, gw = np.linspace(-0.5, 0.5, nu + 1) * sides[u], np.linspace(-0.5, 0.5, nw + 1) * sides[w]
        for end in (-0.5, 0.5):
            for i in range(nu):
                for j in range(nw):
                    p = np.zeros((4, 3))
                    p[:, axis] = end * sides[axis]
                    p[:, u], p[:, w] = gu[[i, i + 1, i + 1, i]], gw[[j, j, j + 1, j + 1]]
                    quad = [p[[0, 1, 2]], p[[0, 2, 3]]]
                    found += quad if end > 0 else [q[::-1] for q in quad]
    return np.array(found)


def ball(radius, cuts):
    s = math.sqrt(0.5)
    tri = np.array([[(x, 0, 0), (0, y, 0), (0, 0, z)] if x * y * z > 0 else [(0, y, 0), (x, 0, 0), (0, 0, z)]
                    for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float)
    for _ in range(cuts):
        a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
        ab, bc, ca = a + b, b + c, c + a
        tri = np.concatenate([np.stack(q, 1) for q in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca))])
        tri /= np.linalg.norm(tri, axis=2)[..., None]
    return radius * tri


def exact_ball(radius):
    """Backscattered amplitude of a metal sphere, exp(+jwt), phase at its center.

    For a large sphere it tends to -radius/2 * exp(2j*k*radius): the field of a mirror one radius closer.
    """
    x = K * radius
    n = np.arange(1, int(x) + 25)
    j, y = spherical_jn(n, x), spherical_yn(n, x)
    dj = j + x * spherical_jn(n, x, True)
    dy = y + x * spherical_yn(n, x, True)
    a, b = dj / (dj - 1j * dy), j / (j - 1j * y)
    return 1j * np.sum((-1.0) ** n * (2 * n + 1) * (a - b)) / (2.0 * K)


def turned(points, angles):
    a, b, c = np.radians(angles)
    rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    ry = np.array([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]])
    rx = np.array([[1, 0, 0], [0, math.cos(c), -math.sin(c)], [0, math.sin(c), math.cos(c)]])
    return points @ (rz @ ry @ rx).T


def nose_azimuth():
    """Where the files of this version have the nose, +y: at 90 since UPD-070 (azimuth in the axes of the mesh), at 0 before."""
    from ghost_backend.assembly import mesh_estimate
    return float(getattr(mesh_estimate, "NOSE_AZIMUTH_DEG", 0.0))


def radar(azimuth, elevation):
    """Look, V and H vectors in the CAD frame; azimuth counts from the nose."""
    a, e = np.radians(azimuth), np.radians(elevation)
    nose, left, up = np.array([0.0, 1.0, 0.0]), np.array([-1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0])
    around = np.cos(a)[:, None] * nose + np.sin(a)[:, None] * left
    return (np.cos(e) * around + np.sin(e) * up, np.sin(e) * around - np.cos(e) * up,
            np.cos(a)[:, None] * left - np.sin(a)[:, None] * nose)


def estimated(triangles, azimuth, elevations):
    """VV, HH and VH of the finished file, (azimuth from the nose, elevation, channel)."""
    looks = (np.asarray(azimuth) + nose_azimuth()) % 360.0
    order = np.argsort(looks)
    with tempfile.TemporaryDirectory() as folder:
        mesh = Path(folder, "box.stl")
        facet = np.zeros((len(triangles), 12), "<f4")
        facet[:, 3:] = (triangles / 0.0254).reshape(-1, 9)
        mesh.write_bytes(bytes(80) + struct.pack("<I", len(facet)) + b"".join(row.tobytes() + b"\0\0" for row in facet))
        made = estimate_body_from_mesh(str(mesh), units="inches", output_grim=str(Path(folder, "box.grim")),
                                       frequencies_ghz=[GHZ], azimuths_deg=looks[order], elevations_deg=elevations)
        saved = RcsGrid.load(made["output"])
        assert np.allclose(saved.azimuths, looks[order]) and np.allclose(saved.elevations, elevations)
        assert saved._declared_scalar_metadata("polarization_basis") == "earth V/H"
        names = [str(name) for name in saved.polarizations]
        field = saved.rcs[np.argsort(order)] / math.sqrt(4.0 * math.pi)  # sigma = 4 pi |F|^2
    return np.stack([field[:, :, 0, names.index(name)] for name in ("VV", "HH", "VH")], axis=-1)


def decibels(field):
    return 20.0 * np.log10(np.abs(field) * math.sqrt(4.0 * math.pi) + 1e-12)


if __name__ == "__main__":
    look, v, h = radar(np.array([57.0]), 23.0)
    radius = 0.45 * WAVE
    large = 12.0 * WAVE
    assert abs(exact_ball(large) / (-0.5 * large * np.exp(2j * K * large)) - 1.0) < 0.02
    sphere = ball(radius, 3)
    # A sphere of flat triangles is a little too small; give it the right volume.
    volume = np.einsum("ij,ij->i", sphere[:, 0], np.cross(sphere[:, 1], sphere[:, 2])).sum() / 6.0
    sphere *= (4.0 / 3.0 * math.pi * radius ** 3 / volume) ** (1 / 3)
    solved, exact = FullWave(sphere).fields(look, v, h)[0], exact_ball(radius)
    print(f"sphere: solved VV {solved[0]:.5f} HH {solved[1]:.5f} VH {solved[2]:.1e}, exact {exact:.5f}")
    good = abs(solved[0] / exact - 1.0) < 0.03 and abs(solved[1] / exact - 1.0) < 0.03

    sides = np.array([2.4, 1.5, 0.9]) * WAVE
    angles, azimuth, elevations = (20.0, 35.0, 25.0), np.arange(0.0, 360.0, 2.0), (0.0, 30.0)
    exact = FullWave(turned(box(sides, WAVE / 8.5), angles))
    print(f"box: {len(exact.tri)} triangles")
    estimate = estimated(turned(box(sides, 9.0), angles), azimuth, elevations)
    for at, elevation in enumerate(elevations):
        true, found = exact.fields(*radar(azimuth, elevation)), estimate[:, at]
        for channel, name in enumerate(("VV", "HH", "VH")):
            t, f = true[:, channel], found[:, channel]
            mean = lambda x: 10.0 * math.log10(np.mean(np.abs(x) ** 2) * 4.0 * math.pi)
            likeness = np.vdot(t, f) / np.linalg.norm(t) / np.linalg.norm(f)
            strong = np.abs(t) > 0.3 * np.abs(t).max()
            apart = np.abs(decibels(f) - decibels(t))[strong]
            print(f"elevation {elevation:4.0f}  {name}: average {mean(t):6.1f} dBsm, estimate {mean(f) - mean(t):+5.2f} dB, "
                  f"likeness {abs(likeness):.3f} at {np.degrees(np.angle(likeness)):+6.1f} deg, "
                  f"strong looks differ {np.median(apart):.2f} dB (median)")
            if name != "VH" and (abs(mean(f) - mean(t)) > 1.5 or likeness.real < 0.9):
                good = False
            if name == "VH" and likeness.real < 0.6:
                good = False
    print("ALL RIGHT" if good else "DIFFERENT")
    sys.exit(0 if good else 1)
