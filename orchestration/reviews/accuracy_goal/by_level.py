"""by_level.py REFERENCES FULL_WAVE PO [floor=-30]: where each method of the PO Solver misses, by the level of the look.

REFERENCES holds ref_NAME_GHZ_SIZE.npz and FULL_WAVE holds NAME_GHZ.npz (both "F"), PO holds NAME_GHZ.npz ("po" alone, "box" with "Solve
the round body with GHOST"): complex fields in meters, (elevation by azimuth, [VV, HH]). The references come from a solver that isn't
part of GRIM (orchestration/reviews/PO_full_wave_trial).
"""
import sys

import numpy as np

RUNS = (("codex", 1.5, ".11"), ("canards", 1.5, ".11"), ("cruise", 1.5, ".13"), ("cruciform", 1.5, ".13"), ("codex", 3.0, ".2"))


def level(field):
    return 20 * np.log10(np.maximum(np.abs(field), 1e-30)) + 10 * np.log10(4 * np.pi)


def main():
    references, full, po = sys.argv[1:4]
    floor = float(dict(each.split("=") for each in sys.argv[4:]).get("floor", -30))
    exact, ways = [], {"Full wave": [], "PO": [], "PO, round body with GHOST": []}
    for name, ghz, size in RUNS:
        exact.append(np.load(f"{references}/ref_{name}_{ghz:g}_{size}.npz")["F"])
        ways["Full wave"].append(np.load(f"{full}/{name}_{ghz:g}.npz")["F"])
        both = np.load(f"{po}/{name}_{ghz:g}.npz")
        ways["PO"].append(both["po"])
        ways["PO, round body with GHOST"].append(both["box"])
    known = level(np.concatenate(exact)).ravel()
    share = lambda which: 100 * np.mean(which)
    for way, fields in ways.items():
        mine = level(np.concatenate(fields)).ravel()
        # The size of what is wrong, as a field: the two may differ by one phase for the whole vehicle
        error = level(np.concatenate([mine_ - exact_ * np.exp(1j * np.angle(np.vdot(exact_, mine_))) for exact_, mine_ in zip(exact, fields)])).ravel()
        off = np.abs(mine - known)
        print(f"{way}: {len(known):,} looks, within 1, 3 and 5 dB {share(off < 1):.1f}, {share(off < 3):.1f} and {share(off < 5):.1f}%; what is wrong is as strong as "
              f"{np.median(error):.0f} dBsm in the middle, {np.percentile(error, 25):.0f} to {np.percentile(error, 75):.0f} for half of the looks")
        for low, high in ((0, 99), (-10, 0), (-20, -10), (-30, -20), (-40, -30), (-99, -40)):
            here = (known >= low) & (known < high)
            print(f"   {low:4d} to {high:3d} dBsm: {here.sum():5d} looks, within 3 dB {share(off[here] < 3):5.1f}%, 5 dB {share(off[here] < 5):5.1f}%; what is wrong {np.median(error[here]):5.0f} dBsm")
        missed, strong = off >= 3, known >= floor
        with_floor = np.abs(10 * np.log10((10 ** (mine / 10) + 10 ** (floor / 10)) / (10 ** (known / 10) + 10 ** (floor / 10))))
        print(f"   {missed.sum():,} looks missed by 3 dB or more: {share(known[missed] < -20):.0f}% of them weaker than -20 dBsm, {share(known[missed] < floor):.0f}% weaker than {floor:g} dBsm")
        print(f"   above {floor:g} dBsm {share(off[strong] < 3):.1f}% within 3 dB; weaker looks held {share(mine[~strong] < floor + 3):.1f}% below {floor + 3:g} dBsm; "
              f"with {floor:g} dBsm added to both {share(with_floor < 3):.1f}% within 3 dB")
        for wide in (10, 30):
            means, peaks = [], []
            for exact_, mine_ in zip(exact, fields):
                a, b = (np.abs(each.reshape(4, 181, 2)) ** 2 for each in (exact_, mine_))
                for start in range(0, 180, wide):
                    means.append(b[:, start:start + wide].mean(1) / a[:, start:start + wide].mean(1))
                    peaks.append(b[:, start:start + wide].max(1) / a[:, start:start + wide].max(1))
            means, peaks = (np.abs(10 * np.log10(np.concatenate(each).ravel())) for each in (means, peaks))
            print(f"   sectors of {wide} degrees: average within 3 dB {share(means < 3):.1f}%, 5 dB {share(means < 5):.1f}%; strongest look within 3 dB {share(peaks < 3):.1f}%, 5 dB {share(peaks < 5):.1f}%")


if __name__ == "__main__":
    main()
