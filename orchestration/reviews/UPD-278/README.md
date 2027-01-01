# UPD-278, PO Solver: Full wave makes finer triangles along sharp edges and at pointed tips

Commit `9809ffae`, one commit on top of `main` b443c78a. The owner said yes to it on 2026-12-31. The study behind it is [full_wave.md](../accuracy_goal/full_wave.md).

**Result so far: the accuracy is as claimed, but it goes back for two corrections.** One of GRIM's own tests fails on Windows, and round bodies drawn with 12 to 16 sides get four to five times the memory for nothing. The second mistake is mine: it stands in the trial that I had sent along.

## To be corrected

**1. A test fails on Windows** ([run](https://github.com/14cole/20261028_GRIM/actions/runs/53071801455)): `test_a_partly_coated_body_returns_what_ghost_says`, with the two coatings that meet, "1.0924 not less than 1.0". The solver isn't at fault. The test compares every look, and the one that fails (VV, 127.5 degrees) is 32 dB below the strongest. The mesh's corners decide it: moved by a trillionth of a meter, the largest miss is 0.91 to 1.25 dB on Linux too, over 1 dB in seven of eight tries, and 0.75 to 1.07 dB with `main` ([`scatter.py`](scatter.py)). Within 30 dB of the strongest look it is 0.47 to 0.59 dB in both. So the test should compare the strong looks only, as the one beside it does.

**2. Round bodies drawn with 12 to 16 sides.** Their long edges bend by 22.5 to 30 degrees. The cut starts at 22 degrees, so it runs along every one of them, and the size that GRIM tells first counts edges only from 30 degrees on. At 3 GHz, 360 looks:

| Body, sides | `main` | UPD-278, told | UPD-278, real | Cut from 40 degrees on, real |
|---|---|---|---|---|
| Finned rocket, 12 | 2.1 GB | 2.8 GB | 8.9 GB | 2.5 GB |
| 16 | 2.1 GB | 2.8 GB | 11.0 GB | 2.5 GB |
| 18 | 2.2 GB | 2.8 GB | 2.6 GB | 2.6 GB |
| 48 | 2.5 GB | 2.8 GB | 3.0 GB | 3.0 GB |
| Mid wings and tail fins, 12 | 3.6 GB | 7.1 GB | 16.0 GB | 5.0 GB |
| 16 | 4.3 GB | 7.0 GB | 19.2 GB | 5.9 GB |
| 18 | 4.4 GB | 7.1 GB | 6.0 GB | 5.9 GB |
| 48 | 5.0 GB | 7.1 GB | 6.8 GB | 6.8 GB |

Such bends need no cut. A trial that cuts only from 40 degrees on is as accurate:

| Tube with flat ends, 0.2 x 0.6 m, looks down to -60 dBsm | `main` | UPD-278 | Cut from 40 degrees on |
|---|---|---|---|
| 16 sides, 1.5 GHz: unknowns | 3,384 | 10,076 | 4,460 |
| within 1 dB, most | 98.3%, 8.3 dB | 99.7%, 2.2 dB | 99.9%, 1.3 dB |
| 16 sides, 3 GHz: unknowns | 11,322 | 24,048 | 13,428 |
| within 1 dB, most | 99.7%, 4.0 dB | 99.9%, 1.5 dB | 99.9%, 1.8 dB |
| 12 sides, 1.5 GHz: unknowns | 3,438 | 9,104 | 4,712 |
| within 1 dB, most | 98.3%, 4.7 dB | 100%, 0.4 dB | 100%, 0.4 dB |
| 12 sides, 3 GHz: unknowns | 8,844 | 19,848 | 11,364 |
| within 1 dB, most | 99.5%, 2.5 dB | 100%, 0.4 dB | 100%, 0.6 dB |

The references have sides of 0.08 wavelengths and the cut of UPD-278: 13,480 to 43,456 unknowns. Against GHOST's exact solution:

- Tubes that narrow with a bend of 25, 35 or 50 degrees, 1.5 and 3 GHz ([`bends.py`](bends.py)): every level within 0.25 dB with `main`, 0.07 dB with UPD-278, 0.19 dB with the trial.
- A disk whose rounded rim is drawn in six steps of 30 degrees, 1.5 to 5 GHz: at most 2.64 dB off with `main`, 2.03 dB with UPD-278 (8,094 unknowns at 5 GHz), 2.05 dB with the trial (5,502).

**3. Two sentences in the guide.** "The looks that were further off are all weaker than -26 dBsm": on the finned rocket at 3 GHz two of -22.8 dBsm were 3.1 and 4.4 dB off in my run. "At most 0.2 dB off" near the nose: I find up to 0.28 dB.

## Checked

Looks above -40 dBsm against the [finer references](../accuracy_goal/references), my own runs ([`against_references.py`](against_references.py)):

| Vehicle | 1.5 GHz, within 3 dB | within 1 dB | 3 GHz, within 3 dB | within 1 dB |
|---|---|---|---|---|
| Four canards | 98.1 → 99.8% | 88.5 → 98.7% | 96.0 → 99.8% | 77.5 → 97.3% |
| Mid wings and tail fins | 97.0 → 99.8% | 78.7 → 97.0% | 95.0 → 99.2% | 72.1 → 92.2% |
| Straight wings and a tail | 97.9 → 99.9% | 83.8 → 98.7% | 94.7 → 99.7% | 69.9 → 96.2% |
| Finned rocket | 100 → 100% | 96.7 → 99.8% | 96.4 → 98.2% | 81.9 → 90.6% |

Together 52 of 11,539 looks are 3 dB or more off (359 with `main`), by up to 9.6 dB (29.5 dB with `main`), and 96.3% are within 1 dB (81.1%).

- 14 round bodies with exact solutions: all but the ball, which stays the same, are closer than with `main`. The largest miss goes from 23.0 to 5.7 dB for a cone, from 10.1 to 6.5 for a can with a groove, from 15.8 to 8.8 for a lens with a knife edge.
- The triangles are the same as in my trial when both start from the same even ones, on 46 bodies.
- The new tests fail on the old code and pass with Python 3.11 and 3.13.
- Windows, apart from the test above: all other tests, the 14 probes, random use with 7,548 actions, the scripts of UPD-274, 276 and 277.
- Two of my own scripts ended on Windows with an access violation after printing right results. `main` and the version before it do the same ([`ends_on_windows.py`](ends_on_windows.py)): the script ends itself while the tab still tries looks in the background. GRIM itself ended cleanly in 48 of 48 runs in which its window was closed meanwhile, `main` and UPD-278 ([`closed_while_tried.py`](closed_while_tried.py)).
