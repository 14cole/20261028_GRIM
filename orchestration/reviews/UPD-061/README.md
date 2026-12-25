# UPD-061: Exodus meshes from Cubit, and a material for each block of the body

State: the files are read right and the levels are right. It waits for the points of the PO Solver tab (`../UPD-063`), because all ten Assembly updates are merged together.

All scripts take the checkout as their first argument.

| Script | What it checks | Result |
|---|---|---|
| `exodus_files.py` | Bodies drawn by lot, cut into hexes, wedges, tetrahedra, pyramids, triangles or quads, straight or curved, with blocks by lot. The volume, the area of each block and a closed skin must come out. Written by SciPy, and by the netCDF library in its five forms. Then broken files | Right for 700 files from SciPy and 140 from the netCDF library, on Windows for 400 |
| `several_coatings.py` | One body with two to four materials, from the Exodus file to the finished response, against exact solutions | 32 prisms: largest error 0.7 dB, middle one 0.15 dB. Round bodies: within 1.1 dB, but for the cases below |
| `facet_files.py` | Facet files with material numbers, in the ways that Cubit and older programs write them | Right |

Round bodies with two coatings against the exact solver for them, average levels:

- Within 30 degrees of the nose up to 4.3 dB off, as for bodies with one coating. The tab and the guide say so.
- A double cone reads 1.7 dB too high in VV between 75 and 105 degrees. The submission's own tables allow about 1 dB there.

`h5py`, which reads the HDF5 form of these files, goes into `requirements.txt`. The owner decided that in the Assembly session on 2026-12-25.

Not checked: a file that Coreform Cubit itself wrote. Real files of the Exodus library's own examples open.
