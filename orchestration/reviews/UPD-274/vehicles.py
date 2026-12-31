"""vehicles.py CHECKOUT FOLDER [runs=codex:1.5;canards:1.5;…] [save=FOLDER] [cut=3]: "Full wave" on whole finned vehicles.

FOLDER holds cad_NAME.npy (triangles as a CAD program writes them, meters, nose at +z) and the references
ref_NAME_GHZ_SIZE.npz: moment-method solutions on other triangles by the solver of the reviews, which is not part
of GRIM (orchestration/reviews/PO_full_wave_trial). Looks: 181 azimuths from the nose to the tail at elevations 0, 10,
20 and 30, VV and HH. "Settled" are those where the two finest references agree within 0.5 dB. ``cut`` cuts every
triangle of the CAD mesh in four so many times first, as a fine export would have them.
"""
import glob
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../../checks/full_wave")]
from known import db, option, solved                    # reads the arguments, too


def main():
    import numpy as np
    from bodies import write_stl
    folder = sys.argv[2]
    turn = np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
    for each in option.get("runs", "codex:1.5;canards:1.5;cruise:1.5;cruciform:1.5;codex:3").split(";"):
        name, ghz = each.split(":")
        found = sorted((float(path.rsplit("_", 1)[1][:-4]), path) for path in glob.glob(f"{folder}/ref_{name}_{ghz}_*.npz"))
        refs = [np.load(path)["F"] for _side, path in found]
        mesh = os.path.join(option.get("save", "/tmp"), f"{name}.stl")
        drawn = np.load(f"{folder}/cad_{name}.npy") @ turn
        for _again in range(int(option.get("cut", 0))):
            a, b, c = drawn[:, 0], drawn[:, 1], drawn[:, 2]
            d, e, f = (a + b) / 2, (b + c) / 2, (c + a) / 2
            drawn = np.concatenate([np.stack(q, 1) for q in ((a, d, f), (d, b, e), (f, e, c), (d, e, f))])
        write_stl(mesh, drawn)
        begun = time.time()
        field, record, made = solved(mesh, [float(ghz)], np.arange(-90.0, 91.0), [0.0, 10.0, 20.0, 30.0])
        took = time.time() - begun
        mine = field[::-1, :, 0, :2].transpose(1, 0, 2).reshape(-1, 2)      # elevation first, azimuth from the nose
        known = db(refs[0])
        settled = np.abs(known - db(refs[1])) < 0.5
        off = db(mine) - known
        print(f"== {name} {ghz} GHz: {len(drawn):,} triangles in the file, {took:.0f} s, {record['unknowns']:,} unknowns; references with sides of "
              + " and ".join(f"{side:g}" for side, _path in found[:2]) + f" wavelengths; {made['warnings']}")
        for label, which in (("all looks", np.ones_like(settled)), ("settled looks", settled)):
            wrong = np.abs(off) > 3
            deep = known - known.max(axis=0)
            print(f"   {label:13s} {which.sum():5d}: within 1 dB {100 * np.mean(np.abs(off[which]) < 1):5.1f}%, 3 dB "
                  f"{100 * np.mean(np.abs(off[which]) < 3):5.1f}%, most {np.abs(off[which]).max():.1f} dB"
                  + (f"; those beyond 3 dB lie {-deep[which & wrong].max():.0f} dB or more below the peak" if (which & wrong).any() else ""))
        near = np.tile(np.arange(181.0) <= 30.0, 4)
        mean = lambda x, w: 10 * np.log10(np.mean(np.abs(x[w]) ** 2, axis=0) * 4 * np.pi)
        print("   average within 30 degrees of the nose, GRIM less reference: "
              + ", ".join(f"{label} {value:+.2f} dB" for label, value in zip(("VV", "HH"), mean(mine, near) - mean(refs[0], near))), flush=True)
        if "save" in option:
            np.savez(os.path.join(option["save"], f"{name}_{ghz}.npz"), F=mine, N=record["unknowns"])


if __name__ == "__main__":
    main()
