"""referee.py TODAY.npz CURED.npz CODEX.npz [REF.npz]: a third solution as the referee between two, at the looks where they differ.

CODEX.npz is Codex's solver, as ../../cross_review/results/full_wave_solvers/run_codex.py writes it: from the tail to the nose in
each elevation. The others run from the nose to the tail. REF.npz is a reference to hold all three against.
"""
import sys

import numpy as np


def db(f):
    return 20 * np.log10(np.maximum(np.abs(f), 1e-30)) + 10 * np.log10(4 * np.pi)


def load(p, back=False):
    F = np.load(p)["F"][:, :2]
    return F.reshape(4, 181, 2)[:, ::-1].reshape(724, 2) if back else F


today, cured, codex = load(sys.argv[1]), load(sys.argv[2]), load(sys.argv[3], True)
t, c, x = db(today), db(cured), db(codex)


def missed(f, r):
    up = r >= -40
    return np.where(up, np.abs(f - r) > 3, f >= -40)


def told(name, f, r):
    up, off = r >= -40, np.abs(f - r)
    print(f"   {name:28} {missed(f, r).sum():4} of {f.size} missed, {100 * (off[up] <= 3).mean():.1f}% within 3 dB, {100 * (off[up] <= 1).mean():.1f}% within 1 dB, most {off[up].max():.1f} dB")


print("against Codex's solver:")
told("today", t, x)
told("corrected", c, x)
if len(sys.argv) > 4:
    r = db(load(sys.argv[4]))
    told("the reference", r, x)
    print("against the reference:")
    told("today", t, r)
    told("corrected", c, r)
    told("Codex's solver", x, r)
az = np.tile(np.arange(181), 4)[:, None] + np.zeros(2, int); el = np.repeat([0, 10, 20, 30], 181)[:, None] + np.zeros(2, int)
for limit in (3.0, 2.0, 1.0):
    some = (np.maximum(t, c) >= -40) & (np.abs(t - c) > limit)
    near = np.abs(c - x)[some] < np.abs(t - x)[some]
    print(f"the two differ by more than {limit:g} dB on {some.sum()} looks: Codex's solver is nearer to the corrected one on {near.sum()}, to today's on {(~near).sum()}; "
          f"mean distance to it {np.abs(c - x)[some].mean():.1f} dB (corrected), {np.abs(t - x)[some].mean():.1f} dB (today)")
some = np.argwhere((np.maximum(t, c) >= -40) & (np.abs(t - c) > 3))
print("the looks with more than 3 dB: " + "; ".join(f"{'VH'[j] * 2} {el[i, j]}/{az[i, j]}: {t[i, j]:.1f} today, {c[i, j]:.1f} corrected, {x[i, j]:.1f} Codex" for i, j in some))
