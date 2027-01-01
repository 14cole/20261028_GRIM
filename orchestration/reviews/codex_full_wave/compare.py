"""compare.py FULL.npz PO.npz FOLDER: GRIM's fields of the 100 in rocket beside those that Codex's solver has archived.

The first two come from same_rocket.py. FOLDER holds matched_fields.csv, delivery_fields.csv, sharp_fields.csv and
large_pec.csv from tools/FULL_WAVE/results on the branch codex/full-wave-solver (git show BRANCH:PATH > FILE).
"""
import csv
import pathlib
import sys

import numpy as np


def level(field):
    return 20 * np.log10(np.maximum(np.abs(field), 1e-30)) + 10 * np.log10(4 * np.pi)


def archived(path, run, ghz=None):
    """(look, [VV, HH]) of this run."""
    out = np.full((360, 2), np.nan + 0j)
    with open(path) as file:
        for row in csv.DictReader(file):
            row = {key.lower(): each for key, each in row.items()}
            if row.get("method", row.get("run")) != run or ghz is not None and float(row["ghz"]) != ghz:
                continue
            out[int(float(row["az_deg"]))] = [complex(float(row[p + "_real_m"]), float(row[p + "_imag_m"])) for p in ("vv", "hh")]
    assert not np.isnan(out).any(), (path, run, ghz)
    return out


def by_codex(path, ghz):
    """GRIM's Full wave at 852b41e3, the version in main since UPD-279, as Codex ran it."""
    out = np.full((360, 2), np.nan + 0j)
    with open(path) as file:
        for row in csv.DictReader(file):
            if float(row["GHz"]) == ghz and float(row["scale"]) == 1:
                out[int(float(row["azimuth"]))] = [complex(float(row[p + "_re_m"]), float(row[p + "_im_m"])) for p in ("VV", "HH")]
    assert not np.isnan(out).any(), (path, ghz)
    return out


def says(name, mine, known, floor=-40.):
    a, b = level(mine), level(known)
    up, off = b >= floor, np.abs(a - b)
    look, pol = np.unravel_index(np.argmax(np.where(up, off, 0)), off.shape)
    weak = ~up
    print(f"   {name:46s} {up.sum():4d} looks above {floor:g} dBsm: within 3 dB {100 * np.mean(off[up] < 3):6.2f}%, within 1 dB "
          f"{100 * np.mean(off[up] < 1):6.2f}%, most {off[up].max():5.1f} dB (azimuth {look}, {'VH'[pol]*2}, {b[look, pol]:.1f} dBsm); "
          f"{weak.sum()} weaker, {(a[weak] > floor + 3).sum()} of them more than 3 dB above the floor")


def main():
    full, po, folder = np.load(sys.argv[1]), np.load(sys.argv[2]), pathlib.Path(sys.argv[3])
    for ghz in (1.5, 3., 4., 10.):
        if ghz < 10:
            best = archived(folder / "matched_fields.csv", "reference", ghz)
            other = {"Codex's solver, its default": archived(folder / "delivery_fields.csv", f"delivery-{ghz:g}"),
                     "GRIM's Full wave, as run by Codex": by_codex(folder / "sharp_fields.csv", ghz)}
        else:
            best, other = archived(folder / "large_pec.csv", "direct"), {}
        print(f"{ghz:g} GHz, against Codex's {'finest mesh' if ghz < 10 else 'only solution (its coarse setting)'}; "
              f"its strongest look {level(best).max():.1f} dBsm")
        if ghz in full["ghz"]:
            mine = full["full"][list(full["ghz"]).index(ghz)]
            says("Full wave in main", mine, best)
            says("  the same against Codex's default", mine, next(iter(other.values()))) if other else None
        for name, field in other.items():
            says(name, field, best)
        if ghz in po["ghz"]:
            at = list(po["ghz"]).index(ghz)
            says("PO alone", po["po"][at], best)
            says("PO, round body with GHOST", po["box"][at], best)


if __name__ == "__main__":
    main()
