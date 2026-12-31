"""known.py CHECKOUT KIT [names=ball;can;disk;spindle] [flip=1]: "Full wave" against bodies with known answers.

KIT is the folder that ``orchestration/checks/full_wave/bodies.py CHECKOUT KIT`` writes: the ball's exact series,
and GHOST's round-body solver for the others. For each frequency: how far levels and phases of VV and HH are off,
at 181 azimuths and the elevations 0, 10, 20 and 30, and VH where the body returns none.
"""
import os
import sys
import tempfile
import time
import warnings

warnings.simplefilter("ignore")
tree, kit = sys.argv[1], sys.argv[2]
option = dict(each.split("=", 1) for each in sys.argv[3:] if "=" in each)
sys.path[:0] = [tree, tree + "/tools/GHOST"]


def db(field):
    import numpy as np
    return 20.0 * np.log10(np.maximum(np.abs(field), 1e-12)) + 10.0 * np.log10(4.0 * np.pi)


def solved(mesh, ghz, az, el, units="m", **more):
    """F as (azimuth, elevation, frequency, [VV, HH, VH]) from the file that GRIM writes, and its record."""
    import json
    import numpy as np
    from GRIM_Backend.po.calculation.mesh_estimate import estimate_body_from_mesh
    with tempfile.TemporaryDirectory() as folder:
        made = estimate_body_from_mesh(mesh, units=units, output_grim=os.path.join(folder, "x.grim"),
                                       frequencies_ghz=list(ghz), azimuths_deg=list(az), elevations_deg=list(el),
                                       **{"full_wave": True, **more})
        with np.load(made["output"], allow_pickle=False) as file:
            names = [str(each) for each in file["polarizations"]]
            field = file["rcs_complex"]
            record = json.loads(str(file["component_provenance_json"]))
    return field[..., [names.index(each) for each in ("VV", "HH", "VH")]], record, made


def main():
    import numpy as np
    for name in option.get("names", "ball;can;disk;spindle").split(";"):
        with np.load(f"{kit}/{name}.npz") as file:
            ghz, az, el, exact = (file[key] for key in ("ghz", "az", "el", "field"))
        places = [(a, e) for e in np.unique(el) for a in np.unique(az)]
        order = {(a, e): i for i, (a, e) in enumerate(zip(az, el))} if len(az) == len(exact) else None
        begun = time.time()
        field, record, made = solved(f"{kit}/{name}.stl", ghz, np.unique(az), np.unique(el),
                                     flip_normals=option.get("flip") == "1")
        took = time.time() - begun
        mine = np.array([[field[np.searchsorted(np.unique(az), a), np.searchsorted(np.unique(el), e), f]
                          for f in range(len(ghz))] for a, e in places])
        known = exact if order is None else np.array([exact[order[place]] for place in places])
        print(f"== {name}: {took:.0f} s, most unknowns {record['unknowns']:,}, warnings {made['warnings']}", flush=True)
        for f, frequency in enumerate(ghz):
            words = []
            for pol, label in enumerate(("VV", "HH")):
                off, level = db(mine[:, f, pol]) - db(known[:, f, pol]), db(known[:, f, pol])
                strong = level > level.max() - 30.0
                turn = np.degrees(np.angle(mine[:, f, pol] / known[:, f, pol]))[strong]
                words.append(f"{label} within 1 dB {100 * np.mean(np.abs(off) < 1):5.1f}%  3 dB {100 * np.mean(np.abs(off) < 3):5.1f}%"
                             f"  most {np.abs(off).max():5.2f} dB ({level[np.abs(off).argmax()] - level.max():4.0f} dB from the peak)"
                             f"  mean {off[strong].mean():+.2f}  phase {np.mean(turn):+.1f} up to {np.abs(turn).max():.1f} deg")
            swapped = np.mean(np.abs(db(mine[:, f, 0]) - db(known[:, f, 1])) < 1)
            cross = db(mine[:, f, 2]).max() - db(known[:, f]).max()
            print(f"  {frequency:6.4f} GHz  " + "\n              ".join(words)
                  + f"\n              (VV against HH within 1 dB {100 * swapped:.0f}%; strongest VH {cross:.0f} dB from the peak)", flush=True)


if __name__ == "__main__":
    main()
