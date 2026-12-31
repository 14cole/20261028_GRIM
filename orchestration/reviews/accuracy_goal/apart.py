"""apart.py [floor=-40] REFERENCE.npz CASE.npz … [/ REFERENCE.npz CASE.npz …]

How far solutions of the same body lie from a reference: the share of the looks from the floor up that are within 3 dB
and 1 dB, the largest miss, and the field that separates the two, as the return in dBsm that it would have by itself.
The files hold complex fields in meters as "F" (look, VV HH). With several references, one per body and the cases in the
same order, a last block adds the bodies up.
"""
import sys

import numpy as np

BANDS = ((0, 99), (-10, 0), (-20, -10), (-30, -20), (-40, -30))


def level(field):
    return 20 * np.log10(np.maximum(np.abs(field), 1e-30)) + 10 * np.log10(4 * np.pi)


def told(name, unknowns, reference, off, error, high, floor):
    seen = reference >= floor
    print(f"{name:<34s} {unknowns:>10s}  {100 * np.mean(off[seen] < 3):7.2f}% {100 * np.mean(off[seen] < 1):6.1f}% {off[seen].max():6.1f} dB"
          f" {np.median(error):7.1f} dBsm   " + " ".join(
              f"{100 * np.mean(off[some] < 3):5.1f}" if (some := (reference >= low) & (reference < up)).any() else "    -"
              for low, up in BANDS) + f"   {high} of {np.sum(~seen)}", flush=True)


def main():
    floor = float(next((each[6:] for each in sys.argv if each.startswith("floor=")), -40))
    groups = " ".join(each for each in sys.argv[1:] if not each.startswith("floor=")).split(" / ")
    print(f"{'':34s} {'unknowns':>10s}  within 3 dB   1 dB      most   apart by        by level of the reference {BANDS}; weaker looks above {floor + 3:g}")
    every = {}
    for group in groups:
        first, *cases = group.split()
        right = np.load(first)
        print(f"{first} ({int(right['N']):,} unknowns, {np.sum(level(right['F']) >= floor):,} looks from {floor:g} dBsm up)")
        for at, case in enumerate(cases):
            mine = np.load(case)
            turn = np.angle(np.sum(mine["F"] * right["F"].conj()))      # two meshes of a body may lie a little apart
            reference, found = level(right["F"]).ravel(), level(mine["F"]).ravel()
            row = reference, np.abs(found - reference), level(mine["F"] * np.exp(-1j * turn) - right["F"]).ravel()
            high = int(np.sum(found[reference < floor] >= floor + 3))
            told(case, f"{int(mine['N']):,}", *row, high, floor)
            every.setdefault(at, []).append((case, int(mine["N"]), high) + row)
    if len(groups) > 1:
        print(f"all {len(groups)} together")
        for rows in every.values():
            told("  " + rows[0][0], f"{sum(row[1] for row in rows) // len(rows):,}", *(np.concatenate([row[k] for row in rows]) for k in (3, 4, 5)),
                 sum(row[2] for row in rows), floor)


if __name__ == "__main__":
    main()
