# How fine does a mesh have to be?

2027-01-01, on three questions of the owner: does one mesh for the highest frequency serve all frequencies, is a mesh with sides of a twelfth of a wavelength too fine, and how fine does it have to be for each frequency? Measured on `main` 4b2e81a6, bare metal, elevations 0 to 30, 181 azimuths, VV and HH, looks above -40 dBsm.

**One mesh serves every frequency, and its triangles need no size in wavelengths.** Full wave makes triangles of its own for each frequency, PO integrates each flat triangle whatever its size. The mesh only has to follow the shape.

## How fine, by frequency

Two settings of the scheme TriMesh in Coreform Cubit, the size and the geometry approximation angle (the angle between a triangle and the skin it stands for). Go by the highest frequency of the run. Blocks change nothing here.

| Highest frequency | Size | Angle | Edges around a rim up to 10 in across | Triangles, finned rocket 96 in long | with sides of 1/12 wavelength |
|---|---|---|---|---|---|
| 1 GHz | 2 in | 12° | 15 | 3,610 | 5,936 |
| 2 GHz | 1.5 in | 9° | 20 | 5,828 | 23,002 |
| 3 GHz | 1.25 in | 7° | 26 | 9,046 | 51,130 |
| 4 GHz | 1 in | 6° | 30 | 11,850 | 90,216 |
| 6 GHz | 0.9 in | 5° | 36 | 16,554 | 201,530 |
| 10 GHz | 0.7 in | 4° | 45 | 24,890 | 556,668 |
| 18 GHz | 0.5 in | 3° | 60 | 42,498 | about 1.8 million |

![The rear of the rocket for 1, 3 and 10 GHz, meshed by the table and with sides of a twelfth of a wavelength](mesh_by_frequency.png)

Size and angle both follow the square root of the frequency. Together they keep the flats within 1/97 of a wavelength of a cylinder of any radius: below about 5 in the angle decides, above it the size. On a wider body the size gives the number of edges: the circumference over the size. The counts are from gmsh with a smallest size of 0.1 in.

**Full wave**, from meshes with the blocks nose, body and fins, against much finer solutions:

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

So finer than the table brings nothing more for PO alone either, but coarser does cost: on a plain round body PO is good enough for the mesh to matter. On finned vehicles its other errors hide it, see below. With "Solve the round body with GHOST" one row further down the table still helps a plain round body. The reason is PO's own error on a mesher's uneven triangles. The check box takes PO's round body away as even strips, so that error stays in the sum: GHOST's exact field plus PO from 5° less PO from 2° gives 91.0%, as the check box does. GHOST's outline is not the cause: between its points it lies within 0.0004 in of the true curve on average, also with 8°.

**Small rounded edges need a smallest size.** A mesher's triangles have even sides, so a small angle makes tens of thousands of needless ones along a thin rounded edge. The same rocket with half-round front edges on its fins (radius 0.1 in), 7°: 48,194 triangles with a smallest size of 0.02 in, 13,762 with 0.1 in, which leaves three steps around the edge. In Full wave at 3 GHz 99.9% of the looks from the two are within 3 dB of each other and 97.2% within 1 dB. So set the smallest size to the radius of the smallest rounded fin edge, or to half the radius of the smallest fillet, whose quarter turn is only half as long: either gets three steps that way, as GRIM's guide asks for. 0.1 in serves a body without rounded edges.

How much the steps matter in PO: on a box of 8 x 16 x 20 in with its long edges rounded, two steps instead of twelve moved single looks above -40 dBsm by at most 0.4, 1.1 and 1.8 dB with radii of 0.1, 0.25 and 0.5 in at 3 GHz, and by 0.8, 2.1 and 3.5 dB at 10 GHz. Three steps moved them by 0.3, 0.3 and 1.1 dB, and by 0.3, 2.4 and 1.8 dB. In Full wave at 3 GHz two steps moved them by 1.4, 1.1 and 2.1 dB, three by 1.9, 2.9 and 1.4 dB, and a single one by up to 15.4 dB.

**What too many triangles cost:** reading the mesh takes 1 s for 28,506 triangles, 7 s for 102,126 and 49 s for 556,668, once per run. PO at 10 GHz takes 8 s for 361 looks with 27,142 triangles and 29 s with 100,518. Full wave makes its own triangles: at 3 GHz it took 36 s from the 13,762 triangles with rounded fins and 38 s from the 48,194. So up to about 50,000 triangles next to nothing is lost.

