# UPD-281, PO Solver: "Solve the round body with GHOST" without false edges on the round skin

It comes under the owner's go-ahead for confirmed faults. The fault, its cause and my trial of the remedy stand on the page [false creases](../false_creases/README.md). The first commit, `9d50044c` on `main` at `7ddeb487`, does what it should, but it also takes real edges away where the triangles beside them are small. So it went back once. The second commit, `34b804e7`, corrects that.

**State: in `main` since 2027-01-01** (`d897b763`). On a plain round body drawn in irregular triangles, **Solve the round body with GHOST** now brings 99% or more of the looks above -40 dBsm within 3 dB of the exact solution up to 4 GHz with the mesh row of that frequency, before 94 to 98%.

## What it does

Meshers such as Cubit and gmsh lay irregular triangles. Some of their sides take the whole turn of the round skin, and PO took many of those for sharp edges that the body doesn't have. With the check box **Solve the round body with GHOST** they stayed in the result. Now an edge between two triangles of the round skin counts only if it runs around the axis, as a rim or a step does, or if a coating ends there. PO by itself, **Full wave**, the window and every file format stay as they are.

## The first commit, as checked

- **Read completely.** The rule is the one of my trial.
- **The guide's numbers**, repeated on a plain round body 96 in long and 8 in wide, bare, against GHOST's exact solution of the true shape. Looks above -40 dBsm within 3 dB (within 1 dB), for two ways of laying triangles, Delaunay / MeshAdapt, are the same to the last digit:

| Frequency | Mesh by the row for | Before | With it |
|---|---|---|---|
| 1 GHz | 1 GHz | 93.9 (73.4) / 94.0 (73.5)% | 99.7 (97.6) / 99.9 (97.4)% |
| 2 GHz | 2 GHz | 96.2 (74.9) / 96.5 (80.8)% | 99.3 (95.7) / 99.7 (96.4)% |
| 3 GHz | 3 GHz | 98.0 (78.2) / 95.4 (74.1)% | 99.3 (90.9) / 99.3 (94.0)% |
| 4 GHz | 4 GHz | 97.2 (73.4)% / not repeated | 99.4 (89.0) / 99.0 (88.5)% |
| 6 GHz | 10 GHz | 96.8 (82.2)% / not repeated | 99.4 (92.6) / 99.5 (92.5)% |
| 10 GHz | 18 GHz | not repeated | 99.8 (93.6) / 99.7 (93.6)% |

- **Bodies that are round only in part**, 96 in long, by the row for 1 GHz, 181 azimuths at elevations 0 and 20, against GRIM's own **Full wave** at 1 GHz ([`not_round.py`](not_round.py)):

| Body | Before | With it |
|---|---|---|
| A flat 3 in wide milled into the tube | 97.1 (83.4)% | 99.2 (93.2)% |
| A recess 0.05 in deep that follows the skin | 96.7 (84.7)% | 99.2 (95.0)% |
| Rear end cut at 45 degrees | 75.8 (45.3)% | 75.3 (46.0)% |
| Nose cut to a chisel | 62.3 (30.5)% | 63.3 (33.5)% |

- **One mesh for all frequencies.** The mesh by the row for 10 GHz, Delaunay, solved at lower frequencies, the same body. Looks above -40 dBsm within 3 dB (within 1 dB), largest miss. Measured with the closer limit below, which takes the same edges out there:

| Frequency | Before | With it |
|---|---|---|
| 1 GHz | 99.6 (94.3)%, 6.7 dB | 100 (100)%, 0.8 dB |
| 3 GHz | 97.2 (84.5)%, 9.4 dB | 100 (97.1)%, 2.8 dB |

- **With a flare or a step of 0.3 in** the gain is smaller than on a plain round body. Meshes by the next finer row, as the guide asks for from 6 GHz on, Delaunay / MeshAdapt, against GHOST's exact solution:

