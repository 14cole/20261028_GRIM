# How fine does a mesh have to be?

2027-01-01, on three questions of the owner: does one mesh for the highest frequency serve all frequencies, is a mesh with sides of a twelfth of a wavelength too fine, and how fine does it have to be for each frequency? Measured on `main` 4b2e81a6, bare metal, elevations 0 to 30, 181 azimuths, VV and HH, looks above -40 dBsm.

**One mesh serves every frequency, and its triangles need no size in wavelengths.** Full wave makes triangles of its own for each frequency, PO integrates each flat triangle whatever its size. The mesh only has to follow the shape.

## How fine, by frequency

**Corrected on 2027-01-01, about 18 UTC**, and since that evening also in GRIM's guide ([UPD-280](../UPD-280/README.md)). The first table of that morning was made with a mesher that lays its triangles in even rows. Cubit's own pictures show irregular ones, and those need about 1.6 times as many edges. The first table stands further down.

Three settings of the scheme TriMesh in Coreform Cubit: the size, the geometry approximation angle (the angle between a triangle and the skin it stands for), and the minimum size. Go by the highest frequency of the run. Blocks change nothing here.

| Highest frequency | Size | Angle | Smallest size | Edges around a rim up to 10 in across | Triangles, finned rocket 96 in long | with sides of 1/12 wavelength |
|---|---|---|---|---|---|---|
| 1 GHz | 1.25 in | 8° | 0.3 in | 23 | 7,450 | 5,936 |
| 2 GHz | 0.9 in | 5.5° | 0.2 in | 33 | 14,754 | 23,002 |
| 3 GHz | 0.8 in | 4.5° | 0.2 in | 40 | 20,932 | 51,130 |
| 4 GHz | 0.7 in | 4° | 0.2 in | 45 | 25,916 | 90,216 |
| 6 GHz | 0.5 in | 3° | 0.15 in | 60 | 44,836 | 201,530 |
| 10 GHz | 0.45 in | 2.5° | 0.1 in | 72 | 66,336 | 556,668 |
| 18 GHz | 0.3 in | 1.75° | 0.07 in | 103 | 135,582 | about 1.8 million |

![The rear of the rocket for 1, 3 and 10 GHz, meshed by the table and with sides of a twelfth of a wavelength](mesh_by_frequency.png)

Size and angle follow the square root of the frequency: 23 edges around a full turn at 1 GHz, about 23·√f at the others. Below about 5 in of radius the angle decides, above it the size. On a wider body the size gives the number of edges: the circumference over the size. The counts are from gmsh's Delaunay method.

**Smaller roundings need a smaller smallest size:** the radius of the smallest rounded fin edge, or half the radius of the smallest fillet, whose quarter turn is only half as long. Either gets its three steps that way, as GRIM's guide asks for.

**With "Solve the round body with GHOST"** the row of your highest frequency is enough up to 4 GHz since [UPD-281](../UPD-281/README.md). For 6 GHz take the row for 10 GHz, and for 10 GHz the row for 18 GHz. Then 99% or more of the looks of a plain round body are within 3 dB.

