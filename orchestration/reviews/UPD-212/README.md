# UPD-212, PO Solver: a rounding much smaller than the wavelength is an edge, however finely it is meshed

Commits d2af2cfddf199c9e3411aa602d893f4def57526d, 031fcb989c0b60911967261cbdea7dd774576249 (low steps, creases) and eb3249f0dc9aa67e6cae35c5605a14781d695b95 (memory). The last two stand on top of [UPD-216](../UPD-216/README.md), so both updates go into `main` together. Measured with all their commits on `main` 9afda8b1 (tree 95413fdbc98e5830a1625efeb3c0935fd1d5093c). [The finding](../PO_thin_edges/README.md); the user approved the build.

GRIM found an edge only where two triangles bend by more than 30 degrees. A round fin front or a small fillet in 6 or more steps was missed. Now every bend of a rounding with a radius of up to 0.3 wavelengths gets its share of one edge that joins the skin on both sides, and that fades out up to 0.5 wavelengths. A step, rib or gap much lower than the wavelength is no edge, whether it is drawn sharp or rounded.

**What it was built for**

| Check | before | with UPD-212 |
| --- | --- | --- |
| [Long fins](../PO_thin_edges/thin_edges.py) 0.25, 0.5 and 1 in thick, round front in 3 to 24 facets, 1.5 to 10 GHz, HH, less GHOST's 2-D solver | 3 to 15 dB too low from 6 facets on where the radius is below 0.11 wavelengths | within 0.8 dB, 100% of looks within 3 dB |
| The same, VV | 63% of looks within 3 dB with fine meshes, 55% with coarse ones | no better: 57% and 61% |
| [Airfoils](../PO_thin_edges/thin_edges.py), HH | | within 1.0 dB, 100%, but for 8 points a side at 10 GHz (4 dB too low) |
| [Whole fins and swept wings](../PO_thin_edges/shapes.py), 3, 6 and 12 steps against 24, at 1.5, 3 and 6 GHz | up to 11.5 dB apart | within 0.4 dB, uneven triangles too |
| [Blocks with rounded edges](rounded_block.py) in 2 to 12 steps, against sharp blocks, 1.5 to 10 GHz | HH 17 to 100% of looks within 3 dB, VV 35 to 100% | HH 93 to 100%, VV 93 to 100%; the small block at 1.5 GHz 71 to 79% in VV |
| [Fillet on the rear rim](../PO_thin_edges/joined_edges.py), 1/16 to 1/4 in, 0 to 3 degrees off the nose, PO alone, less GHOST | about 30 dB too low | 0 to 3 dB too low |

**The two faults of the first version** (found by the [independent review](../../cross_review/results/fourth_round/po_solver.md), repeated by me) are gone:

1. *A low step, rib or gap read as a full edge.* [Rocket 48 in long with one step, gap or step back](../../cross_review/results/fourth_round/scripts/po/low_steps.py), PO without bounces less GHOST, average from 0 to 10 degrees off the nose and share of looks within 3 dB. Sharp and rounded corners now give the same level:

   | 1/16 in high | `main`, sharp corners: HH, VV | `main`, rounded: HH, VV | with UPD-212, both: HH, VV |
   | --- | --- | --- | --- |
   | Step, 1.5 GHz | +4.6 (17%), +4.0 (33%) | +0.8 (83%), -0.6 (83%) | +0.8 (83%), -0.6 (83%) |
   | Gap, 1.5 GHz | -5.1 (33%), -4.2 (50%) | -1.1 (100%), -1.1 (83%) | -1.1 (100%), -1.1 (83%) |
   | Step back, 1.5 GHz | -12.4 (17%), -10.8 (17%) | -6.4 (33%), -5.3 (50%) | -3.2 (33%), -2.1 (50%) |
   | Step, 6 GHz | +7.1 (33%), -2.7 (50%) | +3.6 (67%), -1.9 (50%) | +3.6 (67%), -1.9 (50%) |
   | Gap, 6 GHz | +5.3 (17%), +1.1 (50%) | +1.7 (67%), -0.7 (67%) | +1.4 to 1.7 (67%), -0.7 (67%) |

