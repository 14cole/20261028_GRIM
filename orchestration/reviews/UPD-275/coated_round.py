"""coated_round.py CHECKOUT FOLDER [cases=NAME;…] [skins=…] [ghz=…] [around=72]: "Full wave" on coated bodies with known answers.

A ball against its exact series, other round bodies against GHOST's round-body solver, each at 181 azimuths and the elevations
0, 10, 20 and 30. The mesh of a round body has "around" flat sides. The coatings are single impedances in ohm as GRIM's CSV files hold them (a positive reactance is inductive), or
"magnetic" and "dielectric", the two files of the example. FOLDER keeps GHOST's solutions, so that a second run is quick.

A case is BODY or BODY/PART: the coating covers all of it, or only the pieces of the outline that PART names; of two coatings
(skins=A|B) the first goes on PART and the second on the rest.

"off" is the root mean square of the difference of the fields, against that of the field of the same body: of bare metal for the
ball, whose return is next to nothing with 377 ohm, and else of the body itself.
"""
import csv
import hashlib
import os
import pathlib
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, "../../checks/full_wave"), os.path.join(HERE, "../UPD-274")]
from known import db, option, solved, tree                         # reads the arguments, too

ETA0, C0 = 376.730313668, 299792458.0
CAN = [(0, .25), (.1, .25), (.1, 0), (.1, -.25), (0, -.25)]
DISK = lambda thick: [(0, thick / 2), (0.116, thick / 2), (0.116, -thick / 2), (0, -thick / 2)]
SPINDLE = [(0, .6), (.02, .54), (.04, .47), (.06, .39), (.08, .29), (.093, .19), (.1, .08), (.1, -.35), (.1, -.75), (.067, -1.), (0, -1.)]
DUCT = [(0, -0.2), (0.08, -0.2), (0.08, 0.25), (0.1, 0.25), (0.1, -0.25), (0, -0.25)]
# The outline from +y to -y, the frequencies, and named parts of it as the numbers of its pieces.
BODIES = {
    "ball": (None, (0.5, 1.0, 1.3091, 2.0, 3.0), {}),
    "can": (CAN, (0.75, 1.0, 1.5), {"front": (0, 1), "side": (1, 2), "lids": (0, 3), "front_lid": (0,)}),
    "disk": (DISK(0.036), (1.0, 2.0, 3.0), {"face": (0,), "faces": (0, 2), "rim": (1,)}),
    "thin_disk": (DISK(0.002), (1.0, 2.0, 3.0), {"face": (0,), "faces": (0, 2), "rim": (1,)}),
    "lens": ([(0, 0.005), (0.15, 0), (0, -0.005)], (1.0, 2.0), {"face": (0,)}),
    "cone": ([(0, 0.3), (0.05, 0.15), (0.1, 0), (0, 0)], (1.0, 2.0), {"tip": (0,), "skin": (0, 1)}),
    "duct": (DUCT, (1.0, 1.5), {"inside": (1,), "inside_and_end": (0, 1), "outside": (3,)}),
    "spindle": (SPINDLE, (1.0,), {"front": (0, 1, 2, 3, 4, 5, 6), "nose": (0, 1, 2)}),
    "tube": ([(0, 0.6), (0.01, 0.57), (0.01, 0), (0.01, -0.6), (0, -0.6)], (1.0, 2.0), {"front": (0, 1)}),
}


def ohms(name, ghz):
    if name == "metal":
        return 0j
    if name in ("dielectric", "magnetic"):
        import numpy as np
        with open(f"{tree}/GRIM_Backend/po/example/{name}_100mil.csv") as file:
            rows = np.array([[float(v) for v in row] for row in list(csv.reader(file))[1:]])
        return complex(*[np.interp(ghz * 1e9, rows[:, 0], rows[:, k]) for k in (1, 2)])
    return complex(name)


