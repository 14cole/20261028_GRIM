"""count.py CHECKOUT PLANS.json SEVEN.npy GHZ[,GHZ]: what a coupled solver would save at best, on the triangles of GRIM's own Full wave.

The round skin in rings, the fins and the skin around them with triangles, and one part between mirror planes at a time.
Belts and rings are those of Codex's trial (PLANS.json is its COUPLED_TRIAL/plans.json); the triangles, and so the share
of the fins, are GRIM's. SEVEN.npy is the body with seven fins (codex_full_wave/seven_fins.py makes it). "Work" counts
complex multiply-adds: a direct solution of each part's whole skin, against that of its triangles alone plus the
elimination of every ring order. The filling of the tables comes on top of it.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [sys.argv[1], sys.argv[1] + "/tools/GHOST"]
from GRIM_Backend.po.calculation import full_wave as fw                 # noqa: E402
from GRIM_Backend.po.calculation.mesh_estimate import MeshShape         # noqa: E402

drawings = Path(__file__).resolve().parents[3] / "reviews/accuracy_goal/drawings"
plans = {(each["body"], each["GHz"]): each for each in json.load(open(sys.argv[2]))}
for name in ("codex", "canards", "cruise", "cruciform", "seven"):
    shape = MeshShape(np.load(sys.argv[3] if name == "seven" else drawings / f"cad_{name}.npy"))
    size, parts = fw.Size.of(shape), 2 if name == "seven" else 4
    for ghz in map(float, sys.argv[4].split(",")):
        plan, side = plans[name, int(ghz)], fw.Plan(fw.Size.of(shape), [ghz], 724, None).largest()[1]
        skin = fw.even(fw.skin_of(shape), side)
        middle = skin.points[skin.faces].mean(axis=1)
        kept = np.hypot(middle[:, 0], middle[:, 1]) > plan["radius"] + 1e-4
        fins = kept.mean()
        for low, high in plan["belts"]:
            kept |= (middle[:, 2] >= low) & (middle[:, 2] <= high)
        whole, triangles = 1.5 * len(middle) / parts, 1.5 * kept.sum() / parts      # unknowns of one part
        orders = 2 * max(24, math.ceil(2 * math.pi * plan["radius"] * ghz / .299792458 + 18)) + 1
        rings = 2 * plan["intervals"] - 2                                           # unknowns of one order
        directly = parts * whole ** 3 / 3
        alone = parts * triangles ** 3 / 3
        joining = orders * (rings ** 3 / 3 + rings ** 2 * triangles + rings * triangles ** 2)
        print(f"{name:10s} {ghz:4.0f} GHz | unknowns {whole * parts:9,.0f} | fins and the skin around them {kept.mean():4.0%} (Codex "
              f"{sum(plan['band_sizes']) / sum(plan['fw_sizes']):4.0%}), fins alone {fins:4.0%} | work: whole skin {directly:8.2e}, triangles alone "
              f"{alone:8.2e}, joining the rings {joining:8.2e}, {directly / (alone + joining):5.1f} times less | one part, GB in single precision: "
              f"whole skin {8 * whole ** 2 / 1e9:5.1f}, with rings {8 * triangles ** 2 / 1e9:5.1f}", flush=True)
