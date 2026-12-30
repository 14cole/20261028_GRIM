# UPD-268, PO Solver: "Solve the round body with GHOST" finds the body in fine meshes with large fins

PO Solver session, commit `ad391896`, [submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8236436887). Reviewed on 2026-12-30. In review.

**Result so far: right for the vehicles it is meant for, those with evenly spread fins. For others it is hardly better than `main`: of 70 rockets with uneven fins or one straight wing, the fine mesh of 10 is newly found, and that of 9 no longer.** Neither version ever takes a wrong body: "none" only means that the check box can't be used, and PO alone stays. The cause lies deeper and is in `main` too. With [another start for the search](axis_of_three.diff), about 30 lines, all 70 are found, in the coarse and in the fine mesh.

## What the update does

The search for the axis looks at 20,000 triangles at most. In a finer mesh `main` takes every third, tenth or so. Of the twelve large triangles of a fin it then takes one or two, and counts them for many times their area, or none. The update takes all large triangles with their own area. It also tries the direction that most of the skin faces square to.

## Fins that are not spread evenly

[`odd_fins.py`](odd_fins.py): rockets 1 to 4 m long with one to four fins or one straight wing, at 0, 90 and 180 degrees, all on one side or anywhere, up to 2.5 radii high, in any direction in space. Seeds 1 (40 rockets) and 2 (30). Each is meshed with 48 sides (about 2,500 triangles) and with 300 sides (about 125,000).

| Rockets whose round body is found, of 70 | Coarse mesh | Fine mesh | A wrong body |
| --- | --- | --- | --- |
| `main` | 46 | 43 | never |
| UPD-268 | 47 | 44 | never |
| UPD-268 with [`axis_of_three.diff`](axis_of_three.diff) | **70** | **70** | never |

In `main` luck decides in a fine mesh, by which triangles are taken. With the update the fine mesh mostly reads like the coarse one, and so it misses what the coarse one misses.

**Why they are missed:** the axis is a line that is fitted to the normals of all of the skin, at first with a wide margin of 10% of the length. Large fins pull it away. In rocket 8, a straight wing with 18% of the skin, the fit ends 8 degrees off even if it starts on the right axis.

**The remedy:** three triangles of the same tube or cone already tell its axis, since their normals make one angle with it and meet it. The patch draws three triangles 200 times, by area and always the same ones, keeps the three lines that most of the skin's normals meet, and fits them with the narrow margins only (1, 0.3, 0.3%). The last fit, once the body is found, gets these margins as well. The lines that are tried today are tried as before.

| With the patch | Result |
| --- | --- |
| `test_assembly_round_body` | 22 tests pass |
| Solids that go into each other ([`into_each_other.py`](../UPD-216/into_each_other.py)), and that end flush ([`flush_at_rear.py`](../UPD-216/flush_at_rear.py)) | all right |
| Hollow tubes, plates, pods, fin rows ([`other_solids.py`](../UPD-216/other_solids.py)), flares and coating bands ([`sloped_bands.py`](../UPD-216/sloped_bands.py), 31 rockets), rockets of the usual kinds ([`rockets_found.py`](../UPD-216/rockets_found.py), seed 5), steps in the nose, an axis beside the origin | right, as before |
| Rockets drawn as one surface with fairings, strakes and wings ([`one_surface.py`](../UPD-216/one_surface.py), seed 4) | 15 of 16 right, one off whose fairings cover more than 75% of the way around; `main` the same |
| Fine skins with evenly spread large fins ([`fine_skin_large_fins.py`](../UPD-216/fine_skin_large_fins.py), seed 8, 186,000 triangles) | 6 of 6 found |
| Vehicles without a round body, but with small round pods ([`small_round_parts.py`](small_round_parts.py)) | no pod is newly taken for the body. A flying wing with one round pod gives the pod in `main` too; the tab's shape view outlines what GHOST solves |
| Time of the search ([`search_time.py`](../UPD-216/search_time.py)) | 21,000 triangles 1.3 / 2.1 / 1.3 s, with the update alone 1.2 / 2.0 / 1.2 s; 811,000 triangles 10 to 15 s |

## Checked, the update by itself

| What | Result |
| --- | --- |
| The change, read completely, with its test and the guide | right |
| All tests on Windows: 113 test files, 14 checks of the running window; 3,617 random actions | passed, no error |
| `test_assembly_round_body` on Python 3.11 and 3.13 | 22 tests pass |
| Large, evenly spread fins on 186,000 triangles, seed 6 | `main` finds 0 of 5, the update 5 of 5 |
| The same with coarse tubes behind fine noses; rockets of the usual kinds | all found, none wrong |
| Hollow tubes, pods, layers and levels against GHOST's exact solution, on Windows | right, as before |

## Start

```
python odd_fins.py CHECKOUT SEED COUNT [SIDES=48,300] [ROWS=60,5] [MOST=2.5] [show]
python small_round_parts.py CHECKOUT
```
