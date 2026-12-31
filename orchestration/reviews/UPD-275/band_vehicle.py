"""band_vehicle.py CHECKOUT VEHICLES NAME CASE GHZ;GHZ;… [finer=1.6] [most=32000]: does "Full wave" hold between the usual test frequencies?

cad_NAME.npy of VEHICLES (meters, nose at +z) with the coating CASE as in finer_vehicle.py, solved by GRIM with the triangles that
the tab takes at each frequency, and again with sides shorter by "finer", or by less where that would take more than "most"
unknowns (32,000 need 8.2 GB). VV and HH from nose to tail at the elevations 0 to 30.
Both solutions are GRIM's: the difference shows what the size of the triangles does, and a false resonance, which would stand at
another frequency with other triangles.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "../UPD-274"), os.path.join(HERE, "../../checks/full_wave")]
from known import db, option


def main():
    import numpy as np
    from by_sides import C0, ETA0, solved_with
    from coated_refs import on_fins
    from coated_round import ohms
    from GRIM_Backend.po.calculation import full_wave as fw
    from GRIM_Backend.po.calculation.mesh_estimate import MeshShape
    vehicles, name, case, frequencies = sys.argv[2:6]
    drawn = np.load(f"{vehicles}/cad_{name}.npy")
    fins = on_fins(name, drawn)
    skins, coat = [], np.zeros(len(drawn), int)
    for each in case.split("&") if case != "bare" else []:
        where, skin = each.split("=")
        skins.append(skin)
        coat[{"all": fins | ~fins, "fins": fins, "body": ~fins}[where]] = len(skins)
    shape = MeshShape(drawn)
    share = shape.area[coat > 0].sum() / shape.area.sum()
    turned = drawn @ np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])         # nose to +y, up to +z
    counted = np.zeros(4, int)
    for ghz in map(float, frequencies.split(";")):
        values = [ohms(skin, ghz) for skin in skins]
        impedance = np.array([[value / ETA0] for value in values]) if values else None
        side = fw.Plan(fw.Size.of(shape, share), [ghz], 724, impedance).largest()[1] * ghz * 1e9 / C0
        mine, few, took = solved_with(turned, coat, values, ghz, side)
        ratio = min(float(option.get("finer", "1.6")), (float(option.get("most", "32000")) / few) ** 0.5)
        right, many, longer = solved_with(turned, coat, values, ghz, side / ratio)
        words = []
        for p, label in enumerate(("VV", "HH")):
            level = db(right[:, p])
            off, below = np.abs(db(mine[:, p]) - level), level.max() - level
            counted += [len(off), (off < 1).sum(), (off < 3).sum(), 0]
            words.append(f"{label} 1 dB {100 * np.mean(off < 1):5.1f}% 3 dB {100 * np.mean(off < 3):5.1f}% most {off.max():5.1f} at -{below[off.argmax()]:.0f} dB; within 30 dB of the peak at most {off[below < 30].max():.2f}"
                         + (f", first miss at -{below[off >= 3].min():.0f} dB" if (off >= 3).any() else ""))
        print(f"{name} {case} {ghz:5.3f} GHz: sides {side:.3f}, {few:,} unknowns {took:.0f} s; finer {many:,} {longer:.0f} s | " + " | ".join(words), flush=True)
    print(f"ALL {name} {case}: {counted[0]:,} looks, within 1 dB {100 * counted[1] / counted[0]:.1f}%, within 3 dB {100 * counted[2] / counted[0]:.1f}%", flush=True)


if __name__ == "__main__":
    main()
