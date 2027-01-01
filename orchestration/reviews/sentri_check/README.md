# A test vehicle for SENTRi

**State: both meshes and GRIM's result sent to the user on 2027-01-01. Waits for SENTRi's result.**

On 2027-01-01 the user asked for a mesh of a test vehicle to solve in SENTRi. Its purpose: GRIM's **Full wave** has been
compared with exact solutions of round bodies, with my own finer triangles and with two other solvers, but never with
SENTRi.

## The vehicle

A round body 84 in long and 6 in across with a half sphere as its nose and a flat base, four canards and four tail fins
with sharp front and rear edges: `canards` of `accuracy_goal/drawings`, the smallest of the four test vehicles. One
closed skin of bare metal, normals outward, in inches, nose along +y, up along +z. The sides x = 0 and z = 0 are mirror
planes, so the left and the right side have the same levels, and VH is 0 at elevation 0.

Five blocks of three-node triangles, 1 nose, 2 body, 3 canards, 4 fins, 5 base, of the type `TRISHELL3` that Cubit gives to triangles on surfaces.

| File | Triangles | Nodes | Sides of triangles | Mesh for |
| --- | --- | --- | --- | --- |
| `canards_up_to_1.5GHz.exo` | 22,712 | 11,358 | 34,068 | 1 to 1.5 GHz |
| `canards_up_to_3GHz.exo` | 64,704 | 32,354 | 97,056 | 1 to 3 GHz |

Sides of 1/12 wavelength at the highest frequency, 1/30 along the sharp edges, and finer at the narrow tips of the fins.

![The mesh up to 1.5 GHz](mesh.png)

## What to run

- Units inches, all five blocks metal (PEC), free space, monostatic, all four polarizations.
- Theta 90 and 70 (elevations 0 and 20).
- Phi 90 to 270 in steps of 1 degree: 90 is the nose, 180 the side, 270 the tail. The other side is the same.
- 1 and 1.5 GHz with the first file. 2 and 3 GHz with the second one, if the computer can take it.

## How to compare

`canards_GRIM_full_wave.grim` is GRIM's own result: **Full wave** as in `main` on 2027-01-01, from the larger mesh at 1,
1.5, 2 and 3 GHz, azimuth 0 to 360 in steps of 1 degree, elevations 0 and 20. Against my finest triangles, looks above
-40 dBsm within 3 dB (within 1 dB): 99.6 (97.8)% at 1.5 GHz and 99.6 (96.0)% at 3 GHz. The largest misses, 11.4 and
11.0 dB, are single looks in narrow nulls, at -39.8 and -34.8 dBsm.

In GRIM: load both files in **Plotting**, select SENTRi's and press **Dataset Operations**, then **SENTRi El→GRIM**. Select the
new dataset and GRIM's, one polarization, one frequency, one elevation and all azimuths, and press **RF Compare**. Tried
with a stand-in for SENTRi's file (`canards_GRIM_full_wave.grim` written in SENTRi's layout with 0.5 dB added): the
window reports -0.50 dB and a peak shift of 0.

Or `compare.py CHECKOUT SENTRI_RESULT canards_GRIM_full_wave.grim OUT_FOLDER`: every look, with the pictures over azimuth.

## What was checked

- **The files:** the Exodus library's own reader (as part of VTK), netCDF4 and GRIM read the same five blocks. Every side belongs to two triangles, and all triangles are the same way round, outward. The volume is 0.6% (1.5 GHz) and 0.15% (3 GHz) below that of the exact shape.
- **Fine enough at 1.5 GHz:** solved on the very triangles of the first file, with the electric field equation alone, as a solver does that computes on the triangles it is given ([`direct.py`](direct.py)). Against my finest triangles ([`accuracy_goal/references`](../accuracy_goal/references)), 724 looks above -40 dBsm at elevations 0 and 20: all within 3 dB, 99.4% within 1 dB, 98.5% within 0.5 dB, most 2.4 dB at a look of -34 dBsm. Without the finer triangles along the sharp edges it is 99.6% within 3 dB and 97.2% within 1 dB, most 6.8 dB; with sides of 1/10 in place of 1/12 wavelength 100 and 98.8%, most 2.9 dB.
- **Fine enough at 3 GHz:** the second file, solved in the same way with 99,084 unknowns. Of 720 looks above -40 dBsm all are within 3 dB of my finest triangles, 99.7% within 1 dB, 98.8% within 0.5 dB, most 1.5 dB at a look of -26.8 dBsm. GRIM's **Full wave**, which makes its own triangles, is within 3 dB of this solution at 99.3% of the looks and within 1 dB at 96.5%.
- **Not checked:** SENTRi itself. It can't run here, and no public page that I found says which element types or units it takes.

## Scripts

- `mesh.py` makes the meshes, `picture.py` the picture.
- `direct.py` solves the vehicle on the very triangles of a mesh, `by_grim.py` with **Full wave** as the tab does.
- `compare.py` compares a result of SENTRi with GRIM's.