2. *Creases at the ends of a rounding counted twice in a finer mesh.* [In 24 meshes of fins](../../cross_review/results/fourth_round/scripts/po/s4.py) none counts by itself any more, and three meshes of the finned rocket agree within 0.0 dB ([script](../../cross_review/results/fourth_round/scripts/po/f2_fans.py)). Ribs and doublers read as in `main`.

[116 random rockets](../../cross_review/results/fourth_round/scripts/po/random_steps.py) with one to four steps, gaps and rings of 0.01 to 0.25 wavelengths, sharp or rounded, 1 to 4 GHz (seeds 2 to 6), average distance from GHOST and share of looks within 3 dB:

| Off the nose | `main`: HH, VV | with UPD-212: HH, VV |
| --- | --- | --- |
| 0 to 10 | 9.0 dB (22%), 8.7 dB (26%) | 8.2 dB (21%), 8.1 dB (24%) |
| 10 to 30 | 6.7 (32%), 8.0 (18%) | 5.7 (36%), 6.7 (26%) |
| 30 to 150 | 3.1 (66%), 3.3 (62%) | 2.7 (70%), 3.1 (68%) |
| 150 to 180 | 1.9 (81%), 3.4 (60%) | 1.4 (86%), 3.2 (60%) |

So it helps a little everywhere, and most with a single step near the nose (HH 11.3 to 6.9 dB). PO alone stays far off near the nose of such bodies. "Solve the round body with GHOST" takes the steps of a round body exactly.

**Does anything else change?** [Same bodies in both versions](../PO_rim/same_elsewhere.py): box, plates, sheets, tubes, wedges, inner corners, coated bodies, faceted wings and the example rocket are the same to rounding; only bodies with roundings change. Level over frequency from 0.4 to 20 GHz has [no jump](jump.py). Each frequency alone gives what a run gives, and a body turned in space stays [within 0.04 dB](../PO_thin_edges/rule_checks.py).

**Rear rims of irregular meshes:** [36 irregular meshes of 18 cases](../PO_rim/irregular_rims.py), with fins, coatings, boat tails and "Solve the round body with GHOST", stay as near to GHOST as in `main`: 5.9 instead of 6.0 dB on average from 0 to 3 degrees off the nose, 4.9 as before from 4 to 30. Single looks of a coated rocket at 3 GHz change by up to 6 dB, toward GHOST (16 to 41% of its looks within 3 dB near the nose).

**Memory:** 47,880 triangles with 501 frequencies take 0.47 GB instead of 0.24 in `main` and 0.86 in the first version ([script](many_frequencies.py)). 191,520 triangles with 1,001 frequencies take 0.89 GB, `main` 0.31 and the first version 3.7. Finding the edges of that mesh takes half a minute once per run; its looks take as long as before.

**A tiny fillet on a long body keeps its edge now.** Found by the [fifth review](../../cross_review/results/fifth_round/po_solver.md), corrected in commit 91c53fe8c1774ec8b623cfed70f16566618f332d. A fillet at a rear edge with a radius of about 1.3 to 10 ten-thousandths of the mesh's length hid its own edge, such as 1/16 in on a body 400 in long. Largest difference from the same body drawn sharp within 10 degrees of the nose, dB ([long_bodies.py](long_bodies.py), [tiny_fillets.py](tiny_fillets.py)):

| Body, frequency | Fillet | `main` | UPD-212 before the correction | now |
| --- | --- | --- | --- | --- |
| Rocket 400 in long, 1.5 GHz | 1/16 and 1/8 in | 4 to 31 | up to 31 | 0.1 to 0.2 |
| Flat body 400 in long, 1.5 GHz | 1/16 and 1/8 in | 4 to 20 (VV) | up to 20 | 0.1 |
| Both, 180 in long, 1.5 GHz | 0.018 to 0.36 in | | | at most 0.5 |
| Both, 180 in long, 3 GHz | 0.018 to 0.18 in | | | at most 0.5 |

