# UPD-271, PO Solver: "Solve the round body with GHOST" finds the body beside a large wing or uneven fins

PO Solver session, commit `bc03249e`, [submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8240890742). Reviewed on 2026-12-31.

**Result: right.** A missile or an airplane-like vehicle with one straight wing, or a rocket with one to three large fins, no longer has a grayed-out check box because its wing is drawn in a few large triangles. In 530 random meshes of such vehicles the update finds the round body of 529. `main` finds it in 146 of the 384 that it was run on. Neither ever takes a wrong one.

**What the check box can't do stays the same:** it solves the round body, not the wings and fins. Where these return the most, the result is no better than PO alone.

## What the update does

It is [my patch](../UPD-268/axis_of_three.diff) from the review of [UPD-268](../UPD-268/README.md): three triangles of one tube or cone tell its axis. Three are drawn 2,000 times, always the same ones, 500 others judge, and of all axes the one with the most skin around it is taken. The session left out one start direction, which it had added in UPD-268 and which is no longer needed. I read the difference completely: nothing else has changed in the program.

## Found

[`cruise_missiles.py`](../UPD-268/cruise_missiles.py) and [`odd_fins.py`](../UPD-268/odd_fins.py), as in the earlier review: any size and direction in space, wings and fins in a few large triangles.

| Vehicles whose round body is found | Of | `main` | UPD-271 |
| --- | --- | --- | --- |
| Missiles, wing of 3 to 8 radii each side, as they lie along the mesh (seed 1) | 20 | 3 | **20** |
| the same turned in space (seed 1) | 20 | 3 | **20** |
| with irregular triangles (seed 4) | 20 | 5 | **20** |
| with a body that has no straight part (seed 5) | 20 | 1 | **20** |
| with 12 sides only (seed 6) | 20 | 6 | **20** |
| with one to three round or square pods (seed 7) | 30 | 3 | **30** |
| with pods and wings of 1.5 to 4 radii (seed 2) | 20 | 7 | **20** |
| with a flat plate 0.4 to 0.8 body lengths deep as the wing (seed 8) | 20 | 0 | **20** |
| the same with one or two pods (seed 9) | 20 | 0 | 19 |
| whose wings and fins are cut into 12 or 16 times smaller triangles (seeds 10 and 11) | 24 | 24 | **24** |
| New missiles, two pods (seed 3), and a body with 300 sides (seed 12) | 46 | not run | **46** |
| Rockets with fins of up to 2.5 radii (seeds 1 and 2), 48 sides | 70 | 47 | **70** |
| the same with 300 sides, about 125,000 triangles | 70 | 44 | **70** |
| Rockets with fins of up to 7 radii (seed 3) | 30 | 3 | **30** |
| New rockets (seed 4 in two meshes), and with fins of up to 5 radii (seed 5 in two meshes) | 100 | not run | **100** |

The one that is left has a square-edged plate of 0.7 body lengths as its wing and two pods. GRIM refuses it with a text that says why.

## Bodies that `main` finds already

[`same_body.py`](same_body.py) runs a script of the earlier reviews on two versions and compares every outline and axis.

| | Meshes found by both | Same to the last bit | Largest difference, in body lengths |
| --- | --- | --- | --- |
| Rockets of the usual kinds, small fins, fins on fine skins | 82 | 80 | 2e-14 |
| Rockets drawn as one surface with fairings, strakes and wings; missiles with finely meshed wings | 42 | 42 | 0 |
| Solids that go into each other, end flush, or are slightly wider than the tube | 276 | 276 | 0 |
| Random solids, steps, hollow tubes, plates, pods, an axis beside the origin | 133 | 133 | 0 |

No mesh is found by only one of the two. One case is new: a large round pod below an oval or square fuselage is now taken as the round body, as I wrote for the patch. The tab's shape view outlines what GHOST solves.

## Levels

[`levels.py`](levels.py) checks the whole way of the check box on eight random missiles, 0.6 GHz, elevations 0 and 20: what it changes on the missile has to be what it changes on the bare body without wings. The largest difference within 30 dB of the peak is 0.076 dB. The check box itself moves these levels by 0.6 to 1.9 dB (median), at most by 26.8 dB.

## Checked

| What | Result |
| --- | --- |
| The change, read completely, with its test and the guide | right |
| All tests on Windows: 113 test files, 14 checks of the running window; 2,194 random actions | passed, no error |
| Round bodies and vehicles again on Windows, levels against GHOST's exact solution | as here; ±0.0 dB with GHOST |
| Together with [UPD-272](../UPD-272/README.md): all tests on Windows (4,540 random actions) and on Linux (127 of 127 files, 4,662 random actions) | passed, no error |
| `test_assembly_round_body` on Python 3.13 | 24 tests pass |
| Odd inputs (a cube, a ball, plates, an empty part) | the same answers |
| Time of the search | a cube of 1,200 triangles 2.0 -> 3.4 s, a flat plate of 120,000 triangles 4.0 -> 6.8 s, a ball 1.5 -> 0.4 s, all beside other runs |

## Start

```
python same_body.py CHECKOUT OUT.pkl SCRIPT [ARGS ...]     SCRIPT relative to orchestration/reviews
python same_body.py compare OLD.pkl NEW.pkl
python levels.py CHECKOUT SEED COUNT [GHZ=1] [EL=0,20]     (some minutes)
```
