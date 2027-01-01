# False creases in "Solve the round body with GHOST"

Found on 2027-01-01 while checking [the mesh table](../accuracy_goal/mesh_fineness.md) for UPD-280. In `main` at `4b2e81a6`, and older than that update. **Corrected in `main` since 2027-01-01 by [UPD-281](../UPD-281/README.md)** (merge [`d897b763`](https://github.com/14cole/20261028_GRIM/commit/d897b7639667083f5ad4a7f1f4549d05a6731700)), with a closer limit than my trial here: a triangle counts as round skin only if it leans from it by little more than the skin turns over that triangle. It takes the same false edges out.

**What is wrong:** on a mesh of irregular triangles, as Cubit and most other meshers make them, PO finds sharp edges on the round skin that the body doesn't have. With **Solve the round body with GHOST** they stay in the result. A plain round body, which GHOST solves exactly, then has only 94 to 98% of the looks above -40 dBsm within 3 dB. Without them it has 99 to 100% at 1 to 3 GHz, and 97.5 to 98.8% at 6 GHz.

On vehicles with fins the change is small, because there PO's error on the fins is larger.

## Where they come from

- **Creases.** PO takes a side for a crease if it turns by 10 to 30 degrees and the skin beside it hardly turns. In irregular triangles some sides run nearly along the body. Such a side takes the whole turn from one flat side to the next, 15 degrees with 23 edges around, and the others beside it take next to none. At 1 and 2 GHz this happens along the whole tube, and from 3 GHz on only at the nose, because 40 edges around turn by 9 degrees.
- **The tip of the nose.** Few triangles meet there. Some of their sides turn by more than 30 degrees, and PO joins them into short edges.
- **Why the check box keeps them.** It takes the whole estimate, subtracts the estimate of the round body alone, and adds GHOST's solution. The round body alone is drawn in even strips, which have no false creases. So those of the real mesh stay, at -40 to -45 dBsm on a body 96 in long and 8 in wide. On a finned rocket of that size they reach -20 dBsm in single looks at 1 GHz.

Count on that body, which has one real edge, the rim at its rear ([`round_po.py`](../accuracy_goal/by_frequency/round_po.py) makes the meshes):

| Mesh by the table for | Pieces of edge that PO takes, two meshers | Of them real |
| --- | --- | --- |
| 1 GHz | 497, 457 | 23 |
| 2 GHz | 190, 124 | 33 |
| 3 GHz | 104, 111 | 40 |

## The remedy that I tried

[`trial.diff`](trial.diff), against `bc50e017`. With the check box, **an edge between two triangles of the round skin counts only if it runs around the axis**, as all real edges of a round body do. This holds for both estimates, so that what cancels today still does.

A triangle belongs to the round skin if

1. its corners and its middle lie on the outline, within 1/1000 of the body's length plus twice the depth of the mesh's own flat sides. A flat that the body really has lies deeper, so it keeps its edges, also where a CAD export spans it with two long triangles ([`real_flats.py`](real_flats.py)).
2. it faces within 60 degrees of the way that the skin does there. So the side walls of a thin strap along the tube don't count as skin, and the strap keeps its edges.

Edges of fins, straps, flats and borders between coatings stay as they are. Without the check box nothing changes: there GRIM doesn't know the round body.

## Before and after

Against GHOST's exact solution: elevation 0, 361 azimuths, VV and HH, looks above -40 dBsm within 3 dB (within 1 dB), and the largest miss. Each mesh is by the table for its frequency, made by two methods of the same mesher.

**The plain round body**, 96 in long and 8 in wide, pointed, with a boat tail:

| Frequency | Delaunay, now | With the remedy | MeshAdapt, now | With the remedy |
| --- | --- | --- | --- | --- |
| 1 GHz | 93.9 (73.4), 11.4 dB | **99.7 (97.6)**, 3.9 dB | 94.0 (73.5), 24.2 dB | **99.9 (97.4)**, 3.4 dB |
| 2 GHz | 96.2 (74.9), 6.7 dB | **99.3 (95.7)**, 7.0 dB | 96.5 (80.8), 7.9 dB | **99.7 (96.4)**, 6.5 dB |
| 3 GHz | 98.0 (78.2), 6.5 dB | **99.3 (90.9)**, 4.9 dB | 95.4 (74.1), 7.8 dB | **99.3 (94.0)**, 5.0 dB |
| 6 GHz | 97.4 (80.6), 9.7 dB | **98.8 (88.6)**, 7.5 dB | 95.9 (78.6), 23.2 dB | **97.5 (84.5)**, 12.4 dB |
| 10 GHz | 95.6 (72.3), 7.4 dB | **97.7 (78.2)**, 4.9 dB | 96.6 (78.2), 7.1 dB | **98.2 (84.5)**, 7.1 dB |

**Other round bodies**, Delaunay and then MeshAdapt:

| Body | 1 GHz, now | With the remedy | 3 GHz, now | With the remedy |
| --- | --- | --- | --- | --- |
| Tube cut square at both ends, 50 in long, 6 in wide | 98.5 (84.9), 99.0 (89.3) | **100 (100), 100 (100)** | 100 (99.9), 100 (100) | the same |
| Slender cone, 30 in long, 10 in wide | 94.3 (56.0), 94.3 (56.0) | **99.9 (92.1), 99.9 (92.1)** | | |
| Pointed tube with a flare at its rear, 60 in long | 96.2 (75.7), 95.1 (74.6) | **99.6 (98.2), 99.3 (95.6)** | 97.7 (74.9), 96.6 (75.3) | **99.3 (94.8), 98.4 (89.8)** |
| Pointed tube with a step of 0.3 in, 60 in long | 96.1 (75.1), 95.6 (72.4) | **99.4 (96.8), 99.2 (96.8)** | 97.3 (73.2), 95.2 (71.3) | **98.6 (91.8), 97.7 (86.6)** |
| Short fat body, 24 in long, 12 in wide | 99.9 (99.6), 100 (100) | **100 (99.9), 100 (100)** | 99.9 (98.7), 100 (99.9) | the same |
| Egg, 40 in long | 90.5 (66.8), 86.6 (71.3) | **100 (100), 100 (99.7)** | 92.6 (74.9), 90.4 (70.8) | **100 (99.1), 100 (94.3)** |

The cone was not run at 3 GHz.

**Coated all over** with the example file `magnetic_100mil.csv`, Delaunay and then MeshAdapt:

| Body | 1 GHz, now | With the remedy | 3 GHz, now | With the remedy |
| --- | --- | --- | --- | --- |
| Tube cut square at both ends | 98.3 (86.7), 99.2 (89.2) | **100 (99.9), 100 (99.6)** | 100 (100), 100 (100) | the same |
| Pointed tube with a flare | 96.0 (81.7), 94.7 (77.3) | **100 (97.8), 99.9 (95.8)** | 98.7 (84.6), 97.8 (84.4) | **99.4 (95.3)**, MeshAdapt not run |

**A finer mesh besides:** at 10 GHz the plain round body by the table's row for 18 GHz has 99.5% (86.6%) of the looks within 3 dB (1 dB) now, and 99.7% (89.1%) with the remedy (Delaunay).

**Finned vehicles** against full wave: four elevations from 0 to 30 degrees, looks above -40 dBsm within 3 dB (within 1 dB), Delaunay. Nothing that counts changes, because PO's error on the fins is larger:

| Vehicle | Frequency | Now | With the remedy |
| --- | --- | --- | --- |
| Finned rocket | 1 GHz | 41.5 (19.2) | 42.5 (19.5) |
| Finned rocket | 2 GHz | 48.3 (20.1) | 49.0 (21.2) |
| Finned rocket | 3 GHz | 54.5 (27.1) | 54.6 (26.9) |
| Four canards | 1.5 GHz | 49.9 (21.6) | 49.6 (21.4) |
| Straight wings and a tail | 1.5 GHz | 48.1 (21.8) | 48.0 (22.1) |
| Mid wings and tail fins | 1.5 GHz | 44.2 (16.3) | 43.9 (16.8) |

## Checked besides

- **Every real edge stays.** Seven round bodies by the table for 1 and 3 GHz, by both meshers: flat ends, a flare, a step, a cone, a short fat body, an egg, and a tube with a strap 0.05 in thick along it. All rims stay, and the strap's 60 in of edge.
- **Real flats.** In a CAD export, flats 3 and 4 in wide on a tube 6 in wide keep both long edges, with 24, 48 and 96 flat sides around. By a mesher, a flat 4 in wide keeps 55.1 of 56.3 in at 1 GHz and all 60 in at 3 GHz. Narrower ones have no edge in PO today either.
- **Even rows stay as they are.** GRIM's example rocket and a box give the same files to the last bit in nine kinds of run, also coated and with GHOST ([`same_files.py`](../UPD-274/same_files.py)).

## What stays

- On a slender straight cone, 41 false pieces at 1 GHz, 5.3 in of edge together: GRIM's outline ends 0.6 in below its tip. It has 99.9% of the looks within 3 dB all the same. On the other bodies two at most.
- PO by itself has the same false edges. On a finned rocket, leaving them out changes nothing that counts: 35.4 and 33.7% of the looks within 3 dB at 1 GHz, 45.5 and 45.8% at 2 GHz, 49.9 and 49.5% at 3 GHz, against full wave.

## Scripts

[`round_bodies.py`](round_bodies.py) makes the other round bodies with two methods of gmsh, counts their edges and compares with GHOST. [`real_flats.py`](real_flats.py) tries the rule on real flats in a CAD export. [`vehicles.py`](vehicles.py) compares finned vehicles with full wave.
