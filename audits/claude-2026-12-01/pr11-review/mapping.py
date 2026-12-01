"""Map a field computed at a placement back to placement O.  The convention is fixed on the plain control (python mapping.py)."""
import numpy as np
from body import PLACE
K0 = 2 * np.pi * 5.0e9 / 299792458.0; TH = np.deg2rad(np.arange(0.0, 360.0, 2.0))


def back(F, where, sign=-1, turn=+1):
    """Field of the placed body at angle theta -> field of the body at O at angle theta - rotation."""
    ang, T = PLACE[where]; phase = np.exp(sign * 2j * K0 * (np.cos(TH) * T[0] + np.sin(TH) * T[1])); s = int(round(ang / 2.0))
    return np.roll(F * phase, -turn * s)


err = lambda a, b: float(np.max(abs(a - b)) / np.max(abs(b)))
if __name__ == "__main__":
    for tree in ("main", "pr11"):
        o = np.load(f"results/plain_{tree}_O.npz")
        for where in ("A", "B"):
            z = np.load(f"results/plain_{tree}_{where}.npz")
            for sign in (+1, -1):
                for turn in (+1, -1):
                    print(tree, where, "sign", sign, "turn", turn, " ".join(f"{p} {err(back(z[p], where, sign, turn), o[p]):.2e}" for p in ("TE", "TM")))