| Body | Frequency | Before | With the closer limit |
|---|---|---|---|
| Flare | 6 GHz | 97.3 (77.8) / 97.4 (76.8)% | 98.6 (85.6) / 99.0 (86.9)% |
| Step | 6 GHz | 98.3 (81.8) / 98.3 (85.7)% | 98.5 (86.8) / 99.0 (88.9)% |
| Flare | 10 GHz | 95.6 (78.3) / 96.6 (79.1)% | 96.3 (83.8) / 97.3 (87.2)% |
| Step | 10 GHz | not run | 96.2 (80.5) / 95.5 (77.7)% |

- **Tests:** on Windows 115 of 115 test files, 14 of 14 checks of the running window, 3,904 random actions without an error. Nine of 12 deliberate faults are noticed by its three new tests; the other three only move a limit ([`mutants.py`](mutants.py)).
- **Cost:** 3 ms on a mesh of 24,034 triangles.

## Why it went back

A triangle counted as round skin if it lay within 1/1000 of the body's length of it, a little more for coarse meshes, and leaned from it by less than 60 degrees. That limit came from me. Beside a real edge, small triangles fulfill both. A tube 8 in wide and 96 in long with a flat milled into it over 30 in has two long edges, 60 in together ([`real_edges.py`](real_edges.py)):

| Flat | Mesh | The commit keeps | The closer limit keeps |
|---|---|---|---|
| 5 in wide, edges turn by 40 degrees | Rows for 3 and 10 GHz | 60 in | 60 in |
| The same | Row for 18 GHz | 48.3 in | 60 in |
| The same | Row for 10 GHz, but 0.15 in along the edges | 2.4 in | 60 in |
| The same | Row for 3 GHz, but 0.15 in along the edges | 1.6 in | 60 in |
| 3 in wide, edges turn by 22 degrees | Row for 10 GHz, but 0.15 in along the edges | 0.2 of 73 in of pieces that PO takes there | 73 in |

So a finer mesh made the result worse. How much, on bodies by the row for 3 GHz with 0.15 in along the flat's edges, 181 azimuths at elevations 0, 30 and 60, looks above -40 dBsm within 3 dB (within 1 dB) of GRIM's own **Full wave** ([`versions.py`](versions.py)):

| Flat | Frequency | `main` | The commit | Closer limit |
|---|---|---|---|---|
| 5 in wide | 3 GHz | 93.5 (66.4)% | 93.4 (65.3)% | 93.6 (66.3)% |
| 3 in wide | 3 GHz | 98.2 (80.9)% | 98.2 (79.9)% | 98.3 (81.6)% |
| 5 in wide | 1 GHz | 94.9 (66.3)% | 94.1 (68.7)% | 94.9 (66.4)% |
| 3 in wide | 1 GHz | 97.3 (83.3)% | 97.5 (83.1)% | 97.5 (83.1)% |

Single looks moved by up to 3.3, 4.5, 13.2 and 0.6 dB. Where the commit and the closer limit differ by more than 0.5 dB, the closer limit is nearer to **Full wave** in 283 of 472 looks: 94 of 137, 47 of 70 and 142 of 265. In the last run the two are the same: both take out the same three pieces of edge there.

**The closer limit** ([`closer_limit.diff`](closer_limit.diff), against the commit, with a test): a triangle of the skin itself leans from it by less than the skin turns from corner to corner of that triangle. So it may lean by that and 5 degrees more, and by 60 degrees at most. On 58 meshes of eight round bodies and four finned vehicles it takes out exactly the same false edges as the commit, to the last piece ([`limits.py`](limits.py)). CAD exports of the four vehicles have none, at 1, 3 and 10 GHz. Its test notices the commit's 60 degrees, 30 degrees more than the skin turns, 10 degrees less, and the corners themselves in place of points just inside them.

**Low covers** beveled by 45 degrees, 60 in long, by the row for 1 GHz, against **Full wave** at 1 GHz, 361 azimuths at elevations 0 and 20 ([`cover.py`](cover.py)):

