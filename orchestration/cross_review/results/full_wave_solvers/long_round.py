"""long_round.py CHECKOUT FOLDER make|exact|score …: round bodies as long as the vehicles (84 in), with an exact answer.

make                          writes BODY.npy for each body: closed triangles in meters, nose at +y as in the tab
exact BODY GHZ SKIN [per=12] [inset=0]  GHOST's solution, BODY_GHZ_SKIN_exact[_PER].npz. SKIN is pec or all (1.4+65j ohm).
                              inset=2.5e-4 makes the circles as small as the drawing's polygons of 120 sides are on average
score BODY GHZ SKIN FILE…     the looks of FILE (F: look, [VV, HH]) against it

The corners stand at uneven angles on the true circles, so that no solver can use the roundness. One mirror plane, x = 0, is
left, as on the vehicle with seven fins. "plain" has an ogive nose cut flat at 4 mm radius, a boat tail and a flat base; "collar" has a ring
6 mm thick and 64 mm high near the tail, a fin with sharp rims that goes all the way around.
"""
import pathlib
import sys

import numpy as np

tree, folder, what, *rest = sys.argv[1:]
folder = pathlib.Path(folder)
sys.path[:0] = [tree, tree + "/tools/GHOST", str(pathlib.Path(__file__).resolve().parent)]
AZ, EL = (q.ravel() for q in np.meshgrid(np.arange(-90., 91.), [0., 10., 20., 30.]))
R, L = .0762, 2.1336
SKINS = {"pec": 0j, "all": (1.4 + 65j) / 376.730313668}


def outline(name):
    t = np.linspace(0, 1, 17)
    n = .46
    rho = (R * R + n * n) / 2 / R                       # a tangent ogive
    nose = [(0, L / 2)] + [(np.sqrt(rho ** 2 - (n * (1 - s)) ** 2) + R - rho, L / 2 - n * s) for s in t[1:]]
    if name != "pointed":                               # Codex's solver refuses a pointed nose in a mirror plane (tip.py)
        nose = [(0, 1.0548), (.004, 1.0548)] + [p for p in nose if p[0] > .004]
    ring = [(R, -.80), (.14, -.80), (.14, -.806), (R, -.806)] if name == "collar" else []
    return nose + ring + [(R, -.95), (.06, -L / 2), (0, -L / 2)]


def triangles(line, sides=120):
    some = np.random.default_rng(7)
    half = np.arange(1, sides // 2) + some.uniform(-.3, .3, sides // 2 - 1)
    p = np.concatenate([[0], half, [sides // 2], sides - half[::-1]]) * 2 * np.pi / sides
    ring = lambda r, y: np.stack([r * np.sin(p), 0 * p + y, r * np.cos(p)], 1)
    made = []
    for (r0, y0), (r1, y1) in zip(line, line[1:]):
        a, b = ring(r0, y0), ring(r1, y1)
        a1, b1 = np.roll(a, -1, 0), np.roll(b, -1, 0)
        if r0 == 0:
            made.append(np.stack([a, b, b1], 1))
        elif r1 == 0:
            made.append(np.stack([a, b1, a1], 1))
        else:                                           # the diagonals are mirrored, too
            left = (np.arange(sides) >= sides // 2)[:, None, None]
            made += [np.where(left, np.stack([a, b, a1], 1), np.stack([a, b, b1], 1)),
                     np.where(left, np.stack([b, b1, a1], 1), np.stack([a, b1, a1], 1))]
    return np.concatenate(made)


def level(f):
    return 20 * np.log10(np.maximum(np.abs(f), 1e-30)) + 10 * np.log10(4 * np.pi)


def missed(a, b):
    return np.where(b >= -40, np.abs(a - b) > 3, a >= -40)


def told(a, b):
    """a, b: fields (look, [VV, HH]); b is right."""
    x, y = level(a), level(b)
    up, off = y >= -40, np.abs(x - y)
    wrong = level(a - b)
    return (f"{missed(x, y).sum():4} of {y.size} missed ({(missed(x, y) & up).sum()} by over 3 dB), within 1 dB {100 * (off[up] <= 1).mean():5.1f}%, "
            f"most {off[up].max():5.2f} dB at {y[up][off[up].argmax()]:.1f} dBsm, what is wrong is as strong as {np.median(wrong):.1f} dBsm "
            f"(95%: {np.percentile(wrong, 95):.1f}); {(~up).sum()} looks below the floor")


if __name__ == "__main__":
    if what == "make":
        for name in ("plain", "collar"):
            t = triangles(outline(name))
            v = np.einsum('ti,ti->', t[:, 0], np.cross(t[:, 1], t[:, 2])) / 6
            np.save(folder / (name + ".npy"), t)
            print(name, len(t), "triangles, volume", v, "area", np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2)
    elif what == "exact":
        import time
        from GRIM_Backend.po.calculation import mesh_estimate, round_body
        from ghost_backend.assembly.line_expansion import _pol_unit_vectors
        name, ghz, skin, *more = rest
        more = dict(m.split("=") for m in more)
        per, inset = int(more.get("per", 12)), float(more.get("inset", 0))
        round_body._PER_WAVELENGTH = per
        a, e = np.radians(AZ), np.radians(EL)
        r = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], 1)
        h = np.stack([-np.sin(a), np.cos(a), 0 * a], 1)
        v = np.cross(h, r)
        frame = mesh_estimate.to_axis_frame(np.eye(3))
        own = np.stack([np.asarray(p) @ frame.T for p in _pol_unit_vectors(r @ frame)])
        line = [(r * (1 - inset), y) for r, y in outline(name)]
        coat = skin != "pec"
        body = round_body.RoundBody(np.array([0., 0., 1.]), np.zeros(3), np.array(line, float), np.full(len(line) - 1, int(coat)), 1., 0., 72)
        begun = time.time()
        f = round_body.solved_fields(body, r @ frame, [float(ghz)], impedance=np.array([[0j], [SKINS[skin]]]) if coat else None)
        turn = np.einsum('aix,bix->iab', own, np.stack([v, h]))
        full = np.einsum('iac,icd,ibd->iab', turn, f[:, 0][:, [0, 2, 2, 1]].reshape(-1, 2, 2), turn)
        out = folder / f"{name}_{ghz}_{skin}_exact{'' if per == 12 else '_%d' % per}{'_inset' if inset else ''}.npz"
        np.savez(out, F=full[:, [0, 1], [0, 1]], VH=full[:, 0, 1])
        x = level(full[:, [0, 1], [0, 1]])
        print(out.name, f"{time.time() - begun:.0f} s, strongest {x.max():.1f}, median {np.median(x):.1f}, {(x < -40).sum()} looks below -40 dBsm", flush=True)
    else:
        name, ghz, skin, *files = rest
        exact = np.load(folder / f"{name}_{ghz}_{skin}_exact.npz")["F"]
        for file in files:
            print(f"{pathlib.Path(file).stem:40} {told(np.load(file)['F'][:, :2], exact)}")
