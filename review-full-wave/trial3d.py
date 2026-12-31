"""Each run assembles and solves a single 3D exterior problem."""

import sys

import numpy as np

import solid_disk
from coupled import level, path, solve
from fuselage import body
from tail_trial import design

# Fields are saved only during the replay. The public tables preserve every look.
runs = [
    "disk5_16",
    "fast5_16",
    "fast7_20",
    "hull6_17",
    "hull7_18",
    "coarse",
    "middle",
    "fine",
]


def geometry(name):
    if name == "disk5_16":
        return solid_disk.design(5, 16)
    if name == "fast5_16":
        return solid_disk.design(5, 16, seed=83)
    if name == "fast7_20":
        return solid_disk.design(7, 20, seed=83, perturb=0.01)
    if name == "hull6_17":
        return body()
    if name == "hull7_18":
        return body(7, 0.098, 18, ng=8, nc=5, depth=0.28, ratio=0.085)
    return design(name)


def ridge(name):
    if name == "disk5_16":
        return 0.0
    if name == "hull6_17":
        return 2.0e-7
    return 1.0e-7


def archive(name):
    return path / f"{name}.tmp.npz"


def run(name):
    a, x, stats = solve(*geometry(name), ridge=ridge(name))
    np.savez(archive(name), y=level(a), x=x, stats=stats)


if __name__ == "__main__":
    run(sys.argv[1])