| Cover | `main` | The commit | Closer limit |
|---|---|---|---|
| 0.09 in high, 0.5 in wide on top | 95.8 (78.9)% | 99.7 (97.4)% | 99.7 (97.4)% |
| 0.09 in high, 2 in wide | 93.4 (75.8)% | 99.7 (95.6)% | 98.8 (90.5)% |
| 0.15 in high, 2 in wide | 93.0 (70.6)% | 98.1 (89.0)% | 98.1 (89.0)% |
| 0.3 in high, 2 in wide | 91.7 (65.7)% | 97.8 (82.7)% | 97.8 (82.7)% |

Where the commit takes the edges of such a low cover away, it comes a little closer still, because PO makes the edges of so low a step too strong. That is a limit of PO and holds without the check box, too.

In the mesh by the row for 10 GHz the first commit kept nothing of the 120 in of long edges of the lowest, narrow cover, the closer limit all of it. The guide's first sentence on that, "no look by more than 0.9 dB at 10 GHz", didn't hold there either, and the second commit takes it out.

## The second commit, `34b804e7`

It takes the closer limit, written its own way. Only the rule in `round_body.py`, its tests and the paragraph on it in `PO_SOLVER_METHOD.md` changed.

- **The same edges as with my trial**, to the last piece, on 49 meshes: seven round bodies, the plain one, the four finned vehicles, five tubes with a flat, and four bodies that are round only in part ([`same_as_trial.py`](same_as_trial.py)). So all numbers above that were measured with the closer limit hold for it.
- **Real flats** of 2 to 4 in drawn in even rows: all edges kept ([`real_flats.py`](../false_creases/real_flats.py)).
- **Nothing else changes:** GRIM's example rocket and a box give the same files as `main`, to the last bit, in nine kinds of run, two of them with the check box, and in three with **Full wave** ([`same_files.py`](../UPD-274/same_files.py)).
- **The guide's new sentences** are right: the cover 0.5 in wide and 0.09 in high goes from 95.8 to 99.7% at 1 GHz, and by the row for 10 GHz it keeps its edges.
- **Its four new tests** notice 14 of 18 deliberate faults, among them the first commit's 60 degrees, a rule without the largest angle and one without the turn of the skin. The other four only move a limit: the depth at the middle of a triangle, one corner on the outline being enough, ten times the allowance for flat sides, and 25 degrees as the largest angle ([`mutants.py`](mutants.py)).
- **Windows** ([run 53207176063](https://github.com/14cole/20261028_GRIM/actions/runs/53207176063)): 115 of 115 test files, 14 of 14 checks of the running window, 2,665 random actions without an error.
- **Linux:** all 129 files of the complete run (115 test files and 14 checks of the running window), and the 28 tests of the round body on Python 3.13, too.
- **Near the nose**, average difference from GHOST's exact solution from 0 to 3 degrees off it, VV / HH in dB, over three irregular meshes each ([`irregular_rims.py`](../PO_rim/irregular_rims.py)):

| Body | Frequency | Before | With it |
|---|---|---|---|
| Ogive nose and tube | 1 GHz | 0.0 / 0.0 | 0.0 / 0.0 |
| Ogive nose and tube | 3 GHz | +0.3 / 0.0 | +0.2 / +0.1 |
| Cone and tube | 1 GHz | 0.0 / 0.0 | 0.0 / 0.0 |
| Cone and tube | 3 GHz | +0.6 / -0.8 | -0.2 / -0.2 |

- **Random use** of the running window on Linux: 5,967 actions, no error.
- **Every earlier PO check with a round body or several solids:** 26 of 26 as in `main`.

## Still further off

- **By their own rows of the mesh table** 6 GHz reaches 97.5 to 98.8% and 10 GHz 97.7 to 98.2%. The next finer row (10 GHz for 6, 18 GHz for 10) brings 99.4 to 99.8%.
- **A flare or a step in the body**, by the next finer row: 98.5 to 99.0% at 6 GHz and 95.5 to 97.3% at 10 GHz.
- **Vehicles with fins hardly change.** What is left there comes from the fins.
- **A slender straight cone** keeps 41 false pieces of edge at 1 GHz, because GRIM's outline ends 0.6 in below its tip. 99.9% of its looks are within 3 dB all the same.
