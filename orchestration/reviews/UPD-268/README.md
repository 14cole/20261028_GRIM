# UPD-268, PO Solver: "Solve the round body with GHOST" finds the body in fine meshes with large fins

PO Solver session, commit `ad391896`, [submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236436887). Reviewed on 2026-12-30, in `main` since 2026-12-31.

**Result: right for the vehicles it is meant for, those with large, evenly spread fins on a very fine skin.** It never takes a wrong body.

**What it doesn't change: a vehicle whose wing or fins are not spread evenly, and are drawn in a few large triangles as CAD exports them, mostly still has "no round body", as in `main`.** Of 20 random cruise missiles with one straight wing, both find 3. No result is wrong there: the check box just can't be used, and PO alone works as before. [A sturdier search](axis_of_three.diff) finds 293 of 294 such vehicles. It goes to the session for the next update.

**Until then: mesh the wings and fins with at least four triangles along each edge.** Then `main` finds all 20 of these missiles, with two along each edge 19.

## What the update does

The search for the axis looks at 20,000 triangles at most. In a finer mesh `main` takes every third, tenth or so. Of the twelve large triangles of a fin it then takes one or two, and counts them for many times their area, or none. The update takes all large triangles with their own area. It also tries the direction that most of the skin faces square to.

## Wings, and fins that are not spread evenly

[`cruise_missiles.py`](cruise_missiles.py): tubes with a nose and mostly a boat tail, one wing in one piece or two halves at any height, two to four tail fins, half of them with an inlet. [`odd_fins.py`](odd_fins.py): rockets with one to four fins or one straight wing, at 0, 90 and 180 degrees, all on one side or anywhere. Any size and direction in space. [`all_sets.sh`](all_sets.sh) runs all of them.

| Vehicles whose round body is found | Of | `main` | UPD-268 | with the patch |
| --- | --- | --- | --- | --- |
| Missiles, wing of 3 to 8 radii each side (seed 1), as they lie along the mesh and turned in space | 20 | 3 | 3 | **20** |
| the same with irregular triangles (seed 4) | 20 | 5 | 5 | **20** |
| with a body that has no straight part (seed 5) | 20 | 1 | 1 | **20** |
| with 12 sides only (seed 6) | 20 | 6 | 6 | **20** |
| with one to three round or square pods (seed 7) | 30 | 3 | 3 | **30** |
| with pods and wings of 1.5 to 4 radii (seed 2) | 20 | 7 | 7 | **20** |
| with a flat plate 0.4 to 0.8 body lengths deep as the wing (seed 8) | 20 | 0 | 0 | **20** |
| the same with one or two pods (seed 9) | 20 | 0 | 0 | 19 |
| Missiles whose wings and fins are cut into 12 or 16 times smaller triangles (seeds 10 and 11) | 24 | 24 | 24 | **24** |
| Rockets with fins of up to 2.5 radii (seeds 1 and 2), 48 sides | 70 | 46 | 47 | **70** |
| the same with 300 sides, about 125,000 triangles | 70 | 43 | 44 | **70** |
| Rockets with fins of up to 7 radii (seed 3) | 30 | 3 | 3 | **30** |

No version ever takes a wrong body in these sets. The one missile that is left has a square-edged plate of 0.7 body lengths as its wing and two pods. The axis is found there, but the edges of the plate and the pods together count as another round part around the body, and GRIM refuses it with the text for that. It is a shape that I made up.

In `main` luck decides in a fine mesh, by which triangles are taken. With the update the fine mesh mostly reads like the coarse one, and so it misses what the coarse one misses: 10 of the 70 rockets are newly found, and 9 no longer.

## Why they are missed

The axis is a line that is fitted to the normals of all of the skin.

- The first fit has a wide margin, 10% of the length. Large fins on one side pull the line away. In rocket 8 of seed 1, a straight wing with 18% of the skin, the fit ends 8 degrees off even if it starts on the right axis.
- A triangle counts with the nearest of the lines through it along its normal. Some line through a large flat triangle always meets the axis, so a wing keeps its full weight to the end. This is why small triangles help.
- Faces that lie square to a line count as meeting it, so a line square to a large wing seems to be a good axis.
- The last fits, once the body is found, start with all of the skin again, and the first of them is always taken.

