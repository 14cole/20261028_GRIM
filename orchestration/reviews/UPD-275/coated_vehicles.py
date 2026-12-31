"""coated_vehicles.py CHECKOUT VEHICLES REFERENCES RUN=NAME:GHZ:CASE:SIZE:SIZE [RUN=...] [po=1] [save=FOLDER]: coated vehicles with fins.

VEHICLES holds cad_NAME.npy (triangles as a CAD program writes them, meters, nose at +z, up at +x) and REFERENCES what
coated_refs.py wrote for the even meshes NAME_SIZE, the finest first. CASE is as there. GRIM gets one file with the blocks
"body" and "fins", each with its coating. "Settled" are the looks where both references agree within 0.5 dB.
"""
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../UPD-274"), os.path.join(HERE, "../../checks/full_wave")]
from known import db, option, solved, tree                       # reads the arguments, too


def on_vehicle(vehicles, name, ghz, case, folder, **more):
    """GRIM's field on the vehicle, (look, [VV, HH]) with the elevations first and azimuth from the nose, and its record."""
    import numpy as np
    from coated_refs import on_fins
    from coated_round import coating, write_blocks
    turn = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])        # nose to +y, up to +z
    drawn = np.load(f"{vehicles}/cad_{name}.npy")
    mesh = os.path.join(folder, name + ".exo")
    write_blocks(mesh, drawn @ turn, on_fins(name, drawn).astype(int), ["body", "fins"])
    on = {"body": "metal", "fins": "metal"}
    for each in case.split("&") if case != "bare" else []:
        where, skin = each.split("=")
        on.update({"body": skin, "fins": skin} if where == "all" else {where: skin})
    field, record, made = solved(mesh, [float(ghz)], np.arange(-90.0, 91.0), [0.0, 10.0, 20.0, 30.0],
                                 block_coatings={block: coating(folder, skin) for block, skin in on.items()}, **more)
    return field[::-1, :, 0, :2].transpose(1, 0, 2).reshape(-1, 2), record, made


def main():
    import numpy as np
    vehicles, references = sys.argv[2:4]
    for run in (each.split("=", 1)[1] for each in sys.argv[4:] if each.startswith("RUN=")):
        name, ghz, case, *sizes = run.split(":")
        known, other = (np.load(f"{references}/{name}_{size}_{ghz}_{case}.npz")["level"] for size in sizes[:2])
        settled = np.abs(known - other) < 0.5
        with tempfile.TemporaryDirectory() as folder:
            ways = {"full wave": {}}
            if option.get("po") == "1":
                ways["PO"] = dict(full_wave=False)
            for way, more in ways.items():
                begun = time.time()
                mine, record, made = on_vehicle(vehicles, name, ghz, case, folder, **more)
                took = time.time() - begun
                off, deep = db(mine) - known, known - known.max(axis=0)
                wrong = np.abs(off) > 3
                print(f"== {name} {ghz} GHz {case}, {way}: {took:.0f} s, {record.get('unknowns', 0):,} unknowns, {100 * record.get('coated_share', 0):.0f}% coated; {made['warnings']}")
                for label, which in (("all looks", np.ones_like(settled)), ("settled looks", settled)):
                    print(f"   {label:13s} {which.sum():5d}: within 1 dB {100 * np.mean(np.abs(off[which]) < 1):5.1f}%, 3 dB "
                          f"{100 * np.mean(np.abs(off[which]) < 3):5.1f}%, most {np.abs(off[which]).max():.1f} dB"
                          + (f"; those beyond 3 dB lie {-deep[which & wrong].max():.0f} dB or more below the peak" if (which & wrong).any() else ""))
                near = np.tile(np.arange(181.0) <= 30.0, 4)
                mean = lambda level: 10 * np.log10(np.mean(10 ** (level[near] / 10), axis=0))
                print("   average within 30 degrees of the nose, GRIM less reference: " + ", ".join(
                    f"{label} {value:+.2f} dB" for label, value in zip(("VV", "HH"), mean(db(mine)) - mean(known)))
                      + f"; peak {known.max():.1f} dBsm; the two references within 1 dB {100 * np.mean(np.abs(known - other) < 1):.1f}%, 3 dB {100 * np.mean(np.abs(known - other) < 3):.1f}%", flush=True)
                if "save" in option:
                    np.savez(os.path.join(option["save"], f"{name}_{ghz}_{case}_{way.replace(' ', '_')}.npz"), F=mine)


if __name__ == "__main__":
    main()
