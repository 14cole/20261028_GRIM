# A first look at Codex's full-wave solver

2027-01-01. The owner asked whether GRIM's full-wave solver has advantages over others, and whether the second one, by Codex, is worth its time. This page holds what I compared for the answer. It is no review: a new session does that once `HANDOFF.md` is there ([brief](../../cross_review/full_wave_solvers.md)).

I didn't run Codex's solver. I took the fields that it has archived on its branch `codex/full-wave-solver` (at `c163fc6f0`, 476 commits after its start) and solved the same body with GRIM's own **Full wave** in `main` (`7ddeb487`).

## The same rocket by both

GRIM's assembly rocket drawn 100 in long, bare metal, 360 azimuths at elevation 0, VV and HH. Share of the looks above -40 dBsm within 3 dB (within 1 dB) of Codex's solution on its finest mesh:

| Frequency | **Full wave** in `main` | Codex's solver, default | PO | PO, round body with GHOST |
| --- | --- | --- | --- | --- |
| 1.5 GHz | 100% (100%) | 100% (99.2%) | 45% | 47% |
| 3 GHz | 98.5% (93.3%) | 100% (97.2%) | 43% | 48% |
| 4 GHz | 99.0% (92.8%), run by Codex | 99.4% (95.0%) | 46% | 46% |
| 10 GHz | doesn't fit | only one solution, on a coarse mesh | 44%, against that one | 46%, against that one |

- So two solvers that were written separately confirm each other on this body. Codex had GRIM's results beside it while it chose its settings, and its finest mesh is its own, not an exact answer.
- The largest difference of **Full wave** is 6.1 dB at 3 GHz, on a look of -38 dBsm.
- At 10 GHz PO had the drawn mesh, which is good to 4.4 GHz at this size.

## Time and memory on that rocket

| Run | **Full wave** | Codex's solver, default |
| --- | --- | --- |
| Bare, 1.5 GHz | 57 s, 1.8 GB | 10 to 23 s, 0.7 GB |
| Bare, 3 GHz | 368 s, 6.5 GB | 57 to 115 s, 1.8 GB |
| Coated all over (100+15j ohm), 1.5 GHz | 739 s, 6.0 GB, run by Codex beside other work | 15 to 32 s, 0.6 to 1.1 GB |
| Bare, 10 GHz | doesn't fit | 55 to 60 minutes, 7.6 GB and 18 to 28 GB of disk, coarse mesh |
| Coated, 10 GHz | doesn't fit | 2.9 hours, 11.6 GB and 24 GB of disk, coarse mesh |

Codex's figures are its own, from another computer with four cores. **Full wave** in bare metal is my run on four cores here.

## How they differ

Both solve the currents on the whole skin with nearly the same equations: the electric one plus a small share of the magnetic one on bare metal (0.01 in GRIM, 0.03 in Codex's), and two currents on coated skin. Both make their own triangles from the drawn mesh and get all azimuths of a frequency from one solve.

| | **Full wave** | Codex's solver |
| --- | --- | --- |
| Where | a check box in the PO Solver tab, in `main` | a program of its own on a branch, run from a terminal or Python; it writes `.grim` files |
| The matrix | kept whole in memory | compressed, split by mirror planes and equal fins, partly on disk if asked |
| Unknowns on the rocket, 3 GHz | 27,060 | 44,748 |
| Materials | bare metal, coatings as impedance tables | those, and uniform dielectric and magnetic layers and bodies; graded and directional ones as a trial |
| Shapes | closed solids that don't touch each other | also touching solids and open sheets, both "mixed" in its own list |
| Checked | four finned vehicles, bare and coated, and 21 exact round bodies, reviewed | its own tests, not reviewed |

## What is still open

- **The rocket has four equal fins.** Codex's solver cuts the problem into parts of an eighth to a quarter with that. I found no run on a large body where only the left and right halves match. The largest of that kind is a model aircraft 9 in long at 10.25 GHz, 8 wavelengths. A vehicle 100 in long has 25 wavelengths at 3 GHz and 85 at 10 GHz.
- **10 GHz with a normal mesh.** For the coated rocket its own plan asks for 27 GB of memory and 72 GB of disk, and for more than 9 hours.
- **Real dielectric layers on a finned body** have been solved at 1.5 GHz only, without anything to compare with.
- **Size of the code:** 23,500 lines, GRIM's **Full wave** has 1,800.
- **No handoff yet.** [`finish_line.md`](finish_line.md) is a text for the Codex session that asks for the open points above and then for `HANDOFF.md`. The owner decides whether to send it.
- Neither solver has been compared with SENTRi or CST.

## Scripts

[`same_rocket.py`](same_rocket.py) solves the rocket by the PO Solver tab's own path, [`compare.py`](compare.py) holds the fields beside Codex's.
