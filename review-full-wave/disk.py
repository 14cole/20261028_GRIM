"""Reference adapter for the existing GHOST BoR engine at ababc8cf5."""

import sys
from check import *
from scipy.spatial import Delaunay

az = np.arange(181)
freq = 1.5
wave = c0 / 1e9 / freq
R = 0.58


def profile(thickness, duct=False):
    u = thickness / 2
    return (
        [(0, u), (R, u), (R, 0), (R, -u), (0, -u)]
        if not duct
        else [
            (0, -u + 0.1),
            (0.33, -u + 0.1),
            (0.33, u),
            (R, u),
            (R, 0),
            (R, -u),
            (0, -u),
        ]
    )


def reference(thickness, coats, refinement=1, duct=False):
    sys.path.insert(0, str(Path("../tools/GHOST").resolve()))
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry

    p = profile(thickness, duct)
    text = "title: disk\n"
    skins = "IBCS_Resistances:\n"
    for i, ((a, b), (c, d), z) in enumerate(zip(p, p[1:], coats, strict=False)):
        j = i + 1 if z else 0
        text += f"segment: part{i} 2\nproperties: 2 -10 {j} 0 0\n{a * wave} {b * wave} {c * wave} {d * wave}\n"
        if z:
            skins += f"{j} constant {z.real} {-z.imag} 0 0\n"
    text += skins + "Dielectrics:\n"
    found = solve_monostatic_rcs_bor(
        build_geometry_snapshot(*parse_geometry(text)),
        [freq],
        az.tolist(),
        geometry_units="meters",
        mesh_reference_ghz=freq * refinement,
        workers=1,
    )
    return np.array(
        [[row["rcs_db"] for row in found["co_solved_samples"][p]] for p in ("VV", "HH")]
    ).T.ravel()


def disk(h, thickness, coats, duct=False, rim=False):
    p = profile(thickness, duct)
    radii = {a for a, b in p}

    def ring(r, x):
        if not r:
            return np.array([[x, 0.0, 0.0]])
        phase = (
            np.arange(max(6, int(np.ceil(2 * pi * r / h))))
            * 2
            * pi
            / max(6, int(np.ceil(2 * pi * r / h)))
        )
        return np.column_stack([phase * 0 + x, r * np.cos(phase), r * np.sin(phase)])

    faces = []
    zs = []
    for (a, b), (c, d), z in zip(p, p[1:], coats):
        if a == c:
            n = int(np.ceil(abs(b - d) / h))
            q = np.linspace(b, d, n + 1)
            if rim and n == 1 and abs(b - d) > h * 0.3:
                q = np.array([b, 0.5 * (b + d), d])
            for x, y in zip(q, q[1:]):
                u, v = ring(a, x), ring(a, y)
                for j in range(len(u)):
                    faces.extend([[u[j - 1], u[j], v[j]], [v[j], v[j - 1], u[j - 1]]])
                    zs.extend([z, z])
        else:
            n = int(np.ceil(abs(c - a) / h))
            q = np.linspace(a, c, n + 1)
            if rim:
                q = np.unique(
                    np.r_[q, c + np.sign(a - c) * min(0.26 * h, 0.4 * abs(c - a))]
                    if c == R
                    else np.r_[q, a + np.sign(c - a) * min(0.26 * h, 0.4 * abs(c - a))]
                )
            for x, y in zip(q, q[1:]):
                u, v = ring(x, b), ring(y, b)
                points = np.vstack([u, v])
                ind = Delaunay(points[:, 1:]).simplices
                for ids in ind:
                    if np.any(ids < len(u)) and np.any(ids >= len(u)):
                        faces.append(points[ids] if a < c else points[ids[::-1]])
                        zs.append(z)
    t = np.array(faces)
    side = np.isclose(t[:, 0, 0], t[:, 1, 0]) & np.isclose(t[:, 1, 0], t[:, 2, 0])
    t[~side] = t[~side, ::-1]
    return t, np.array(zs) / eta


if __name__ == "__main__":
    for th in (0.18, 0.02):
        z = [0] * 4
        tt = perf_counter()
        y = reference(th, z)
        print("ghost", perf_counter() - tt, y.reshape(-1, 2)[::30])
        t, _ = disk(0.12, th, z)
        g = Mesh(t).operators().incident(az)
        print(g.n, g.L.max(), db(g.solve(alpha=0.05) * wave**2).reshape(-1, 2)[::30])