At 0.36 in and 3 GHz (0.09 wavelengths) the level is 1 to 4 dB lower than with a sharp edge, and so is the exact one (4.2 dB at the nose): with its fillet the rocket is as far from GHOST as with a sharp edge.

**Limits that stay**
- VV near the plane of a thin plate gets worse if its far side is rounded too, because PO returns too much from any rear edge there. [36 plates](../../cross_review/results/fourth_round/scripts/po/round_sides_all.py) 6 to 20 in wide and 1/4 to 2 in thick, both sides fully rounded, at 1.5, 3 and 6 GHz; share of looks within 3 dB of GHOST's 2-D solver for radii below 0.1 wavelengths, in brackets the same plates cut square in `main`: HH 0 and 14% before, 100% now (100%). VV within 10 degrees of the plane 43% before, 13% now (24%), from 10 to 60 degrees 37% before, 58% now (62%). [An idea against it](../PO_thin_edges/README.md) is in the notes on thin edges.
- Within half a degree of that plane the far side switches on: VV changes there by up to 8 dB, and by up to 19 dB between two meshes of the same thick delta wing (10 of 720 looks, 20 dB below the peak).
- VV of thin fins is no better. Coated thin edges read too low in HH: 100 ohm by 4 to 5.5 dB, 50+100j ohm by 2 to 4, 377 ohm by 11 to 18. Both are limits of the edges in PO, not of this rule. If only the rounding of the front is a coated block, HH still depends on the number of steps (18 to 10 dB too low for 300 ohm on a metal plate). Once the coating reaches a tenth of a wavelength past the rounding, HH is within 1.1 dB for any number of steps.
- Bars and strips that are small in both directions: VV goes up to the level of the same bar drawn sharp. A bar of 0.15 x 0.10 wavelengths with rounded sides is 6 dB too high instead of 1, a strip of 0.3 x 0.03 wavelengths up to 14 dB instead of 2. HH gets better.
- A step down of 1/8 and 1/4 in at 1.5 GHz stays 5 and 8 dB too low near the nose (`main`: 14 and 16).
- VV of a rounded block with 8 steps moves with refining, 4% of the looks within 20 dB of the peak by more than 3 dB at 3 GHz ([script](../../cross_review/results/fourth_round/scripts/po/s1.py)).

*An idea, not part of this update:* PO leaves out a wall that looks away from the radar, although a step much lower than the wavelength casts no shadow. [Counting such walls too](../../cross_review/results/fourth_round/scripts/po/back_faces.py) brings a step down of 1/32 to 1/4 in at 1.5 GHz to 1.4 to 1.8 dB (HH, 100% of looks within 3 dB), and in 75 random rockets the average near the nose from 7.9 to 6.0 dB. It matters only for bodies that aren't round, since GHOST takes round ones.

**The tab refused meshes with a low step, corrected.** With `031fcb98` the PO Solver tab said "The mesh cannot be used. could not broadcast input array from shape (17,) into shape (1,)" for a rocket of 2 m with a band 1 or 5 mm high, while a run without the window worked; Codex found it, and the checks here had missed it because they called the solver directly. [`low_step_in_tab.py`](low_step_in_tab.py) now asks the tab itself: `main` takes all four heights (0, 1, 5, 20 mm), the version before refused two, and with `84794b75` all four are accepted.

**Result: right with `84794b75`, and goes into `main`** together with UPD-216, whose next correction is awaited, UPD-232 and UPD-235. All tests run on Linux and Windows with both. So far: the PO Solver's tests on Python 3.11 and 3.13, and 663 random actions on its tab on Linux (seed 6745) without an error.

The first version alone, commit d2af2cfd: 117 of 117 files on Linux, and all 2,308 recorded numbers the same as in `main`. [Windows run 52511603858](https://github.com/14cole/20261028_GRIM/actions/runs/52511603858): 103 of 103 test files, 14 of 14 probes, 3,182 random actions (seed 6705) without an error.
