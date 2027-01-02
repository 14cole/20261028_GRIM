"""trust.py [only=NAME,NAME,…] [each=85] [table]: from which level on can PO be believed, by the level that it shows itself?

The files in this folder are full wave, those in po/ are PO (NAME_GHZ_po.npz) and PO with GHOST's round body (NAME_GHZ_box.npz), as
GRIM's estimate_body_from_mesh gives them on meshes by its guide. Each has F (724, 2): VV and HH in meters, elevation 0, 10, 20 and
30 degrees with 181 azimuths from the nose to the tail.

Counted are single looks and averages of the power over 5, 10 and 30 degrees of azimuth, at every degree where they fit between 0 and
180. The limit is the lowest one in steps of 5 dB at which 90% of all values that PO shows there or above lie within 3 dB of full wave,
and at least EACH % on every vehicle in VV and in HH by itself (where it has five values or more). The same has to hold for every higher
limit. ``table`` prints the shares for every limit instead.
"""
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
NAMES, WIDTHS, LIMITS = ("codex", "canards", "cruise", "cruciform", "seven"), (0, 5, 10, 30), range(-40, 21, 5)
CASES = (("6", "", "6 GHz, bare metal"), ("10", "", "10 GHz, bare metal"), ("6", "_coated", "6 GHz, magnetic coating all over"))
WAYS = (("po", "PO"), ("box", "PO with GHOST's round body"))


def power(path):
    return 4 * np.pi * np.abs(np.load(path)["F"][:, :2]).reshape(4, 181, 2) ** 2


def averaged(p, degrees):
    if not degrees:
        return p
    half = .5 * (p[:, 1:] + p[:, :-1])
    total = np.cumsum(np.concatenate([np.zeros((4, 1, 2)), half], 1), 1)
    return (total[:, degrees:] - total[:, :-degrees]) / degrees


def level(p):
    return 10 * np.log10(np.maximum(p, 1e-30))


def values(names, ghz, skin, way, degrees):
    """for each vehicle and polarization: the levels that PO shows, and whether each is within 3 dB of full wave"""
    found = {}
    for name in names:
        full, po = (level(averaged(power(path), degrees)) for path in (HERE / f"{name}_{ghz}{skin}.npz", HERE / f"po/{name}_{ghz}{skin}_{way}.npz"))
        for k, pol in enumerate(("VV", "HH")):
            found[name, pol] = po[..., k].ravel(), np.abs(po - full)[..., k].ravel() <= 3
    return found


def share(found, limit):
    """of everything that PO shows at the limit or above: the share within 3 dB, the lowest one of any vehicle and polarization, how many"""
    each = [right[shown >= limit] for shown, right in found.values()]
    whole = np.concatenate(each)
    return whole.mean() if len(whole) else np.nan, min((e.mean() for e in each if len(e) >= 5), default=np.nan), len(whole)


def limit_of(found, each):
    best = None
    for limit in reversed(LIMITS):
        of_all, lowest, count = share(found, limit)
        if count and not (of_all >= .9 and not lowest < each):
            break
        if count:
            best = limit
    return best


def main(*given):
    told = dict(a.split("=") for a in given if "=" in a)
    for ghz, skin, title in CASES:
        names = [n for n in told.get("only", ",".join(NAMES)).split(",") if (HERE / f"{n}_{ghz}{skin}.npz").exists()]
        if not names:
            continue
        for way, method in WAYS:
            print(f"{title}, {method} ({', '.join(names)})")
            for degrees in WIDTHS:
                found, what = values(names, ghz, skin, way, degrees), f"{degrees} degrees" if degrees else "single looks"
                if "table" in given:
                    row = [(limit, share(found, limit)) for limit in LIMITS]
                    print(f"  {what:12s} " + "  ".join(f"{limit:+d}: {100 * a:.0f} ({100 * b:.0f}) {n}" for limit, (a, b, n) in row if n))
                    continue
                best = limit_of(found, float(told.get("each", 85)) / 100)
                of_all, lowest, count = share(found, best)
                rest = np.concatenate([right[(shown < best) & (shown >= -40)] for shown, right in found.values()])
                print(f"  {what:12s} from {best:+d} dBsm on {100 * of_all:.0f}% within 3 dB, {100 * lowest:.0f}% on the worst vehicle and polarization; "
                      f"{100 * count / (count + len(rest)):.0f}% of what it shows at -40 dBsm or more" + (f"; of the rest {100 * rest.mean():.0f}%" if len(rest) else ""))


if __name__ == "__main__":
    main(*sys.argv[1:])
