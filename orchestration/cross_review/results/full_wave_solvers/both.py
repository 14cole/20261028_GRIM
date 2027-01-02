"""Both solvers on the same triangles and looks. both.py TREE CODEX_FOLDER BOARD round CASE SKIN GHZ[,GHZ…] [full|codex]

CASE is a body of UPD-275/coated_round.py, with /PART for a partly coated one. SKIN is metal, magnetic, dielectric or an impedance
in ohm; ONE|OTHER covers the part and the rest. 181 azimuths at elevations 0, 10, 20 and 30. The answer is the ball's exact series, else GHOST's.
Each solver runs with what it takes by itself. "peak -40" counts the looks down to 40 dB below the strongest.
"""
import os, sys, time
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
args = sys.argv[1:]
tree, codex, board, what, *rest = args
sys.path[:0] = [tree, tree + "/tools/GHOST", codex, board + "/orchestration/checks/full_wave"]
import numpy as np


def looks(az, el):
    from bodies import looks_of
    return looks_of(az, el)[0]


def by_codex(t, ghz, az, el, z=None, number=None, options=None, **more):
    """(azimuth, elevation, frequency, [VV, HH, VH]), and the record. z: ohm for each number, 0 is metal."""
    from fullwave import solve
    side = lambda v: dict(plus="air", minus="pec", **({} if v == 0 else dict(impedance=[complex(v).real, complex(v).imag])))
    parts = []
    for i, g in enumerate(ghz):                          # an impedance table would interpolate, so one frequency at a time
        spec = {}
        mesh = t
        if z is not None and number is None:
            spec = dict(blocks={"*": side(z[0][i])})
        elif z is not None:
            names = tuple(f"b{k}" for k in range(len(z)))
            mesh, spec = (t, number.astype(np.int32), names), dict(blocks={n: side(v[i]) for n, v in zip(names, z)})
        r = solve(mesh, [g], az, el, options=options, progress=None, **spec, **more)
        parts.append(r)
    return np.concatenate([r.field[..., :3] for r in parts], axis=2), [r.diagnostics[0] for r in parts]


def by_full_wave(t, ghz, az, el, z=None, number=None):
    from GRIM_Backend.po.calculation import full_wave as fw
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
    shape = MeshShape(t, skin=None if number is None else number + 1)
    a, e = (q.ravel() for q in np.meshgrid(az, el, indexing="ij"))
    f, sizes = fw.solved_fields(shape, looks(a, e), ghz, impedance=None if z is None else np.asarray(z, complex) / 376.730313668)
    return f.reshape(len(az), len(el), len(ghz), 3), sizes


def level(f):
    return 20 * np.log10(np.maximum(np.abs(f), 1e-30)) + 10 * np.log10(4 * np.pi)


def told(mine, known, down=40):
    x, y = level(mine), level(known)
    up, off = y >= y.max() - down, np.abs(x - y)
    wrong = np.sqrt(np.mean(np.abs(mine - known) ** 2) / np.mean(np.abs(known) ** 2))
    return (f"field off {100 * wrong:5.2f}%; down to peak -{down}: within 3 dB {100 * (off[up] <= 3).mean():5.1f}%, 1 dB {100 * (off[up] <= 1).mean():5.1f}%, "
            f"most {off[up].max():5.2f} dB at {y[up][off[up].argmax()] - y.max():.0f}; missed by the rule {np.where(y >= -40, off > 3, x >= -40).sum()} of {y.size}")


if __name__ == "__main__" and what == "round":
    case, skin, ghz, *only = rest
    ghz = [float(g) for g in ghz.split(",")]
    sys.argv = ["coated_round.py", tree, "."]
    sys.path[:0] = [board + "/orchestration/reviews/UPD-275", board + "/orchestration/reviews/UPD-274"]
    import coated_round as c
    from bodies import ball_mesh
    az, el = np.arange(-90., 91.), np.arange(0., 31., 10.)
    a, e = (q.ravel() for q in np.meshgrid(az, el, indexing="ij"))
    body, _, part = case.partition("/")
    line, _, parts = c.BODIES[body]
    one, _, other = skin.partition("|")
    other = other or "metal"
    z1, z2 = ([c.ohms(s, g) for g in ghz] for s in (one, other))
    bare = one == "metal"
    if line is None:
        t, number, z = ball_mesh(.1, 4), None, None if bare else [z1]
        known = np.array([c.coated_ball(.1, g, v / 376.730313668) for g, v in zip(ghz, z1)])[None, None, :, None] * np.ones((181, 4, 1, 2))
    else:
        on = parts[part] if part else range(len(line) - 1)
        skins = [1 if i in on else 2 for i in range(len(line) - 1)]
        t, number = c.turned_in_parts(line, skins)
        number, z = (number - 1, [z1, z2]) if part else (None, None if bare else [z1])
        table = np.array([[0] * len(ghz), z1, z2]) / 376.730313668
        known = c.ghost(line, [0 if (v := (one if s == 1 else other)) == "metal" else s for s in skins], ghz, a, e, table).reshape(181, 4, len(ghz), 2)
    for name, way in (("Full wave", by_full_wave), ("Codex", by_codex)):
        if only and only[0] != name.split()[0].lower():
            continue
        begun = time.time()
        try:
            f, _ = way(t, ghz, az, el, z, number)
        except (ValueError, MemoryError, RuntimeError, ArithmeticError) as x:
            print(f"{case} {skin} {ghz} {name}: REFUSED {str(x)[:110]}", flush=True)
            continue
        for i, g in enumerate(ghz):
            print(f"{case} {skin} {g:g} GHz {name:9}: {told(f[:, :, i, :2], known[:, :, i])}; {time.time() - begun:.0f} s", flush=True)
