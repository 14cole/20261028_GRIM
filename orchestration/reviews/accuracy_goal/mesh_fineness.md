# How fine does a mesh have to be?

2027-01-01, on two questions of the owner: does one mesh for the highest frequency serve all frequencies, and is a mesh with sides of a twelfth of a wavelength too fine? Measured on `main` 4b2e81a6, bare metal, elevations 0 to 30, 181 azimuths, VV and HH, looks above -40 dBsm.

**One mesh serves every frequency, and its triangles need no size in wavelengths.** Full wave makes triangles of its own for each frequency, PO integrates each flat triangle whatever its size. The mesh only has to follow the shape.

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

**The tab's hint is too generous for Full wave.** `MeshShape.coarse_above_ghz` allows 1/16 of a wavelength on all but 5% of the skin. It calls the two drawings with 12 sides good to 5.4 and 6.2 GHz. A limit of about 1/100 would fit these numbers. Meshes with sides of a tenth to a twelfth of a wavelength pass it with a wide margin (5 to 15 times the frequency that they were made for).

**For PO alone it can stay as it is.** Single looks move with the drawing (by up to 20 dB from 12 to 48 sides), but PO comes no closer to full wave with a finer one:

| Flat sides, 3 GHz | 12 | 16 | 24 | 48 |
|---|---|---|---|---|
| Finned rocket, PO within 3 dB of full wave | 49.2% | 50.1% | 51.0% | 49.8% |
| Mid wings and tail fins | 44.0% | 45.7% | 44.7% | 45.4% |

"Solve the round body with GHOST" was not measured here.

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

- `mirrored.py CHECKOUT drawings/few_sides/codex_12.npy 3 side=.22 out=F.npz`, then `apart.py floor=-40 references/codex_3.npz F.npz`: Full wave from a drawing with few sides. `codex` is the finned rocket, `cruciform` the one with mid wings and tail fins; `PO_full_wave_trial/cad.py NAME SIDES OUT.npy` makes others.
- `po_few_sides.py CHECKOUT codex|cruciform`: the same for PO.
