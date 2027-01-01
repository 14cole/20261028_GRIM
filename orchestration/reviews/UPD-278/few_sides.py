"""few_sides.py CHECKOUT [GHZ=1.5;3] [DRAWING.npy…]: the size in full wave of round bodies drawn with few sides, as GRIM first tells it and as it is.

A tube of 0.1 m radius, 1 m long, with 8 to 36 sides, and drawings in meters (triangles, 3, 3), such as those that
../PO_full_wave_trial/cad.py makes: cad.py NAME SIDES OUT.npy.
"""
import os
import sys

import numpy as np

tree = os.path.abspath(sys.argv[1])
sys.path[:0] = [tree, tree + '/tools/GHOST']
from GRIM_Backend.po.calculation import full_wave as fw
from GRIM_Backend.po.calculation.mesh_estimate import MeshShape


def tube(sides, radius=0.1, length=1.0):
    turn = 2 * np.pi * np.arange(sides) / sides
    ring = np.c_[radius * np.cos(turn), radius * np.sin(turn)]
    low, high = (np.c_[ring, np.full(sides, z)] for z in (-length / 2, length / 2))
    found = []
    for i in range(sides):
        j = (i + 1) % sides
        found += [(low[i], low[j], high[j]), (low[i], high[j], high[i]), (high[i], high[j], (0, 0, length / 2)), (low[j], low[i], (0, 0, -length / 2))]
    return np.array(found, float)


def show(name, triangles, ghz):
    shape = MeshShape(triangles)
    skin, size, row = fw.skin_of(shape), fw.Size.of(shape), []
    for each in ghz:
        plan = fw.Plan(size, [each], 360)
        side = plan.groups[0][2]
        real = 1.5 * len(fw.even(skin, side).faces)
        row.append(f"{each:g} GHz told {plan.unknowns(side):7,.0f} unknowns, {plan.bytes() / 1e9:4.1f} GB, real {real:7,.0f}, {fw._bytes(real, 360) / 1e9:4.1f} GB")
    print(f"{name}: " + '; '.join(row), flush=True)


if __name__ == '__main__':
    ghz = [float(x) for each in sys.argv[2:] if each[0].isdigit() and not each.endswith('.npy') for x in each.split(';')] or [1.5, 3.0]
    drawings = [each for each in sys.argv[2:] if each.endswith('.npy')]
    for sides in (8, 10, 12, 14, 16, 18, 24, 36):
        show(f"tube of {sides:2d} sides, bends of {360 / sides:4.1f} deg", tube(sides), ghz)
    for each in drawings:
        show(os.path.basename(each), np.load(each), ghz)