In Cubit, for 10 GHz, by [its guide](https://coreform.com/cubit_help/latest/mesh_generation/meshing_schemes/traditional/trimesh.htm) (not tried here):

```
surface all size 0.45
surface all scheme trimesh geometry approximation angle 2.5 minimum size 0.1
mesh surface all
block 1 add surface 1 to 6
block 1 name "nose"
export mesh "rocket.exo" overwrite
```

### It depends on how the triangles lie

The same size and angle, here by the first table's row for 3 GHz (1.25 in, 7°, 26 edges), **Full wave** at 3 GHz against a much finer solution, finned rocket, bare:

| How the mesher lays them | Triangles | within 3 dB | 1 dB | largest miss |
|---|---|---|---|---|
| Even rows (gmsh's frontal method) | 9,046 | 99.6% | 93.8% | 4.4 dB |
| Packed in parallel | 8,198 | 99.4% | 91.5% | 7.6 dB |
| Quads, split in two | 7,436 | 99.4% | 93.4% | 4.0 dB |
| Irregular, MeshAdapt | 9,240 | 97.2% | 84.6% | 10.8 dB |
| Irregular, Delaunay | 10,220 | 97.1% | 80.2% | 12.5 dB |

Every flat triangle lies a little below the round skin. In even rows it is the same little everywhere, and the small false returns of neighbors cancel. Irregular ones lie a little differently each, as on a rough skin, and a weak return in all directions stays. PO by itself shows it without anything else in the way: the sum over the flat triangles of the round body, 361 looks at elevation 0, against the same sum over the true shape (`by_frequency/uneven_triangles.py`), within 3 and 1 dB:

| | Edges | Even rows | MeshAdapt | Delaunay |
|---|---|---|---|---|
| 3 GHz | 26 | 100, 95% | 93.2, 79% | 89.7, 71% |
| | 36 | 100, 100% | 99.7, 93% | 98.7, 89% |
| | 40, by the table | | 100, 94% | 100, 90% |
| 10 GHz | 45 | 99.2, 84% | 91.1, 63% | 82.9, 60% |
| | 60 | 100, 98% | 98.4, 85% | 92.6, 73% |
| | 72, by the table | | 100, 94% | 99.2, 86% |
| 18 GHz | 60 | 86.9, 70% | 85.7, 62% | 77.2, 52% |
| | 103, by the table | | 100, 91% | 97.9, 83% |

### Full wave by the table

Irregular triangles (Delaunay), bare metal, against much finer solutions:

| | | Edges | Triangles | within 3 dB | 1 dB | largest miss |
|---|---|---|---|---|---|---|
| Finned rocket | 1 GHz | 23 | 7,450 | 100% | 99.9% | 1.3 dB |
| | 2 GHz | 33 | 14,754 | 100% | 98.0% | 2.9 dB |
| | 3 GHz | 40 | 20,932 | 99.1% | 95.1% | 5.2 dB |
| | 3 GHz, smallest size 0.1 in | 40 | 22,512 | 99.5% | 94.5% | 5.1 dB |
| Four canards | 3 GHz | 40 | 31,050 | 99.7% | 96.8% | 6.0 dB |
| Straight wings and a tail | 3 GHz | 40 | 29,670 | 99.7% | 96.9% | 6.6 dB |
| Mid wings and tail fins | 3 GHz | 40 | 37,524 | 99.4% | 94.7% | 8.0 dB |

The four canards, the straight wings and the mid wings were meshed with a smallest size of 0.1 in too. Full wave reaches no more than that on two of them: from drawings with 48 flat sides the finned rocket and the mid wings have 99.4%. With MeshAdapt the finned rocket has 100, 99.9 and 99.9% within 3 dB, there with 20, 30 and 40 edges. By the first table, Delaunay, it had 99.9, 98.3 and 97.1%, and the four canards 99.6%.

### PO and "Solve the round body with GHOST" by the table

The round body of the rocket alone, bare, 361 azimuths at elevation 0, against GHOST's exact solution of the true shape:

| With the check box | Edges | Delaunay: within 3 dB | 1 dB | largest miss | MeshAdapt: within 3 dB | 1 dB | largest miss |
|---|---|---|---|---|---|---|---|
| 1 GHz, by the table | 23 | 93.9% | 73.4% | 11.4 dB | 94.0% | 73.5% | 24.2 dB |
| 1 GHz, by the row for 3 GHz | 40 | 99.0% | 91.8% | 12.2 dB | 97.5% | 84.3% | 12.4 dB |
| 2 GHz, by the table | 33 | 96.2% | 74.9% | 6.7 dB | 96.5% | 80.8% | 7.9 dB |
| 2 GHz, by the row for 3 GHz | 40 | 98.3% | 83.0% | 6.3 dB | 96.7% | 77.3% | 12.3 dB |
| 3 GHz, by the table | 40 | 98.0% | 78.2% | 6.5 dB | 95.4% | 74.1% | 7.8 dB |
| 6 GHz, by the table | 60 | 97.4% | 80.6% | 9.7 dB | 95.9% | 78.6% | 23.2 dB |
| 10 GHz, by the first table | 45 | 86.3% | 58.1% | 13.9 dB | 90.1% | 62.5% | 10.4 dB |
| 10 GHz, by the table | 72 | 95.6% | 72.3% | 7.4 dB | 96.6% | 78.2% | 7.1 dB |
| 10 GHz, by the row for 18 GHz | 103 | 99.5% | 86.6% | 3.7 dB | 98.7% | 82.6% | 5.1 dB |

These runs are from before UPD-281. Above -20 dBsm nearly every look of them is within 3 dB, at least 99.7%. What is left up to 6 GHz comes from [false creases](../false_creases/README.md): PO takes some sides of the irregular triangles on the round skin for sharp edges. Without them it is 99.3 to 99.9% by the table at 1 to 3 GHz, and 97.5 to 98.8% at 6 GHz. At 10 GHz PO's own error on uneven triangles counts besides. The check box takes PO's round body away as even strips, so both errors stay in the sum.

PO alone at 10 GHz has 74.6, 81.8 and 83.6% within 3 dB from Delaunay meshes with 45, 60 and 72 edges. Its own limit there is about 85%, see the first table below. On finned vehicles its other errors hide the mesh.

### Costs

**What too many triangles cost:** reading the mesh takes 1 s for 28,506 triangles, 7 s for 102,126 and 49 s for 556,668, once per run. PO at 10 GHz takes 8 s for 361 looks with 27,142 triangles and 29 s with 100,518. Full wave makes its own triangles: at 3 GHz it took 36 s from 13,762 triangles and 38 s from 48,194. So the table's rows cost a few seconds more than those of the first one, and nothing in accuracy is lost with a finer mesh.

**Why a smallest size:** a mesher's triangles have even sides, so a small angle makes tens of thousands of needless ones along a thin rounded edge. The rocket with half-round front edges on its fins (radius 0.1 in), even rows, 7°: 48,194 triangles with a smallest size of 0.02 in, 13,762 with 0.1 in, which leaves three steps around the edge. In Full wave at 3 GHz 99.9% of the looks from the two are within 3 dB of each other and 97.2% within 1 dB. By the table's rows for 1, 3, 6 and 10 GHz with 0.1 in, that rocket gets 11,910, 25,510, 48,900 and 65,690 triangles.

How much the steps matter in PO: on a box of 8 x 16 x 20 in with its long edges rounded, two steps instead of twelve moved single looks above -40 dBsm by at most 0.4, 1.1 and 1.8 dB with radii of 0.1, 0.25 and 0.5 in at 3 GHz, and by 0.8, 2.1 and 3.5 dB at 10 GHz. Three steps moved them by 0.3, 0.3 and 1.1 dB, and by 0.3, 2.4 and 1.8 dB. In Full wave at 3 GHz two steps moved them by 1.4, 1.1 and 2.1 dB, three by 1.9, 2.9 and 1.4 dB, and a single one by up to 15.4 dB.

### The first table, for triangles in even rows

| Highest frequency | Size | Angle | Edges around a rim up to 10 in across | Triangles, finned rocket |
|---|---|---|---|---|
| 1 GHz | 2 in | 12° | 15 | 3,610 |
| 2 GHz | 1.5 in | 9° | 20 | 5,828 |
| 3 GHz | 1.25 in | 7° | 26 | 9,046 |
| 4 GHz | 1 in | 6° | 30 | 11,850 |
| 6 GHz | 0.9 in | 5° | 36 | 16,554 |
| 10 GHz | 0.7 in | 4° | 45 | 24,890 |
| 18 GHz | 0.5 in | 3° | 60 | 42,498 |

With gmsh's frontal method it keeps what it promised. **Full wave**, from meshes with the blocks nose, body and fins, against much finer solutions:

| | Angle | Triangles | within 3 dB | 1 dB | largest miss |
|---|---|---|---|---|---|
| Finned rocket, bare, 1.5 GHz | 20° | 2,192 | 99.2% | 89.3% | 5.4 dB |
| | 10°, the rule at 1.5 GHz | 5,352 | 100% | 99.0% | 2.9 dB |
| | 5° | 18,778 | 100% | 100% | 0.9 dB |
| Finned rocket, bare, 3 GHz | 14° | 3,146 | 92.0% | 68.7% | 20.7 dB |
| | 7°, by the table | 9,046 | 99.6% | 93.8% | 4.4 dB |
| | 4° | 28,506 | 99.3% | 94.7% | 5.6 dB |
| | sides of 1/12 wavelength | 51,130 | 99.9% | 95.8% | 4.4 dB |
| Four canards, bare, 3 GHz | 7°, by the table | 13,442 | 99.7% | 95.9% | 7.1 dB |
| Straight wings and a tail, bare, 3 GHz | 7°, by the table | 12,490 | 99.6% | 95.8% | 8.9 dB |
| Mid wings and tail fins, bare, 3 GHz | 7°, by the table | 16,408 | 99.6% | 93.5% | 6.6 dB |
| Four canards, nose and body coated (1.4+65j ohm), fins bare, 1.5 GHz | 20° | 3,078 | 97.2% | 79.6% | 12.1 dB |
| | 10°, the rule at 1.5 GHz | 7,840 | 99.8% | 97.6% | 5.6 dB |
| | 5° | 22,658 | 100% | 99.0% | 2.7 dB |

**PO**, the round body of the rocket alone, bare, 361 azimuths at elevation 0, against GHOST's exact solution of the true shape:

| 10 GHz, angle | Triangles | PO alone: within 3 dB | 1 dB | "Solve the round body with GHOST": within 3 dB | 1 dB | largest miss |
|---|---|---|---|---|---|---|
| 15°, Cubit's default | 2,562 | 56.5% | 29.0% | | | |
| 8° | 7,920 | 71.2% | 42.0% | 81.3% | 49.2% | 15.0 dB |
| 5° | 15,298 | 77.4% | 53.3% | 90.9% | 64.7% | 11.8 dB |
| 4.5° | 18,400 | 81.9% | 59.4% | 93.5% | 72.5% | 11.4 dB |
| 4°, by the table | 27,142 | 84.7% | 60.9% | 98.2% | 85.0% | 4.2 dB |
| 3°, the next row | 39,816 | | | 99.2% | 86.8% | 4.0 dB |
| 2° | 100,518 | 85.5% | 63.4% | 99.7% | 94.8% | 3.2 dB |

At 3 GHz PO alone has 62.7% within 3 dB with 15°, 71.0% with 8° and 70.6% with 4°. By the table's rows for 3, 6 and 18 GHz "Solve the round body with GHOST" has 96.2, 97.8 and 97.8% within 3 dB (8,298, 15,298 and 42,006 triangles; largest miss 14.2, 5.2 and 15.0 dB), PO alone 70.2, 80.5 and 87.1%. Above -20 dBsm every look of the check box is within 3 dB in all these runs but the one with 8°, where 98.0% are.

Finer than that brings nothing more for PO alone, but coarser does cost: on a plain round body PO is good enough for the mesh to matter. On finned vehicles its other errors hide it, see below. With "Solve the round body with GHOST" one row further down still helps a plain round body at 10 GHz. The reason is PO's own error on a mesher's uneven triangles. The check box takes PO's round body away as even strips, so that error stays in the sum: GHOST's exact field plus PO from 5° less PO from 2° gives 91.0%, as the check box does. GHOST's outline is not the cause: between its points it lies within 0.0004 in of the true curve on average, also with 8°.

Run at 1.5, 3 and 10 GHz. The row with 9,046 triangles was made with exactly the settings of the table and a smallest size of 0.1 in; the other test meshes had sides of up to 2 in and a smallest size of 0.02 in.

## A CAD export or a mesh?

To GRIM both are a skin of flat triangles, and neither holds a frequency. What differs is the blocks.

| | CAD export (`.stl`) | Mesh (`.exo`) |
|---|---|---|
| One material all over | yes | yes |
| Different materials | no: one material, or one coated part from a second file | yes: a material for each block |
| Several frequencies | the same file, one run | the same file, one run |

![The example rocket as an .stl and as an .exo, each beside what the PO Solver tab shows for it](two_files_in_tab.png)

Tried with GRIM's example rocket (60 in long), 360 azimuths at elevation 0:

- **Three materials and three frequencies from one `.exo`:** magnetic coating on the nose, dielectric one on the fins, bare body, at 1, 2 and 3 GHz in **Full wave**: one run of 158 s, one `.grim` file with all three frequencies.
- **Bare all over, from both files:** the same rocket drawn as CAD saves it (1,686 triangles) and as GRIM's example mesh (3,664). In **Full wave** 100, 100 and 99.9% of the looks above -40 dBsm are within 3 dB of each other at 1, 2 and 3 GHz, and 100, 99.7 and 96.0% within 1 dB.
- **The shape counts, not the triangles.** With fins cut square in front and at the rear instead of beveled to a sharp edge, 0.3 in thick in both cases, 98.1, 89.9 and 79.3% are within 3 dB of the example, and single looks move by up to 16 dB.

## How closely it has to follow round skin

Two finned vehicles at 3 GHz, their bodies drawn with so many flat sides around, against a much finer solution of the drawing with 48 sides. `1/29` means that the flats lie 1/29 of a wavelength inside the circle.

| Flat sides | Finned rocket (8 in wide): off by | within 3 dB | 1 dB | largest miss | Mid wings and tail fins (7 in): off by | within 3 dB | 1 dB | largest miss |
|---|---|---|---|---|---|---|---|---|
| 8 | | | | | 0.266 in, 1/15 | 84.2% | 49.6% | 24.5 dB |
| 12 | 0.136 in, 1/29 | 94.9% | 73.2% | 18.3 dB | 0.119 in, 1/33 | 96.7% | 75.2% | 11.2 dB |
| 16 | 0.077 in, 1/51 | 98.0% | 87.0% | 15.2 dB | 0.067 in, 1/59 | 99.3% | 91.7% | 4.8 dB |
| 24 | 0.034 in, 1/115 | 98.5% | 89.4% | 7.1 dB | 0.030 in, 1/131 | 99.2% | 90.8% | 5.3 dB |
| 48 | 0.009 in, 1/459 | 99.4% | 93.9% | 4.8 dB | 0.007 in, 1/525 | 99.4% | 95.7% | 4.1 dB |

Above -20 dBsm the largest miss is 7.8 and 6.3 dB with 12 sides, 6.1 and 4.8 dB with 16, 3.9 and 2.8 dB with 24, 1.6 and 1.7 dB with 48.

**On finned vehicles PO alone does not show it.** Single looks move with the drawing (by up to 20 dB from 12 to 48 sides), but PO comes no closer to full wave with a finer one, unlike on the round body alone:

| Flat sides, 3 GHz | 12 | 16 | 24 | 48 |
|---|---|---|---|---|
| Finned rocket, PO within 3 dB of full wave | 49.2% | 50.1% | 51.0% | 49.8% |
| Mid wings and tail fins | 44.0% | 45.7% | 44.7% | 45.4% |

"Solve the round body with GHOST" was not measured on them.

## Up to which frequency the tab calls a mesh fine enough

**The hint of `main` 4b2e81a6 is too generous.** `MeshShape.coarse_above_ghz` allows 1/16 of a wavelength on all but 5% of the skin. It calls the two drawings with 12 sides good to 5.4 and 6.2 GHz. Of the meshes above it calls the one with 14° good to 8.9 GHz, though Full wave gets 92.0% from it at 3 GHz, and the round body with 8° good to 26 GHz, though PO gets 71% from it at 10 GHz instead of 85%.

**For triangles in even rows a limit of 1/100 fits.** Full wave right at it, finned rocket, bare. The distance is the tab's own measure, in wavelengths:

| | Edges around a rim | Triangles | Distance | within 3 dB | 1 dB | largest miss |
|---|---|---|---|---|---|---|
| 3 GHz | 13 | 3,146 | 1/47 | 92.0% | 68.7% | 20.7 dB |
| | 17 | 4,698 | 1/76 | 97.1% | 83.3% | 13.4 dB |
| | 20, the row for 2 GHz | 5,828 | 1/108 | 98.7% | 88.6% | 7.4 dB |
| | 23 | 8,522 | 1/141 | 98.9% | 89.2% | 19.0 dB |
| | 26, the row for 3 GHz | 9,046 | 1/180 | 99.6% | 93.8% | 4.4 dB |
| 1.5 GHz | 12 | 2,832 | 1/82 | 99.7% | 93.1% | 4.7 dB |
| | 13 | 3,146 | 1/95 | 99.4% | 93.1% | 8.9 dB |
| | 15, the row for 1 GHz | 3,610 | 1/118 | 99.8% | 95.6% | 4.2 dB |

**Irregular ones need 1/250.** The same rocket, Delaunay:

| | Edges around a rim | Triangles | Distance | within 3 dB | 1 dB | largest miss |
|---|---|---|---|---|---|---|
| 3 GHz | 26 | 10,220 | 1/185 | 97.1% | 80.2% | 12.5 dB |
| | 30 | 13,006 | 1/230 | 98.5% | 88.7% | 7.7 dB |
| | 36 | 18,610 | 1/330 | 99.4% | 92.6% | 4.4 dB |
| | 40, by the table | 20,932 | 1/394 | 99.1% | 95.1% | 5.2 dB |
| 2 GHz | 20 | 6,242 | 1/153 | 98.3% | 87.5% | 45.5 dB |
| | 30 | 13,006 | 1/345 | 99.9% | 97.6% | 3.8 dB |
| | 33, by the table | 14,754 | 1/411 | 100% | 98.0% | 2.9 dB |
| 1.5 GHz | 15 | 3,918 | 1/117 | 97.4% | 83.5% | 13.6 dB |
| 1 GHz | 15 | 3,918 | 1/175 | 99.9% | 97.8% | 5.6 dB |
| | 20 | 6,242 | 1/305 | 100% | 99.2% | 1.9 dB |
| | 23, by the table | 7,450 | 1/402 | 100% | 99.9% | 1.3 dB |

PO by itself on the round body, right at 1/250, within 3 dB:

| | 1 GHz | 2 | 3 | 4 | 6 | 10 | 18 |
|---|---|---|---|---|---|---|---|
| Even rows | 100% | 100% | 100% | 99.2% | 99.9% | 99.9% | 98.2% |
| MeshAdapt | 97.2% | 96.9% | 96.6% | 97.1% | 97.6% | 97.1% | 95.8% |
| Delaunay | 97.9% | 95.2% | 95.4% | 95.7% | 95.0% | 90.9% | 88.2% |

The share hardly moves from 1 to 6 GHz and falls a little above. So a fixed part of the wavelength is right, and with it the square root of the frequency in the table. With "Solve the round body with GHOST" the plain round body has 94.5% at 10 GHz from the Delaunay mesh with 60 edges, which reads 10.3 GHz. On the finned rocket the mesh makes no difference with the check box: 54.2, 54.5, 54.8, 54.4 and 54.1% within 3 dB of full wave at 3 GHz from 13, 17, 20, 26 and 45 edges. So one number serves PO, the check box and Full wave.

The tab cannot tell which kind of mesh it has: over 24 cases no measure of the depth went with the accuracy (rank correlation at most 0.46). So it takes the limit for the irregular ones, and even rows or a CAD export in regular panels read lower than they need to. Quads and triangles packed in parallel by the table read 0.8 to 1.6 times their row.

**1% of the round skin, not 5% as in the trial below.** The round nose of a tube 8 in across and 96 in long is 4% of its round skin. Drawn in few steps from its tip to the tube, by GHOST, looks above -40 dBsm within 30 degrees of the nose (`../UPD-280/coarse_nose.py`):

| Steps | Good to, with 1/250 | 3 GHz: within 3 dB | 1 dB | 10 GHz: within 3 dB | 1 dB |
|---|---|---|---|---|---|
| 3 | 0.34 GHz | 70.5% | 35.2% | 72.1% | 27.9% |
| 4 | 0.61 GHz | 99.2% | 90.2% | 77.0% | 32.8% |
| 6 | 1.3 GHz | 100% | 99.2% | 82.8% | 44.3% |

**A new constant alone would be wrong.** Four things have to change with it. Their numbers, and those of the trial, are for a limit of 1/100 on all but 5%; with 1/250 they are 0.4 times as high.

1. Creases between flat faces count as coarse round skin today, such as the bevels of a fin. With 1/100 GRIM's example rocket would read 6.3 GHz; right is 18.4. `_single_bends` tells such creases with its argument `drawn`, as the bounces already ask it to.
2. 5% of the whole skin overlook the round front of a flat wing: of one 30 in deep with a front radius of 0.5 in, drawn in four steps, they say "any" instead of 3.1 GHz. 5% of the round skin do not.
3. Round skin has to be counted from a very small distance on, 1e-7 of the body's size. With 1e-5 or 1e-6, a tube that is finer than that drops out, and a few rounded edges speak for the whole body: 15.7 GHz instead of 3,100. With 1e-8, rounding in single precision counts as round skin on a flat body 1,000 in from its origin.
4. A body that really has flat sides must not read low once its mesh shows that they are flat. An octagon 8 in across read 0.78, 1.4 and 2.7 GHz with triangles of 2, 1 and 0.5 in, a box with chamfers of 0.5 in 3.4 to 6.9 GHz, and no finer mesh led out of it. A mesh has its corners on the skin, so none of them lies inside a flat piece of a round one: where all triangles around a corner lie in one plane, that face is flat. Creases between two such faces count no more, and these bodies read "any". Fillets, which look the same but for that, keep their number. Drawn with two triangles for each face, as in a CAD export, such a body still reads low.

`mesh_limit/mesh_limit.diff` is a trial of this against `main` 4b2e81a6. `mesh_limit/says.py CHECKOUT` tells the number for 30 shapes, 26 of them with a known right one, in GHz (regular rows of quads, as a mapped mesh has them, read the same):

| | today | trial | right |
|---|---|---|---|
| Tube 8 in across, 8, 24, 48 and 96 sides | 2.5, 21.6, 86, 344 | 0.39, 3.45, 13.8, 55 | the same |
| Hexagonal wings, flat bevels of 14 and 35 degrees | 11.7, 7.9 | any | any |
| Flat wing, front of 0.5 in radius in 4 and 12 steps | 19.6, 173 | 3.14, 27.6 | 3.10, 27.6 |
| GRIM's example rocket | 39 | 18.4 | 18.4 |
| CAD exports with 48 sides: finned rocket, four canards, straight wings | 86, 45, 25 | 13.8, 18.4, 13.8 | the same |
| Mid wings and tail fins, CAD export | 39 | 6.2 | 15.8 |
| Tube of 96 sides, blunt nose in 3 steps lengthwise | 344 | 55 | 0.87 |

**What the table's meshes read, with 1/250 and 1%:** on the finned rocket 1.6, 3.3, 4.7, 6.0, 10, 15 and 30 GHz (Delaunay), on the other three vehicles 1.3 to 2.4 times the row, and on the width of body that suits the table worst, about 10 in across, 1.4, 2.6, 3.2, 4.1, 6.6, 11 and 20 GHz, the lowest of the three methods. So whoever follows the table reads the row or more. On a body with flat sides the rounded edges are all the round skin there is, and there the smallest size decides. The box above, meshed by the row for 10 GHz, reads 18, 12.6, 22, 45 and 33 GHz with fillets of 0.15, 0.25, 0.5, 1 and 2 in, by the row for 3 GHz 18, 10.9, 6.4, 11.4 and 10.3 GHz. The only one below its row is the one with fillets of 0.15 in by the row for 18 GHz, 16.3 GHz. So where the tab reads less than the frequency that the mesh is for, halve the smallest size. Meshes with sides of a twelfth of a wavelength pass: those for 1, 2 and 4 GHz read 1.3, 5.5 and 21 GHz.

What stays wrong, the last two lines of the table: twisted bevel faces that a CAD export draws with two triangles each read too low (from a mesh with many triangles they are right), and a small part that is drawn much coarser than the rest is overlooked, if it is less than 1% of the round skin. Bends of more than 50 degrees count as real edges: a tube with 6 or 7 sides, or a half-round edge in three steps. A model that was itself drawn with flat sides and then meshed finely counts as a body with flat sides.

`MeshShape.sag` itself also decides on joints, shadows and edges. The trial leaves it alone, so no computed field changes. Reading a mesh takes a little longer: 2.25 instead of 2.07 s for 42,498 triangles.

In the tab the number fits behind the size: "12.9 × 60 × 12.9 in, good to 7.3 GHz". The side stays as wide as it is, 470 px. A longer text, such as "fine enough up to 18 GHz", widens it to 513.

## Sides of a twelfth of a wavelength

Such a mesh can be loaded as it is. It is finer than GRIM needs, apart from half-round edges with a radius below about a twelfth of a wavelength, which get fewer than three steps.

The finned rocket (96 in long) from a CAD export of 1,982 triangles and from meshes with sides of a twelfth of a wavelength, 724 looks at one frequency, one run at a time on the four cores of this container:

| | CAD export | Sides 1/12 |
|---|---|---|
| Triangles at 3 and 10 GHz | 1,982 | 51,130 and 556,668 (2.6 and 27.8 MB as .stl) |
| Full wave, 3 GHz | 90 s, 99.2% within 3 dB, what is wrong as strong as -48.1 dBsm | 76 s, 99.9%, -48.4 dBsm |
| PO, 3 GHz | 12 s, 49% within 3 dB of full wave | 26 s, 52% |
| PO, 10 GHz | 12 s | 359 s |

## One mesh for 1 to 10 GHz

A mesh with sides of a twelfth of a wavelength at the highest frequency is far finer than any of the lower ones needs. Full wave pays for it once, when the mesh is read; PO pays at every look. The same rocket, 181 looks at elevation 0:

| | Triangles | PO, ten frequencies from 1 to 10 GHz | Full wave, 1 GHz |
|---|---|---|---|
| CAD export (.stl) | 1,982 | 8 s | 19 s |
| Meshed by its shape: 45 steps around a full turn, no side above 2 in | 28,506 | 9 s | 14 s |
| Sides of 1/12 wavelength at 10 GHz | 556,668 | 158 s | 82 s |

Of the 82 s, 49 are spent once on reading the mesh, and 5 to 7 s at each frequency on the triangles that Full wave makes from it (1 s from the other two meshes).

**So mesh by shape, not by wavelength.** Such a mesh passes the limit of 1/250 wavelength up to 6.2 GHz, and Full wave is as accurate from it: at 3 GHz, elevations 0 to 30, 99.3% of the looks within 3 dB, against 99.2% from the CAD export and 99.9% from sides of 1/12 wavelength at 3 GHz, with what is wrong as strong as -48.8, -48.1 and -48.4 dBsm. It was made by gmsh (`PO_full_wave_trial/gm.py` with `MeshSizeMin` 0.02, `MeshSizeMax` 2, `MeshSizeExtendFromBoundary` 1, `MeshSizeFromCurvature` 45). In Coreform Cubit the setting for this is the geometry approximation angle of the scheme TriMesh, the angle between a triangle and the skin it stands for: 4 degrees give 45 steps around a turn. Its default of 15 degrees gives 12, the coarsest case of the tables above, unless the element size is smaller. That is from [its guide](https://coreform.com/cubit_help/latest/mesh_generation/meshing_schemes/traditional/trimesh.htm); it was not tried here.

## Sides of a twelfth of a wavelength inside Full wave

Would Full wave be better with such triangles in its equations? At 1.5 GHz, all triangles with sides of a twelfth of a wavelength and no finer ones at the edges (`mirrored.py … side=.08333 cuts=0 share=0.01`), against its own, which are larger but finer along sharp edges and at tips:

| | Sides | Unknowns | within 3 dB | 1 dB | largest miss |
|---|---|---|---|---|---|
| Mid wings and tail fins | 1/12 all over | 34,036 | 98.96% | 94.7% | 8.4 dB |
| | Full wave, 1/6 | 12,900 | 99.79% | 97.4% | 7.5 dB |
| Four canards | 1/12 all over | 24,632 | 99.52% | 96.3% | 6.9 dB |
| | Full wave, 1/7.3 | 11,538 | 99.79% | 98.8% | 6.4 dB |
| Finned rocket | 1/12 all over | 25,832 | 100% | 99.9% | 1.1 dB |
| | Full wave, 1/7.9 | 13,224 | 100% | 99.8% | 1.2 dB |

So no: four to seven times the memory for the same or a little less accuracy, and a PC with 32 GB would reach about 2 GHz with these vehicles instead of 4.5 to 6. What counts is the finer row along the edges.

## Scripts

- `../UPD-280/other_meshers.py make FOLDER codex 3 delaunay`: a row of the table, with any of gmsh's methods; `../UPD-280/at_the_number.py` solves such meshes in Full wave and `../UPD-280/at_the_number_table.py` compares them.
- `by_frequency/uneven_triangles.py`: PO by itself on the round body, its flat triangles against the true shape.
- `by_frequency/meshes.py codex 26 FOLDER size=1.25`: a row of the first table, `by_frequency/round_fins.py 26 FOLDER smallest=.1`: with rounded fin edges. Then `by_frequency/solve.py CHECKOUT 3 FOLDER/codex_26.exo F.npz` (with `nose=1.4+65j body=1.4+65j` for a coating) and `apart.py floor=-40 references/codex_3.npz F.npz`.
- `by_frequency/round_po.py mesh|exact|po`: PO on the round body against GHOST.
- `mirrored.py CHECKOUT drawings/few_sides/codex_12.npy 3 side=.22 out=F.npz`, then `apart.py floor=-40 references/codex_3.npz F.npz`: Full wave from a drawing with few sides. `codex` is the finned rocket, `cruciform` the one with mid wings and tail fins; `PO_full_wave_trial/cad.py NAME SIDES OUT.npy` makes others.
- `po_few_sides.py CHECKOUT codex|cruciform`: the same for PO.
- `mesh_limit/rounded_box.py CHECKOUT looks 3,10|looks 3 full|number`: how many steps rounded edges need, in PO and in Full wave, and what number they get.
- `mesh_limit/flat_sides.py CHECKOUT`: the number for bodies that really have flat sides, meshed more and more finely.
- `mesh_limit/says.py CHECKOUT`: up to which frequency a checkout calls 30 shapes fine enough; `mesh_limit/mesh_limit.diff`: the trial.
