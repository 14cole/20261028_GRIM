# Codex's full-wave solver beside GRIM's own

**State, 2027-01-02:** Codex finished on 2027-01-01 (`a1811dae` on `codex/full-wave-solver`, [handoff](https://github.com/14cole/20261028_GRIM/blob/a1811dae6320b2eb417298e8dfd7bee7c9331fcb/tools/FULL_WAVE/HANDOFF.md)). A new session reviewed both solvers ([brief](../../cross_review/full_wave_solvers.md), [report](../../cross_review/results/full_wave_solvers/README.md)) and recommends to keep GRIM's own. I repeated its main numbers on a long round body with an exact answer, and came to the same result. The owner decided the same day to keep GRIM's own, and the PO Solver session builds both updates: with four small cures GRIM's own solver is the more accurate one there, and with a compressed matrix, the idea of Codex's solver, it reaches 10 GHz, too ([page](../full_wave_long_bodies/README.md)). Codex's solver shares two of the four causes: three points in each triangle for pairs that lie apart, and flat triangles. Its option `near_tolerance=0.01` takes six points instead, in about twice the time. With that it confirms GRIM's corrected solution on a finned rocket at 6 GHz. The owner decides which one GRIM keeps.

What follows is from before that review. I had not run Codex's solver then. I recomputed the tables of its handoff from its saved fields and held GRIM's own **Full wave** against the same solutions by the same rule ([`handoff.py`](handoff.py)).

**In short:** Codex did what was asked. Its tables are right. On the four test vehicles it is more accurate than **Full wave**, and it goes on to 10 GHz on a PC with 32 GB, where **Full wave** ends at 4.5 to 6 GHz. But its large runs used triangles that are too coarse along the sharp edges. Against a separate solution they miss 24 to 46 of 1,448 looks at 3 and 6 GHz, nearly all of them weaker than -20 dBsm. At 10 GHz there is no separate solution yet.

## Four finned vehicles, 84 to 100 in long

724 directions in VV and HH each: bare metal at 1.5 and 3 GHz, two of them coated at 1.5 GHz. A look is missed if it is more than 3 dB off our finest solution, or if it should lie below -40 dBsm and doesn't.

| | Looks | **Full wave** in `main` | Codex, normal meshes | Codex, fine meshes |
| --- | --- | --- | --- | --- |
| Bare metal | 11,584 | 47 missed, 96.9% within 1 dB | 20 missed, 98.3% | 7 missed, 99.0% |
| Coated | 5,792 | 9 missed, 98.4% within 1 dB | 4 missed, 98.7% | 2 missed, 99.1% |
| Largest difference above -40 dBsm | | 12.6 dB | 6.9 dB | 3.8 dB |

- Where **Full wave** misses, Codex's fine meshes agree with our finest solution on 50 of 56 looks. So two solvers that were written separately confirm the solutions that we measure against.
- All misses of the fine meshes lie between -34 and -43 dBsm. Which side is right there is open.
- At 3 GHz both need about the same: **Full wave** 2 to 7 minutes and 3 to 7 GB, Codex's normal meshes 3 to 14 minutes and 3 to 8 GB, on different computers with four cores.
- **Full wave** with coatings was solved in quarters for this, with the same triangles and equations as in the tab.

## Large runs: one mirror plane, 724 directions

The vehicle with four canards with one tail fin removed ([`seven_fins.py`](seven_fins.py)). Times and memory are Codex's own, on Windows computers with four cores. The last column holds its two meshes against each other.

| | Time | Memory | Disk | Looks that the two meshes see differently |
| --- | --- | --- | --- | --- |
| 3 GHz, bare | 30 s | 0.5 GB | 0.7 GB | 8 of 1,448 |
| 6 GHz, bare | 4 min | 2.3 GB | 3.3 GB | 10 |
| 10 GHz, bare | 24 min | 8.3 GB | 11 GB | 22 |
| 3 GHz, coated all over | 75 s | 0.8 GB | 0.8 GB | 20 |
| 6 GHz, coated all over | 14 min | 5.2 GB | 4.4 GB | 25 |
| 10 GHz, coated all over | 2 h 27 min | 9.8 GB | 26 GB | 40 |
| 3 GHz, a real layer 2 mm thick, rocket with four equal fins | 12 min | 6.2 GB | 7.3 GB | 3 |

Two meshes that agree can still share an error. These have sides of 0.24 and 0.208 wavelengths without finer triangles at the edges, coarser than on the four vehicles.

## The large runs against a separate solution

I solved the same vehicle with GRIM's equations on triangles of my own ([`mirrored.py`](../accuracy_goal/mirrored.py)): at 3 GHz as finely as our references, coated at 3 GHz a little coarser, and at 6 GHz with triangles like those of **Full wave**. This is how Codex's finer mesh compares ([`one_mirror.py`](one_mirror.py), my fields in [`one_mirror/`](one_mirror)):

| | Missed, of 1,448 | Within 3 dB | Within 1 dB | Largest difference | Misses that show when its two meshes are compared |
| --- | --- | --- | --- | --- | --- |
| 3 GHz, bare | 46 | 97.0% | 80.3% | 17.1 dB | 6 |
| 6 GHz, bare | 31 | 98.1% | 86.3% | 13.6 dB | 5 |
| 3 GHz, coated all over | 24 | 98.4% | 87.4% | 9.3 dB | 7 |

![Level and difference over azimuth at 6 GHz](one_mirror/6_GHz.png)

The gray line is my solution: the code behind GRIM's **Full wave** check box with its own settings, run by a script that solves the two mirrored halves one at a time. It uses nothing of Codex's. It is a calculation, not a measurement.

- **Strong looks are right.** At -20 dBsm or more, every look is within 3 dB at 6 GHz and with the coating. At 3 GHz in bare metal 3 of 1,213 aren't, by up to 4.3 dB.
- **The cause is the mesh, not the equations.** When I make my own triangles as coarse, 0.208 wavelengths and nothing finer at the edges, I miss 48 looks at 3 GHz. 37 of them are Codex's misses, and that solution differs from Codex's on only 7 looks.
- **Finer triangles along the sharp edges cure it.** With one cut there I miss 5 looks instead of 48, for 16% more unknowns.
- **Codex's solver said so itself.** All twelve runs carry the warning "Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. Try fin_refine=true and compare a finer mesh". They used the setting `survey`, meant for a first look.
- **So the times above are those of a first look.** On the four vehicles Codex had finer edges and smaller triangles. What a run with finer edges takes at 6 and 10 GHz is open, and is now the first point of the [brief](../../cross_review/full_wave_solvers.md).
- My own solution at 6 GHz is not exact either. At 5 GHz, against finer ones, such triangles were more than 3 dB off on 1 of 1,444 looks above -40 dBsm on the vehicle with all four tail fins, and on 13 of 1,422 on the finned rocket.

## A published aircraft, calculated and measured by others

Codex also solved the metal aircraft of UT Austin's benchmark, 361 azimuths in VV and HH ([its page](https://github.com/14cole/20261028_GRIM/blob/a1811dae6320b2eb417298e8dfd7bee7c9331fcb/tools/FULL_WAVE/results/PRIME.md), its own numbers, not repeated). Looks more than 3 dB off the published calculation, counted down to 40 dB below the peak, with its normal mesh:

| | 2.58 GHz | 5.12 GHz | 7 GHz | 10.25 GHz |
| --- | --- | --- | --- | --- |
| Duct closed | 0 of 722 | 3 of 719 | 8 of 719 | 8 of 716 |
| Duct open | 0 of 722 | 1 of 721 | 7 of 720 | 18 of 718 |

- Against the measurements 1 to 11% of the looks are more than 3 dB off. For the published calculation it is 1 to 10%. With the open duct at 7 and 10.24 GHz Codex's solver has about twice as many as that.
- The model is 9 in long, so 10.25 GHz there is like 1 GHz on a vehicle 8 ft long.
- **Full wave** has not been run on it. That is now in the [brief](../../cross_review/full_wave_solvers.md).

## How they differ

Both solve the currents on the whole skin with nearly the same equations: the electric one plus a small share of the magnetic one on bare metal, and two currents on coated skin. Both make their own triangles from the drawn mesh and get all azimuths of a frequency from one solve.

| | **Full wave** | Codex's solver |
| --- | --- | --- |
| Where | a check box in the PO Solver tab, in `main` | a program of its own on a branch, run from a terminal or Python; it writes `.grim` files |
| The matrix | kept whole in memory | compressed, split by mirror planes and equal fins, partly on disk |
| Highest frequency with 32 GB, bare metal | 4.5 to 6 GHz | 10 GHz was the highest tried, with coarse triangles |
| Materials | bare metal, coatings as impedance tables | those, and uniform dielectric and magnetic layers and bodies; graded and directional ones as a trial |
| Shapes | closed solids that don't touch each other | also touching solids and open sheets |
| Size | 1,800 lines | 23,800 lines, and 233 MB of records on its branch |
| Needs | NumPy, SciPy, a compiled library | the same; I built its libraries again from their source, the same to the last byte |
| Checked | four finned vehicles, bare and coated, and 21 exact round bodies, reviewed | its own tests, not reviewed |

Neither solver has been compared with SENTRi or CST.

## GRIM's rocket, compared before the handoff

GRIM's assembly rocket drawn 100 in long, bare metal, 360 azimuths at elevation 0, VV and HH. Share of the looks above -40 dBsm within 3 dB (within 1 dB) of Codex's solution on its finest mesh ([`same_rocket.py`](same_rocket.py), [`compare.py`](compare.py)):

| Frequency | **Full wave** in `main` | Codex's solver, default | PO | PO, round body with GHOST |
| --- | --- | --- | --- | --- |
| 1.5 GHz | 100% (100%) | 100% (99.2%) | 45% | 47% |
| 3 GHz | 98.5% (93.3%) | 100% (97.2%) | 43% | 48% |
| 4 GHz | 99.0% (92.8%), run by Codex | 99.4% (95.0%) | 46% | 46% |
| 10 GHz | doesn't fit | only one solution, on a coarse mesh | 44%, against that one | 46%, against that one |

This rocket has four equal fins, and Codex's solver cuts the problem into parts of an eighth to a quarter with that: 57 to 115 s and 1.8 GB at 3 GHz, where **Full wave** took 368 s and 6.5 GB. [`finish_line.md`](finish_line.md) is the text that asked Codex for the handoff.