def coating(folder, name):
    """The CSV file of a coating, or None for metal."""
    if name == "metal":
        return None
    if name in ("dielectric", "magnetic"):
        return f"{tree}/GRIM_Backend/po/example/{name}_100mil.csv"
    z, path = complex(name), os.path.join(folder, "skin_" + "".join(c if c.isalnum() else "_" for c in name) + ".csv")
    with open(path, "w") as file:
        file.write("frequency_hz,resistance_ohm,reactance_ohm\n")
        for hertz in (1e5, 1e12):
            file.write(f"{hertz:g},{z.real!r},{z.imag!r}\n")
    return path


def coated_ball(radius, ghz, z):
    """F straight back from a ball with the impedance z over that of free space, exact. exp(+jwt)."""
    import numpy as np
    from scipy.special import spherical_jn, spherical_yn
    k = 2e9 * np.pi * ghz / C0
    x = k * radius
    n = np.arange(1, int(x + 4.05 * x ** (1 / 3) + 12) + 1)
    j, y = spherical_jn(n, x), spherical_yn(n, x)
    h = j - 1j * y
    dj = x * spherical_jn(n - 1, x) - n * j
    dh = x * (spherical_jn(n - 1, x) - 1j * spherical_yn(n - 1, x)) - n * h
    along = (dj - 1j * z * x * j) / (dh - 1j * z * x * h)
    across = (x * j + 1j * z * dj) / (x * h + 1j * z * dh)
    return -((-1.) ** n * (n + .5) * (along - across)).sum() / (1j * k)


def ghost(line, skins, ghz, az, el, impedance):
    """(look, frequency, [VV, HH]) of a coated round body, by GHOST. ``impedance`` (skin, frequency) begins with metal."""
    import numpy as np
    from GRIM_Backend.po.calculation import mesh_estimate, round_body
    from ghost_backend.assembly.line_expansion import _pol_unit_vectors
    from bodies import looks_of
    frame = mesh_estimate.to_axis_frame(np.eye(3))
    r, v, h = looks_of(az, el)
    own = np.stack([np.asarray(p) @ frame.T for p in _pol_unit_vectors(r @ frame)])
    body = round_body.RoundBody(np.array([0., 0., 1.]), np.zeros(3), np.array(line, float), np.array(skins, int), 1., 0., 72)
    f = round_body.solved_fields(body, r @ frame, list(ghz), impedance=impedance)
    turn = np.einsum('aix,bix->iab', own, np.stack([v, h]))
    return np.einsum('iac,ifab,ibc->ifc', turn, f[..., [0, 2, 2, 1]].reshape(len(r), len(ghz), 2, 2), turn)


def turned_in_parts(line, skins, sides=72):
    """The turned outline and the skin of each triangle."""
    import numpy as np
    from bodies import turned
    number = [skin for (r0, _), (r1, _), skin in zip(line, line[1:], skins) for _ in range(sides * ((r1 > 0) + (r0 > 0)))]
    triangles = turned(line, sides)
    assert len(number) == len(triangles)
    return triangles, np.array(number)


def write_blocks(path, triangles, number, names):
    """An Exodus file with a block for each skin."""
    import numpy as np
    from GRIM_Backend.tests.test_assembly_surface_files import write_exodus
    blocks = [(i + 1, "TRI3", np.flatnonzero(number == i)[:, None] * 3 + [0, 1, 2]) for i in range(len(names))]
    write_exodus(path, triangles.reshape(-1, 3), blocks, names)


