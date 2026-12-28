# PO Solver: the rear rim near the nose, in meshes of irregular triangles

A check of the [finding](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8166016374) of 2026-12-28 on `main` `7de6c1b8`, with meshes and scripts of the orchestrator's own. The owner has asked the PO Solver session for a correction.

**The finding is right.** The rear rim of a tube returns most of what a radar sees straight at the nose. In a mesh of irregular triangles, as Cubit or gmsh makes them, the triangles beside the rim lean a little (up to 1.5° with 36 sides), and GRIM then takes the rim's edges for hidden. In a mesh of rings and quads they lie along the axis, and the rim counts. GRIM's own example rocket leans by 0.1° at most and hardly shows it.

How far the estimate is off, average from 0 to 3° from the nose, in dB (field in the plane of the look / across it), against GHOST's exact solver for round bodies. The bodies are 96 in long and 8 in wide unless said. Each irregular column covers three meshes:

| Body | Regular mesh | Irregular meshes |
| --- | --- | --- |
| pointed rocket, 1.5 GHz, 36 sides | -2.3 / -2.7 | -14.0 to -12.0 / -19.2 to -14.6 |
| the same, 72 sides | -2.3 / -2.7 | -16.1 to -11.1 / -20.6 to -16.3 |
| pointed rocket, 3 GHz, 72 sides | -2.1 / -2.7 | -17.7 to -11.1 / -22.0 to -17.0 |
| pointed rocket, 6 GHz, 120 sides | -1.1 / -1.7 | -11.3 to -8.2 / -15.2 to -12.7 |
| cone and tube, 1.5 GHz | -0.1 / -0.4 | -4.9 to -3.5 / -7.1 to -6.5 |
| cone and tube, 3 GHz | -4.5 / -5.4 | -7.6 to -6.9 / -12.3 to -11.7 |
| 18 in wide, 1.5 GHz | -3.3 / -3.4 | -15.9 to -15.6 / -21.3 to -18.7 |
| 18 in wide, 3 GHz | -2.6 / -4.0 | -13.0 to -11.0 / -17.2 to -16.3 |
| flat front, 3 GHz | +0.2 / +0.3 | +0.2 to +0.2 / +0.2 to +0.2 |
| pointed rocket, 1.5 GHz, **with GHOST** | -0.0 / -0.0 | -4.5 to -3.1 / -4.0 to -2.3 |
| boat tail, 1.5 GHz, **with GHOST** | -0.1 / -0.1 | -0.4 to -0.1 / -0.2 to +0.2 |
| pointed rocket, 1.5 GHz, coated 120+150j | -1.2 / -3.8 | +4.4 to +9.7 / +3.8 to +8.5 |
| pointed rocket, 3 GHz, coated 60-200j | -5.7 / -6.1 | -3.4 to +4.6 / -6.4 to +2.4 |

- **With GHOST** is the complete step with **Solve the round body with GHOST**. A body that is round all over must get GHOST's own answer there. In irregular meshes it is up to 7.5 dB low straight at the nose, because the rim is taken off without having been in the estimate.
- From 4 to 30° regular and irregular meshes of the bare bodies in the table are at most 1.2 dB apart on average.
- The coated bodies return little there, and the estimate is far off in every mesh. What counts is that a correction does not make them worse.

## Scripts

- **[irregular_rims.py](irregular_rims.py)** `CHECKOUT [case=NAME;NAME] [seeds=N] [save=FILE] [before=FILE]`: 19 cases, about four minutes for all of them on four cores, half a minute for a few. It needs no other mesh program. [main_7de6c1b8.json](main_7de6c1b8.json) has the numbers of the present `main` (three seeds): with `before=…/main_7de6c1b8.json` it prints them beside those of the new version.
- **[false_edges.py](false_edges.py)** `CHECKOUT`: GRIM also takes bends of more than 10° on smooth skin for edges, by chance, in coarse irregular meshes (up to 660 in of them on the rocket with 24 sides, whose rim is 25 in long). Between 4 and 30° that moves the averages by up to 1.7 dB in meshes of 18 or 24 sides, to either side, and by 0.3 dB at most with 36. It is not the cause of the finding, and nothing is asked for there.

## What a correction has to show

1. Irregular meshes come out like the regular one near the nose, also for a wide body, for 0.75 to 6 GHz and for 36 to 120 sides.
2. Regular meshes, flat faces and boxes give the same numbers as before.
3. With GHOST, a body that is round all over gets GHOST's own answer in every mesh.
4. Nothing jumps from one look to the next near the nose, and looks to the left and right of it are alike.
5. Coated skin, blocks with different coatings, fins and wings are right as well, and no slower.
