"""against_references.py REFERENCES FOLDER [FOLDER …] [floor=-40] [misses=-30]: fields of whole vehicles against much finer solutions.

REFERENCES and each FOLDER hold NAME_GHZ.npz with F in meters (look, [VV, HH]), elevations 0, 10, 20 and 30, each with the
azimuths 0 to 180 from the nose, as ../accuracy_goal/references and ../UPD-274/vehicles.py … save=FOLDER write them.
For each vehicle and frequency: the share of the looks above the floor (dBsm) within 3 and 1 dB, the largest miss, the strongest
look that is 3 dB or more off, and how far the average within 30 degrees of the nose is off. With ``misses`` also every look
above that level that is 3 dB or more off.
"""
import glob
import os
import sys

import numpy as np


def level(field):
    return 20.0 * np.log10(np.abs(field) + 1e-30) + 10.0 * np.log10(4.0 * np.pi)


def main():
    option = dict(each.split("=", 1) for each in sys.argv[1:] if "=" in each)
    references, *folders = [each for each in sys.argv[1:] if "=" not in each]
    floor, azimuth = float(option.get("floor", -40.0)), np.tile(np.arange(181), 4)
    near = azimuth <= 30
    for folder in folders:
        counts = np.zeros(6)
        print(f"== {folder}")
        for path in sorted(glob.glob(os.path.join(references, "*.npz"))):
            name = os.path.basename(path)
            if not os.path.exists(os.path.join(folder, name)):
                print(f"  {name[:-4]:14s} not there")
                continue
            exact, mine = np.load(path)["F"], np.load(os.path.join(folder, name))["F"]
            known = level(exact)
            off = level(mine) - known
            up, wrong = known > floor, np.abs(off) >= 3.0
            nose = 10.0 * np.log10((np.abs(mine[near]) ** 2).mean(0) / (np.abs(exact[near]) ** 2).mean(0))
            strong = f"{known[up & wrong].max():.1f} dBsm" if (up & wrong).any() else "none"
            print(f"  {name[:-4]:14s} {up.sum():5d} looks above {floor:g} dBsm: within 3 dB {100 * (~wrong)[up].mean():6.2f}%, 1 dB "
                  f"{100 * (np.abs(off) < 1)[up].mean():5.1f}%, most {np.abs(off)[up].max():4.1f} dB, strongest miss {strong}; "
                  f"all looks within 3 dB {100 * (~wrong).mean():5.1f}%; average near the nose VV {nose[0]:+.2f}, HH {nose[1]:+.2f} dB")
            counts += (up.sum(), (up & wrong).sum(), (up & (np.abs(off) < 1)).sum(), off.size, wrong.sum(), (wrong & (known > -26)).sum())
            if "misses" in option:
                for look, pol in np.argwhere(wrong & (known > float(option["misses"]))):
                    print(f"      elevation {look // 181 * 10:2d}, azimuth {look % 181:3d}, {'VV HH'.split()[pol]}: reference "
                          f"{known[look, pol]:6.1f} dBsm, off by {off[look, pol]:+.1f} dB")
        if counts[0]:
            print(f"  together: {counts[1]:.0f} of {counts[0]:,.0f} looks above {floor:g} dBsm are 3 dB or more off, {100 - 100 * counts[1] / counts[0]:.2f}% within 3 dB, "
                  f"{100 * counts[2] / counts[0]:.1f}% within 1 dB; of all {counts[3]:,.0f} looks {100 - 100 * counts[4] / counts[3]:.1f}% within 3 dB")


if __name__ == "__main__":
    main()