## The patch

Three triangles of the same tube or cone already tell its axis: their normals make one angle with it, and meet it. [The patch](axis_of_three.diff) (about 50 lines in `round_body.py`, and a test) tries this besides the three lines that are tried today:

- It draws three triangles 2,000 times, by area and always the same ones, and lets 500 others judge the lines. A round body has skin on every side of its axis, a wing on two only, so the weaker of the two directions around the line counts.
- From the best three it fits with the narrow margin only (0.3%), with the middle line of each triangle instead of the nearest one.
- Each axis keeps its best cut, and the one with the most skin around it is taken. Before, the best share won, and a small pod can be shown as well as the body.
- The last fits start from the skin on the outline that was found.

| With the patch | Result |
| --- | --- |
| `test_assembly_round_body` | all 22 tests pass, and the new one, `test_a_wing_larger_than_the_body`, fails in 4 of its 12 cases without the patch |
| Solids that go into each other ([`into_each_other.py`](../UPD-216/into_each_other.py)), and that end flush ([`flush_at_rear.py`](../UPD-216/flush_at_rear.py)) | all right |
| Hollow tubes, plates, pods, fin rows ([`other_solids.py`](../UPD-216/other_solids.py)), flares and coating bands ([`sloped_bands.py`](../UPD-216/sloped_bands.py)), rockets of the usual kinds ([`rockets_found.py`](../UPD-216/rockets_found.py), 20), steps in the nose, an axis beside the origin | right, as before |
| Rockets drawn as one surface with fairings, strakes and wings ([`one_surface.py`](../UPD-216/one_surface.py), 32) | as `main`: 28 right, 4 off whose fairings cover more than half of the way around |
| Fine skins with evenly spread large fins ([`fine_skin_large_fins.py`](../UPD-216/fine_skin_large_fins.py), seed 8, 186,000 triangles) | 6 of 6 found, 2.7 CPU s each |
| Vehicles without a round body, but with small round pods ([`small_round_parts.py`](small_round_parts.py)) | one large round pod (a quarter of the skin) below an oval or square fuselage is newly taken as the round body. `main` does the same with a pod below a flying wing. The check box can be used then, and the tab's shape view outlines what GHOST solves |
| Time of the search, CPU | a cube of 1,200 triangles 2.0 -> 2.8 s, a flat plate of 120,000 triangles 3.8 -> 6.3 s, a ball 1.2 -> 0.4 s |

## Checked, the update by itself

| What | Result |
| --- | --- |
| The change, read completely, with its test and the guide | right |
| All tests on Windows: 113 test files, 14 checks of the running window; 3,617 random actions | passed, no error |
| `test_assembly_round_body` on Python 3.11 and 3.13 | 22 tests pass |
| Large, evenly spread fins on 186,000 triangles, seed 6 | `main` finds 0 of 5, the update 5 of 5 |
| The same with coarse tubes behind fine noses; rockets of the usual kinds | all found, none wrong |
| Hollow tubes, pods, layers and levels against GHOST's exact solution, on Windows | right, as before |
| Together with [UPD-269](../UPD-269/README.md), all tests on Windows: 113 test files, 14 checks of the running window; 4,300 random actions | passed, no error |

## Start

```
python cruise_missiles.py CHECKOUT SEED COUNT [SIDES=48] [WIDE=3,8] [PODS=0] [CHORD=.06,.16] [flat] [FINE=1] [SHAKEN=0] [curved] [aligned] [show] [ONLY=NUMBER,...]
python odd_fins.py CHECKOUT SEED COUNT [SIDES=48,300] [ROWS=60,5] [MOST=2.5] [show]
PYTHON=python ./all_sets.sh CHECKOUT OUT          (about 15 minutes)
python small_round_parts.py CHECKOUT
```
