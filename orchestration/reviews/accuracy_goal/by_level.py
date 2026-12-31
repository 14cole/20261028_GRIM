"""by_level.py REFERENCES WAY=FOLDER[:KEY] … [floor=-40]: where each way misses, by the level of the look.

REFERENCES and each FOLDER hold NAME_GHZ.npz with a complex field in meters, (elevation by azimuth, [VV, HH]) with 181
azimuths from the nose to the tail at each of the elevations 0, 10, 20 and 30: "F" if no KEY is given. All runs in
REFERENCES are taken together. The references aren't part of GRIM (see README.md).

by_level.py refs "Full wave=full" "PO=po:po" "PO, round body with GHOST=po:box"
"""
import glob
import os
import sys

import numpy as np


def level(field):
    return 20 * np.log10(np.maximum(np.abs(field), 1e-30)) + 10 * np.log10(4 * np.pi)


def share(which):
    return 100 * np.mean(which)


def main():
    folder, *more = sys.argv[1:]
    floor = float(next((each[6:] for each in more if each.startswith("floor=")), -40))
    runs = sorted(os.path.basename(each) for each in glob.glob(f"{folder}/*.npz"))
    exact = [np.load(f"{folder}/{run}")["F"] for run in runs]
    known = level(np.concatenate(exact)).ravel()
    print(f"{len(runs)} runs, {len(known):,} looks: {', '.join(run[:-4] for run in runs)}")
    for way, place in (each.split("=", 1) for each in more if not each.startswith("floor=")):
        place, _, key = place.partition(":")
        fields = [np.load(f"{place}/{run}")[key or "F"] for run in runs]
        mine = level(np.concatenate(fields)).ravel()
        # The size of what is wrong, as a field: the two may differ by one phase for the whole vehicle
        error = level(np.concatenate([mine_ - exact_ * np.exp(1j * np.angle(np.vdot(exact_, mine_)))
                                      for exact_, mine_ in zip(exact, fields)])).ravel()
        off = np.abs(mine - known)
        print(f"{way}: within 1, 3 and 5 dB {share(off < 1):.1f}, {share(off < 3):.1f} and {share(off < 5):.1f}%; what is "
              f"wrong is as strong as {np.median(error):.0f} dBsm in the middle, {np.percentile(error, 25):.0f} to "
              f"{np.percentile(error, 75):.0f} for half of the looks")
        for low, high in ((0, 99), (-10, 0), (-20, -10), (-30, -20), (-40, -30), (-99, -40)):
            here = (known >= low) & (known < high)
            print(f"   {low:4d} to {high:3d} dBsm: {here.sum():5d} looks, within 3 dB {share(off[here] < 3):5.1f}%, "
                  f"5 dB {share(off[here] < 5):5.1f}%; what is wrong {np.median(error[here]):5.0f} dBsm")
        missed, strong = off >= 3, known >= floor
        print(f"   {missed.sum():,} looks missed by 3 dB or more: {share(known[missed] < -20):.0f}% of them weaker than -20 "
              f"dBsm, {share(known[missed] < -30):.0f}% weaker than -30 dBsm")
        print(f"   {strong.sum():,} looks above {floor:g} dBsm: {share(off[strong] < 3):.1f}% within 3 dB, most "
              f"{off[strong].max():.1f} dB; {np.sum(mine[~strong] >= floor + 3)} of {np.sum(~strong)} weaker looks above "
              f"{floor + 3:g} dBsm")
        for wide in (10, 30):
            means, peaks = [], []
            for exact_, mine_ in zip(exact, fields):
                a, b = (np.abs(each.reshape(4, 181, 2)) ** 2 for each in (exact_, mine_))
                for start in range(0, 180, wide):
                    means.append(b[:, start:start + wide].mean(1) / a[:, start:start + wide].mean(1))
                    peaks.append(b[:, start:start + wide].max(1) / a[:, start:start + wide].max(1))
            means, peaks = (np.abs(10 * np.log10(np.concatenate(each).ravel())) for each in (means, peaks))
            print(f"   sectors of {wide} degrees: average within 3 dB {share(means < 3):.1f}%, 5 dB {share(means < 5):.1f}%; "
                  f"strongest look within 3 dB {share(peaks < 3):.1f}%, 5 dB {share(peaks < 5):.1f}%")


if __name__ == "__main__":
    main()
