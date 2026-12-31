"""two_sizes.py CHECKOUT FOLDER cases=BODY:GHZ;… skins=NAME;… sides=0.16;0.214;0.27 [around=72] | two_sizes.py CHECKOUT FOLDER compare=1

How much do finer triangles gain, and does it help to join two sizes of them? The round bodies of coated_round.py, coated all
over, solved by GRIM with triangles of the given sides in wavelengths and held against GHOST at 181 azimuths and the elevations
0, 10, 20 and 30. "Joined" is the field that follows from the last two sizes if the error grows with the side to a power.
FOLDER keeps all fields; "compare" reads them and prints each case and the averages over the bodies for each coating.
"""
import collections
import hashlib
import os
import pathlib
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../UPD-274"), os.path.join(HERE, "../../checks/full_wave")]
from known import db, option                                       # reads the arguments, too


def score(mine, known):
    """Error of the field in %, share within 1 and 3 dB, share within 3 dB and the largest difference within 30 dB of the peak."""
    import numpy as np
    rows = []
    for pol in range(2):
        off, level = np.abs(db(mine[:, pol]) - db(known[:, pol])), db(known[:, pol])
        strong = level > level.max() - 30
        rows.append((100 * np.mean(off < 1), 100 * np.mean(off < 3), 100 * np.mean(off[strong] < 3), off[strong].max()))
    rows = np.array(rows)
    error = 100 * np.sqrt(np.mean(np.abs(mine - known) ** 2) / np.mean(np.abs(known) ** 2))
    return [error, *rows[:, :3].mean(axis=0), rows[:, 3].max()]


def told(name, row):
    print(f"  {name:28s} field off {row[0]:5.1f}% | within 1 dB {row[1]:5.1f}%, 3 dB {row[2]:5.1f}% | within 30 dB of the peak {row[3]:5.1f}% within 3 dB, most {row[4]:4.1f} dB", flush=True)


def joined(fields, counts, power):
    (fine, coarse), (many, few) = fields[-2:], counts[-2:]
    return fine + (fine - coarse) / ((many / few) ** (power / 2) - 1)


def compare(folder):
    import numpy as np
    sums = collections.defaultdict(list)
    for path in sorted(folder.glob("fields_*.npz")):
        saved = np.load(path)
        skin = path.stem.split("_")[-2]
        print(path.stem[7:], "unknowns", " / ".join(f"{count:,}" for count in saved["counts"]))
        rows = {f"{side:.3f}": score(field, saved["known"]) for side, field in zip(saved["sides"], saved["fields"])}
        rows.update({f"joined, power {p}": score(joined(saved["fields"], saved["counts"], p), saved["known"]) for p in (2, 3, 4)})
        for name, row in rows.items():
            told(name, row)
            sums[skin, name].append(row)
            sums["all", name].append(row)
    for (skin, name), rows in sums.items():
        rows = np.array(rows)
        told(f"{skin} {name}, {len(rows)} cases", [np.sqrt(np.mean(rows[:, 0] ** 2)), *rows[:, 1:4].mean(axis=0), rows[:, 4].max()])


def main():
    import numpy as np
    from by_sides import solved_with
    from coated_round import BODIES, ETA0, ghost, ohms, turned_in_parts
    folder = pathlib.Path(sys.argv[2])
    if "compare" in option:
        return compare(folder)
    folder.mkdir(parents=True, exist_ok=True)
    az, el = (q.ravel() for q in np.meshgrid(np.arange(90.0, -91.0, -1.0), [0.0, 10.0, 20.0, 30.0]))
    for case, skin in ((case, skin) for case in option["cases"].split(";") for skin in option["skins"].split(";")):
        body, ghz = case.split(":")
        line, ghz = BODIES[body][0], float(ghz)
        z, skins = ohms(skin, ghz), [1] * (len(line) - 1)
        table = np.array([[0j], [z / ETA0]])
        kept = folder / f"ghost_{hashlib.sha256(repr((line, table.tolist(), ghz)).encode()).hexdigest()[:16]}.npz"
        if not kept.is_file():
            np.savez(kept, field=ghost(line, skins, [ghz], az, el, table)[:, 0])
        known = np.load(kept)["field"]
        triangles, _ = turned_in_parts(line, skins, int(option.get("around", "72")))
        print(f"{body}, {skin}, {z:.1f} ohm, {ghz} GHz", flush=True)
        sides, counts, fields = [float(side) for side in option["sides"].split(";")], [], []
        for side in sides:
            field, count, took = solved_with(triangles, np.full(len(triangles), int(skin != "metal")), [z], ghz, side)
            fields.append(field); counts.append(count)
            told(f"{side:.3f}: {count:,}, {took:.0f} s", score(field, known))
        np.savez(folder / f"fields_{body}_{skin}_{ghz}.npz", known=known, sides=sides, counts=counts, fields=np.array(fields))


if __name__ == "__main__":
    main()
