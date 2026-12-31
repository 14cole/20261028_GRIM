"""odd_coatings.py CHECKOUT [parts=files;units;area;solids;low;extremes]: coatings with "Full wave" in unusual ways.

files: coating files that end inside the run, hold a zero row, or a table that changes over frequency; units: the same body in
meters, inches and millimeters; area: a coated area from a file against the same skin as a block; solids: two balls apart, one
coated, against the two single ones; low: a coated ball from 1 to 300 MHz against the exact series; extremes: from 1e-6 to 1e6 ohm.
"""
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.argv.insert(2, "x")
sys.path[:0] = [HERE, os.path.join(HERE, "../UPD-274"), os.path.join(HERE, "../../checks/full_wave")]
from known import db, option, solved, tree                       # reads the arguments, too


def main():
    import numpy as np
    from bodies import ball_mesh, box, write_stl
    from coated_round import ETA0, coated_ball, coating, write_blocks
    parts = option.get("parts", "files;units;area;solids;low;extremes").split(";")
    folder = tempfile.mkdtemp()
    az, el = np.arange(-90.0, 91.0, 5.0), np.array([0.0, 20.0])
    ball = os.path.join(folder, "ball.stl")
    write_stl(ball, ball_mesh(0.1, 4))

    def table(name, rows):
        path = os.path.join(folder, name + ".csv")
        with open(path, "w") as file:
            file.write("frequency_hz,resistance_ohm,reactance_ohm\n" + "".join(f"{f!r},{r!r},{x!r}\n" for f, r, x in rows))
        return path

    def against(words, field, ghz, zs):
        """The ball against its series, relative to the bare one's field."""
        for f, (g, z) in enumerate(zip(ghz, zs)):
            exact, bare = coated_ball(0.1, g, z / ETA0), coated_ball(0.1, g, 0)
            off = np.abs(field[:, :, f, :2] - exact).max()
            print(f"{words} {g:g} GHz, {z:.4g} ohm: level {db(exact):7.2f} dBsm, field off by {100 * off / abs(exact):6.2f}% of it, {100 * off / abs(bare):.2f}% of bare metal's; "
                  f"level off by {np.abs(db(field[:, :, f, :2]) - db(exact)).max():.2f} dB", flush=True)

    if "files" in parts:
        changing = table("changing", [(0.5e9, 0.0, 0.0), (1e9, 100.0, 0.0), (2e9, 300.0, 200.0)])
        ghz = [0.5, 0.75, 1.0, 1.5, 2.0]
        zs = [0, 50, 100, 200 + 100j, 300 + 200j]
        field, record, made = solved(ball, ghz, az, el, coating=changing)
        against("a file from 0 ohm up:", field, ghz, zs)
        for words, text, ghz in (("file ends at 2 GHz", None, [1.0, 2.5]), ("file with a negative resistance", [(1e9, -5.0, 3.0), (2e9, 1.0, 1.0)], [1.5]),
                                 ("file with a blank row and text", "frequency_hz,resistance_ohm,reactance_ohm\n1e9,1,abc\n", [1.0]), ("empty file", "", [1.0]),
                                 ("file with one row", [(1e9, 50.0, 60.0)], [1.0]), ("file with one row, another frequency", [(1e9, 50.0, 60.0)], [1.2])):
            path = changing
            if isinstance(text, str):
                path = os.path.join(folder, "odd.csv")
                open(path, "w").write(text)
            elif text is not None:
                path = table("odd", text)
            for way in (True, False):
                try:
                    field, record, made = solved(ball, ghz, az[:2], el[:1], coating=path, full_wave=way)
                    said = f"solved, {db(field[0, 0, 0, 0]):.2f} dBsm"
                except Exception as exc:
                    said = f"{type(exc).__name__}: {exc}"
                print(f"{words}, {'full wave' if way else 'PO'}: {said.replace(folder, '...')}", flush=True)
    if "units" in parts:
        cube = box((-0.1, -0.2, -0.03), (0.1, 0.2, 0.03))
        ram = coating(folder, "60+90j")
        got = {}
        for units, scale in (("m", 1.0), ("in", 1 / 0.0254), ("mm", 1000.0), ("ft", 1 / 0.3048)):
            path = os.path.join(folder, f"box_{units}.stl")
            write_stl(path, cube * scale)
            got[units] = solved(path, [1.0], az, el, units=units, coating=ram)[0]
            right = db(got["m"][..., :2]) - db(got["m"][..., :2]).max()
            off = np.abs(db(got[units][..., :2]) - db(got["m"][..., :2]))
            print(f"box in {units}: largest difference from meters {off.max():.3f} dB, {-right.flat[off.argmax()]:.0f} dB below the peak; "
                  f"within 20 dB of the peak {off[right > -20].max():.3f} dB")
    if "area" in parts:
        cube = box((-0.1, -0.2, -0.03), (0.1, 0.2, 0.03))
        ram, front = coating(folder, "60+90j"), (cube[:, :, 1] > 0.199).all(axis=1)
        write_stl(os.path.join(folder, "box.stl"), cube)
        write_stl(os.path.join(folder, "front.stl"), cube[front])
        write_blocks(os.path.join(folder, "box.exo"), cube, (~front).astype(int), ["front", "rest"])
        a = solved(os.path.join(folder, "box.stl"), [1.0, 2.0], az, el, coating=ram, coated_area=os.path.join(folder, "front.stl"))
        b = solved(os.path.join(folder, "box.exo"), [1.0, 2.0], az, el, block_coatings={"front": ram, "rest": None})
        c = solved(os.path.join(folder, "box.exo"), [1.0, 2.0], az, el, block_coatings={"front": ram, "rest": ram})
        d = solved(os.path.join(folder, "box.stl"), [1.0, 2.0], az, el, coating=ram)
        e = solved(os.path.join(folder, "box.stl"), [1.0, 2.0], az, el)
        diff = lambda one, two: np.abs(db(one[0][..., :2]) - db(two[0][..., :2])).max()
        print(f"coated front face as an area or as a block: {diff(a, b):.3f} dB apart at most; the same coating on both blocks or on the whole body: {diff(c, d):.3f}; coated front face or bare: {diff(a, e):.2f}; all coated or bare: {diff(d, e):.2f}")
        for each in (a, b, c, d):
            print("   ", each[1]["model_scope"], "| share", round(each[1].get("coated_share", 0), 4), "|", each[1].get("unknowns"), "|", each[2]["warnings"])
    if "solids" in parts:
        one, far = ball_mesh(0.1, 4), np.array([0.0, 0.7, 0.0])
        path = os.path.join(folder, "two.exo")
        write_blocks(path, np.concatenate([one, one + far]), np.repeat([0, 1], len(one)), ["left", "right"])
        ram = coating(folder, "60+90j")
        ghz = [1.0]
        both = solved(path, ghz, az, el, block_coatings={"left": None, "right": ram})[0][:, :, 0, :2]
        k = 2e9 * np.pi / 299792458.0
        way = np.cos(np.radians(el))[None] * np.sin(np.radians(az))[:, None]
        alone = coated_ball(0.1, 1.0, 0) + coated_ball(0.1, 1.0, (60 + 90j) / ETA0) * np.exp(2j * k * 0.7 * way)
        other = coated_ball(0.1, 1.0, (60 + 90j) / ETA0) + coated_ball(0.1, 1.0, 0) * np.exp(2j * k * 0.7 * way)
        print(f"two balls apart, the right one coated: from the two single exact ones {np.abs(both - alone[..., None]).max() / np.abs(alone).max() * 100:.1f}% of the strongest at most (what they do to each other); "
              f"with the coating on the other one it would be {np.abs(both - other[..., None]).max() / np.abs(other).max() * 100:.1f}%")
    if "low" in parts:
        ghz = [0.001, 0.003, 0.01, 0.03, 0.1, 0.3]
        for z in (60 + 90j, 0.1 + 5j, 377, 5 - 150j):
            field, record, made = solved(ball, ghz, az, el, coating=coating(folder, str(z)))
            against("low:", field, ghz, [z] * len(ghz))
            print("   ", record["unknowns"], made["warnings"])
    if "extremes" in parts:
        for z in (1e-6, 1e-3, 1e-3j, 0.1, 1e4, 1e5, 1e6, 1e4j, -1e4j + 1, 1e-6 + 1e-6j):
            begun = time.time()
            field, record, made = solved(ball, [1.5], az, el, coating=coating(folder, str(complex(z)).strip("()")))
            against("extreme:", field, [1.5], [z])
            print(f"    {record['unknowns']:,} unknowns, {time.time() - begun:.0f} s, {made['warnings']}")


if __name__ == "__main__":
    main()