def main():
    import numpy as np
    from bodies import AZ, EL, ball_mesh, write_stl
    keep = pathlib.Path(sys.argv[2])
    keep.mkdir(parents=True, exist_ok=True)
    az, el = np.unique(AZ), np.unique(EL)
    total = [0, 0, 0]
    for case in option.get("cases", ";".join(BODIES)).split(";"):
        body, _, part = case.partition("/")
        line, frequencies, parts = BODIES[body]
        if "ghz" in option:
            frequencies = [float(g) for g in option["ghz"].split(";")]
        for skin in option.get("skins", "magnetic;dielectric;100;377").split(";"):
            one, _, other = skin.partition("|")
            other = other or "metal"
            ghz = [g for g in frequencies if g >= 1 or one not in ("dielectric", "magnetic")]
            with tempfile.TemporaryDirectory() as folder:
                begun = time.time()
                if line is None:
                    mesh = os.path.join(folder, "ball.stl")
                    write_stl(mesh, ball_mesh(0.1, 4))
                    exact, whole = (np.array([coated_ball(0.1, g, z(g) / ETA0) for g in ghz]) for z in (lambda g: ohms(one, g), lambda g: 0j))
                    known = np.broadcast_to(exact[None, None, :, None], (len(az), len(el), len(ghz), 2))
                    more = dict(coating=coating(folder, one))
                else:
                    on = parts[part] if part else range(len(line) - 1)
                    skins = [1 if i in on else 2 for i in range(len(line) - 1)]
                    table = np.array([[0.0] * len(ghz), [ohms(one, g) / ETA0 for g in ghz], [ohms(other, g) / ETA0 for g in ghz]])
                    skins_g = [0 if other == "metal" and s == 2 else s for s in skins]
                    key = hashlib.sha256(repr((line, skins_g, table.tolist(), ghz)).encode()).hexdigest()[:16]
                    saved = keep / f"{key}.npz"
                    if saved.is_file():
                        known = np.load(saved)["field"]
                    else:
                        known = ghost(line, skins_g, ghz, AZ, EL, table)
                        np.savez(saved, field=known)
                    known = known.reshape(len(el), len(az), len(ghz), 2).transpose(1, 0, 2, 3)
                    triangles, number = turned_in_parts(line, skins, int(option.get("around", "72")))
                    if part:
                        mesh = os.path.join(folder, body + ".exo")
                        write_blocks(mesh, triangles, number - 1, ["part", "rest"])
                        more = dict(block_coatings={"part": coating(folder, one), "rest": coating(folder, other)})
                    else:
                        mesh = os.path.join(folder, body + ".stl")
                        write_stl(mesh, triangles)
                        more = dict(coating=coating(folder, one))
                reference = time.time() - begun
                try:
                    field, record, made = solved(mesh, ghz, az, el, **more)
                except ValueError as exc:
                    print(f"{case:18s} {skin:22s} refused: {exc}", flush=True)
                    continue
                took = time.time() - begun - reference
            for f, g in enumerate(ghz):
                words = []
                size = abs(whole[f]) if line is None else np.sqrt(np.mean(np.abs(known[:, :, f]) ** 2))
                off = np.sqrt(np.mean(np.abs(field[:, :, f, :2] - known[:, :, f]) ** 2)) / size
                words.append(f"off {100 * off:.1f}%")
                for pol, label in enumerate(("VV", "HH")):
                    mine, right = field[:, :, f, pol].ravel(), known[:, :, f, pol].ravel()
                    off, level = db(mine) - db(right), db(right)
                    strong = level > level.max() - 30
                    turn = np.degrees(np.angle(mine / right))[strong]
                    total[0] += len(off); total[1] += (np.abs(off) < 1).sum(); total[2] += (np.abs(off) < 3).sum()
                    near = np.abs(off[level > level.max() - 20]).max()
                    words.append(f"{label} 1 dB {100 * np.mean(np.abs(off) < 1):5.1f}% 3 dB {100 * np.mean(np.abs(off) < 3):5.1f}% most {np.abs(off).max():5.2f} at {level[np.abs(off).argmax()] - level.max():4.0f} "
                                 f"(within 20 dB of the peak {near:4.2f}) mean {off[strong].mean():+.2f} phase {np.abs(turn).max():4.1f}")
                z = ohms(one, g)
                print(f"{case:18s} {skin:16s} {z.real:6.1f}{z.imag:+7.1f}j {g:6.4f} GHz | " + " | ".join(words)
                      + f" | VH {db(field[:, :, f, 2]).max() - db(known[:, :, f]).max():.0f}", flush=True)
            print(f"{'':18s} {took:.0f} s, reference {reference:.0f} s, most unknowns {record['unknowns']:,}, {record['model_scope']}, warnings {made['warnings']}", flush=True)
    print(f"ALL: {total[0]:,} looks, within 1 dB {100 * total[1] / max(total[0], 1):.1f}%, within 3 dB {100 * total[2] / max(total[0], 1):.1f}%")


if __name__ == "__main__":
    main()
