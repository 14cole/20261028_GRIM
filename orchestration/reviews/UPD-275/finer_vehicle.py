"""finer_vehicle.py CHECKOUT VEHICLES NAME GHZ CASE [side=0.22;0.16;0.13] [save=FOLDER]: how fine must the triangles of a vehicle be?

cad_NAME.npy of VEHICLES (meters, nose at +z) with the coating CASE as in coated_vehicles.py (bare, all=SKIN, fins=SKIN,
body=SKIN, or two with &), solved by GRIM with these sides in wavelengths: how far each is from the last, which must be the
finest, from nose to tail at the elevations 0 to 30. The first number may be "tab": what the tab would take. No other solver
is needed, so this goes to frequencies where the references would not fit into memory.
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
    vehicles, name, ghz, case = sys.argv[2:6]
    ghz = float(ghz)
    drawn = np.load(f"{vehicles}/cad_{name}.npy")
    fins = on_fins(name, drawn)
    skins, coat = [], np.zeros(len(drawn), int)
    for each in case.split("&") if case != "bare" else []:
        where, skin = each.split("=")
        skins.append(skin)
        coat[{"all": fins | ~fins, "fins": fins, "body": ~fins}[where]] = len(skins)
    values = [ohms(skin, ghz) for skin in skins]
    shape = MeshShape(drawn)
    share = shape.area[coat > 0].sum() / shape.area.sum()
    impedance = np.array([[value / ETA0] for value in values]) if values else None
    tab = fw.Plan(fw.Size.of(shape, share), [ghz], 724, impedance).largest()[1] * ghz * 1e9 / C0
    sides = [tab if each == "tab" else float(each) for each in option.get("side", "tab;0.16;0.13").split(";")]
    turned = drawn @ np.array([[0.0, 0.0, 1.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])         # nose to +y, up to +z
    found = []
    print(f"{name}, {ghz:g} GHz, {case}: the tab takes sides of {tab:.3f} wavelengths; {100 * share:.0f}% coated", flush=True)
    for side in sides:
        field, count, took = solved_with(turned, coat, values, ghz, side)
        found.append(field)
        print(f"   sides of {side:.3f} wavelengths: {count:,} unknowns, {took:.0f} s", flush=True)
        if "save" in option:
            os.makedirs(option["save"], exist_ok=True)
            np.savez(f"{option['save']}/{name}_{ghz:g}_{case}_{side:.3f}.npz", F=field)
    right = db(found[-1])
    level = right - right.max(axis=0)
    for side, field in zip(sides[:-1], found):
        off = np.abs(db(field) - right)
        for p, label in enumerate(("VV", "HH")):
            wrong, strong = off[:, p] >= 3, level[:, p] > -30
            print(f"   {side:.3f} against {sides[-1]:.3f} {label}: within 1 dB {100 * np.mean(off[:, p] < 1):5.1f}%, 3 dB {100 * np.mean(~wrong):5.1f}%, most {off[:, p].max():.1f} dB; "
                  f"within 30 dB of the peak ({strong.sum()} looks) {100 * np.mean(~wrong[strong]):5.1f}%, most {off[strong, p].max():.1f}"
                  + (f"; those beyond 3 dB lie {-level[wrong, p].max():.0f} dB or more below the peak" if wrong.any() else ""), flush=True)


if __name__ == "__main__":
    main()
