"""Generate full-wave fields before running GRIM. Scratch files outside the tree."""
from pathlib import Path
import sys
import numpy as np
from efie import solve_panel

AZ = np.linspace(-30, 30, 61)
F = np.linspace(.8, 1.6, 21)
SPOT = [0, 5, 10, 15, 20]


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    for case, fs, kw in [
        ("half", F, dict(pitch=.5)),
        ("quarter", F, dict(pitch=.25)),
        ("framed", F[SPOT], dict(length=30, pitch=.25)),
        ("sixth", F[SPOT], dict(pitch=1/6)),
        ("extra", np.delete(F, SPOT), dict(pitch=1/6)),
        ("framed_half", F[SPOT], dict(length=30, pitch=.5)),
        ("quad", [1.2], dict(pitch=.25, order=10)),
        ("eighth", [1.2], dict(pitch=.125)),
    ]:
        curves = []
        for f in fs:
            print(case, f, flush=True)
            curves.append([solve_panel(f, AZ, gap=g, check=(case == "quarter" and f in F[SPOT]),
                                       **kw) for g in (0, 1)])
        np.save(out/(case+".npy"), np.stack(curves, axis=-1))


if __name__ == "__main__":
    run(Path(sys.argv[1]))


def partitions(out):
    for length in (24, 30):
        for pitch in (.5, .25):
            fields = [solve_panel(1.2, AZ, gap=g, length=length, pitch=pitch, partition=True)
                      for g in (0, 1)]
            np.save(out/f"parts_{length}_{pitch}.npy", fields[1]-fields[0])