In Cubit, for 10 GHz, by [its guide](https://coreform.com/cubit_help/latest/mesh_generation/meshing_schemes/traditional/trimesh.htm) (not tried here):

```
surface all size 0.7
surface all scheme trimesh geometry approximation angle 4 minimum size 0.1
mesh surface all
block 1 add surface 1 to 6
block 1 name "nose"
export mesh "rocket.exo" overwrite
```

Run at 1.5, 3 and 10 GHz. The other rows follow from the same rule. The row with 9,046 triangles was made with exactly the settings of the table; the other test meshes had sides of up to 2 in and a smallest size of 0.02 in.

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

**A limit of 1/100 fits.** Full wave right at it, finned rocket, bare. The distance is the tab's own measure, in wavelengths:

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

With "Solve the round body with GHOST" the plain round body has 90.9% there, see above. On the finned rocket the mesh makes no difference with the check box: 54.2, 54.5, 54.8, 54.4 and 54.1% within 3 dB of full wave at 3 GHz from 13, 17, 20, 26 and 45 edges. So one number serves PO, the check box and Full wave.

**A new constant alone would be wrong.** Four things have to change with it:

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

The meshes of the table read 1.8, 3.2, 5.4, 7.2, 10.4, 16.2 and 28.8 GHz on the finned rocket, and 1.5, 2.7, 4.3, 6.0, 8.0, 13 and 24 GHz on the width of body that suits the table worst, about 10 in across. So on a round body whoever follows the table reads no lower number than the row, and mostly a higher one. On a body with flat sides the rounded edges are all the round skin there is, and there the smallest size decides. The box above, meshed by the row for 10 GHz, reads 68, 27, 13.6 and 6.9 GHz with fillets of 0.1, 0.25, 0.5 and 1 in and half of that as the smallest size. So where the tab reads less than the frequency that the mesh is for, halve the smallest size: the fillets of 1 in then read 17.5 GHz. Meshes with sides of a twelfth of a wavelength pass with a wide margin: those for 1, 2 and 3 GHz read 5, 20 and 47 GHz.

What stays wrong, the last two lines of the table: twisted bevel faces that a CAD export draws with two triangles each read too low (from a mesh with many triangles they are right), and a small part that is drawn much coarser than the rest is overlooked, as it is less than 5% of the round skin. Bends of more than 50 degrees count as real edges: a tube with 6 or 7 sides, or a half-round edge in three steps. A model that was itself drawn with flat sides and then meshed finely counts as a body with flat sides.

`MeshShape.sag` itself also decides on joints, shadows and edges. The trial leaves it alone, so no computed field changes. Reading a mesh takes a little longer: 2.25 instead of 2.07 s for 42,498 triangles.

In the tab the number fits behind the size: "12.9 × 60 × 12.9 in, good to 18 GHz". The side stays as wide as it is, 470 px. A longer text, such as "fine enough up to 18 GHz", widens it to 513.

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

**So mesh by shape, not by wavelength.** Such a mesh passes even a limit of 1/100 wavelength up to 16 GHz, and Full wave is as accurate from it: at 3 GHz, elevations 0 to 30, 99.3% of the looks within 3 dB, against 99.2% from the CAD export and 99.9% from sides of 1/12 wavelength at 3 GHz, with what is wrong as strong as -48.8, -48.1 and -48.4 dBsm. It was made by gmsh (`PO_full_wave_trial/gm.py` with `MeshSizeMin` 0.02, `MeshSizeMax` 2, `MeshSizeExtendFromBoundary` 1, `MeshSizeFromCurvature` 45). In Coreform Cubit the setting for this is the geometry approximation angle of the scheme TriMesh, the angle between a triangle and the skin it stands for: 4 degrees give 45 steps around a turn. Its default of 15 degrees gives 12, the coarsest case of the first table, unless the element size is smaller. That is from [its guide](https://coreform.com/cubit_help/latest/mesh_generation/meshing_schemes/traditional/trimesh.htm); it was not tried here.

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

- `by_frequency/meshes.py codex 26 FOLDER size=1.25`: a row of the first table, `by_frequency/round_fins.py 26 FOLDER smallest=.1`: with rounded fin edges. Then `by_frequency/solve.py CHECKOUT 3 FOLDER/codex_26.exo F.npz` (with `nose=1.4+65j body=1.4+65j` for a coating) and `apart.py floor=-40 references/codex_3.npz F.npz`.
- `by_frequency/round_po.py mesh|exact|po`: PO on the round body against GHOST.
- `mirrored.py CHECKOUT drawings/few_sides/codex_12.npy 3 side=.22 out=F.npz`, then `apart.py floor=-40 references/codex_3.npz F.npz`: Full wave from a drawing with few sides. `codex` is the finned rocket, `cruciform` the one with mid wings and tail fins; `PO_full_wave_trial/cad.py NAME SIDES OUT.npy` makes others.
- `po_few_sides.py CHECKOUT codex|cruciform`: the same for PO.
- `mesh_limit/rounded_box.py CHECKOUT looks 3,10|looks 3 full|number`: how many steps rounded edges need, in PO and in Full wave, and what number they get.
- `mesh_limit/flat_sides.py CHECKOUT`: the number for bodies that really have flat sides, meshed more and more finely.
- `mesh_limit/says.py CHECKOUT`: up to which frequency a checkout calls 30 shapes fine enough; `mesh_limit/mesh_limit.diff`: the trial.
