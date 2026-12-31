# UPD-273, Assembly: fasteners from GHOST on curved skins

GHOST session, commits `7d840d57`, `3692776d` and `9252c8a5`, and `0e60f4b7` as the revision ([submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8242061664), [revision](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8245452003)). Reviewed on 2026-12-31, on `main` with UPD-271 and 272.

**Result: right, after one return.** Assembly now corrects a file from GHOST's run "Fastener in a flat skin" by itself for the bend of the skin at the place where it puts it.
**Small fasteners on metal spheres and tubes: 93 to 100% of the looks are within 3 dB, before 25 to 100%. Seen from the nose on slim noses: V 60 to 85%, H 77 to 96%.**
**Its limit is a fastener wide against its nose.** A real button head, 0.375 in wide, in the middle of a round nose is within 2 dB on noses 6 in wide or more and within 3.5 dB at 3 in, but up to 11 dB too strong at 1 in. The guide says so: on such noses solve nose and head together in GHOST.

The first version went back because looks from the nose at slim noses were worse with it than with no correction. The revision takes over [the review's patch](../curved_skins/twist_and_slim_noses.diff) and adds the same for paint and coatings.

## How it was checked

With [exact answers](../curved_skins/README.md) that were written without looking at the update: a very small metal half sphere on a sphere, on an endless cylinder, and anywhere on a round body with a nose, an edge or a rear end. They were checked once more against a full-wave solution that shares no code with GRIM, GHOST or them: a whole cone of 15 degrees with a tube, with and without a real half sphere of 0.05 wavelengths, one wavelength behind the bend. All looks within 20 dB of the strongest agree within 1 dB.

"Within 3 dB" is the share of single looks above the fastener's own horizon and within 20 dB of the strongest one. Two numbers: E in the plane of the look and the skin's normal (V, the stronger one near the horizon) / E square to it (H). All at 10 GHz on bare metal if nothing else is said. On bare metal the revision gives the same as the review's patch, to 1e-15 on 50 sets of places and directions, so those tables hold for both.

## Spheres and tubes, bare metal

| Body | No correction | First version | Now |
| --- | --- | --- | --- |
| Sphere, radius 13 mm (nose 1 in wide) | 100 / 30% | 71 / 100% | 100 / 100% |
| Sphere, 19 mm | 93 / 36% | 100 / 100% | 100 / 100% |
| Sphere, 25 mm | 76 / 41% | 100 / 100% | 100 / 100% |
| Spheres, 38 to 600 mm | 72 to 83 / 45 to 73% | 100 / 100% | 100 / 100% |
| Cylinder, 38 mm, looks around it | 34 / 25% | 100 / 100% | 100 / 100% |
| the same at a slant | 80 / 59% | 100 / 73% | 100 / 100% |
| the same along it | 98 / 88% | 88 / 88% | 100 / 93% |
| Cylinder, 76 mm, around it | 39 / 31% | 100 / 100% | 100 / 100% |
| the same at a slant | 82 / 66% | 100 / 78% | 100 / 100% |
| the same along it | 100 / 95% | 93 / 93% | 100 / 95% |
| Cylinder, 150 mm, around it | 50 / 39% | 100 / 100% | 100 / 100% |
| the same at a slant | 87 / 73% | 100 / 86% | 100 / 100% |
| the same along it | 100 / 90% | 100 / 90% | 100 / 95% |
| Cylinder, 600 mm, around it | 63 / 51% | 100 / 100% | 100 / 100% |
| the same at a slant | 93 / 84% | 100 / 93% | 100 / 100% |
| the same along it | 100 / 95% | 100 / 100% | 100 / 100% |

## Slim noses, looks from the nose

All looks within 20 degrees of the nose, all places on all bodies together (share within 3 dB, rms difference). A line is one place on one body in one polarization; "worse" means that its share is more than 5 points lower and its rms more than 0.2 dB higher than with no correction.

| Bodies | No correction | First version | Now |
| --- | --- | --- | --- |
| 14 bodies with which the numbers of the correction were chosen, V | 59.7%, 4.1 dB | **46.8%, 4.6 dB** | 84.9%, 2.3 dB |
| H | 77.3%, 2.8 dB | 84.3%, 2.2 dB | 95.7%, 1.5 dB |
| lines that are worse, of 178 | | **93** | 1 |
| 6 bodies not used for that, V | 64.7%, 3.6 dB | **45.6%, 4.3 dB** | 89.2%, 2.1 dB |
| H | 81.6%, 2.2 dB | 87.1%, 2.1 dB | 100.0%, 1.2 dB |
| lines that are worse, of 68 | | **38** | 0 |

Over all looks above the horizon, on 5 and 6 bodies: V 76.9 and 78.5% with no correction, 72.4 and 72.7% with the first version, 91.6 and 93.7% now; H 70.8 and 72.1%, 96.4 and 96.5%, 96.4 and 97.7%. Worse lines 14 of 60 and 19 of 62, now none.

Single bodies, looks within 20 degrees of the nose, V / H, least to most over the places:

| Body | No correction | First version | Now |
| --- | --- | --- | --- |
| Cone of 15 degrees, radius 38 mm: on it | 41 to 56 / 100% | 27 to 34 / 95 to 98% | 64 to 83 / 100% |
| behind it | 81 to 90 / 53 to 89% | 23 to 33 / 42 to 88% | 82 to 100 / 100% |
| Cone of 10 degrees, 76 mm: on it | 37 to 56 / 100% | 18 to 42 / 83 to 90% | 69 to 88 / 100% |
| behind it | 82 to 92 / 44 to 93% | 39 to 59 / 50 to 92% | 77 to 94 / 100% |
| Cone of 15 degrees, 100 mm, 3 GHz: on it | 36 to 67 / 100% | 18 to 37 / 91 to 93% | 61 to 100 / 100% |
| behind it | 81 to 82 / 90 to 100% | 13 to 16 / 34 to 48% | 76 to 84 / 100% |
| Cone of 30 degrees, 38 mm: on it | 59 to 83 / 98 to 100% | 45 to 72 / 84 to 100% | 70 to 100 / 98 to 100% |
| behind it | 20 to 68 / 2 to 12% | 64 to 95 / 100% | 88 to 100 / 87 to 100% |
| Cone of 12 degrees, 200 mm: on it | 49 to 100 / 100% | 31 to 100 / 88 to 100% | 82 to 100 / 100% |
| behind it | 19 to 43 / 13 to 52% | 99 to 100 / 99 to 100% | 81 to 100 / 98 to 100% |
| Ogive, 38 mm, 304 mm long: on it | 45 to 68 / 96 to 100% | 13 to 20 / 57 to 91% | 78 to 92 / 100% |
| behind it | 66 / 72% | 13 / 70% | 100 / 100% |
| not used: cone of 12 degrees, 50 mm: on it | 40 to 50 / 100% | 24 to 34 / 89 to 93% | 73 to 82 / 100% |
| behind it | 85 to 92 / 54 to 88% | 29 to 39 / 43 to 88% | 80 to 99 / 100% |
| not used: ogive, 76 mm, 456 mm long, 6 GHz: on it | 47 to 80 / 98 to 100% | 23 to 27 / 64 to 96% | 85 to 97 / 100% |
| behind it | 75 / 77% | 18 / 75% | 100 / 100% |
| not used: ogive, 127 mm, 600 mm long, 3 GHz: on it | 55 to 80 / 100% | 18 to 40 / 58 to 99% | 80 to 96 / 100% |

Straight from the nose, V, Assembly less exact, median within 2 degrees: one wavelength behind the cone of 15 degrees and 38 mm +1.2 dB with no correction, −4.4 with the first version, +0.7 now; two wavelengths behind the ogive of 304 mm +0.1, −5.0 and +1.6 dB.

**Cause.** For V, any bend took 6 dB off the return at the horizon, however slight the bend was. That is right where the skin turns away as on a cylinder, or on a sphere that is large against the wavelength. On a slim round nose the wave closes in around the body from the sides, which makes the field on the skin stronger, by up to 3 dB both ways on the nose and another 1 to 2 dB along the tube behind it.

## Coatings

The small half sphere on coated bodies, impedance over 377 ohm: 0.05j, 0.1, 0.1j, 0.1+0.2j, 0.5 and 0.3−0.3j on spheres and cylinders of 50 and 150 mm radius (12 cases each, all looks above the horizon; share within 3 dB, V / H, least to most, and the largest difference):

| | No correction | First version | Now |
| --- | --- | --- | --- |
| Spheres | 53 to 95 / 46 to 61%, 53 dB | 100 / 100%, 2.1 dB | 100 / 100%, 1.8 dB |
| Cylinders, looks around them | 36 to 90 / 25 to 39%, 53 dB | 100 / 100%, 1.9 dB | 100 / 100%, 1.9 dB |
| at a slant | 70 to 100 / 63 to 88%, 33 dB | 100 / 78 to 100%, 16 dB | 100 / 80 to 100%, 17 dB |
| along them | 88 to 100 / 83 to 100%, 41 dB | 95 to 100 / 83 to 100%, 37 dB | 98 to 100 / 83 to 100%, 35 dB |

What is left at a slant and along them is H low above skins with 0.1j and 0.1+0.2j. On the cylinder of 150 mm with 0.1j its share falls from 87 to 80%, while its phase is right now (before 54 to 68 degrees off).

Coated slim noses, looks within 20 degrees of the nose (cone of 15 degrees and 38 mm with 0.1+0.2j, 0.3−0.3j and 0.5, ogive of 50 mm with 0.1+0.2j): V 34.5% with no correction, 64.3% with the first version, 80.9% now; H 43.9, 80.8 and 88.8%. One place got worse, half a wavelength behind the bend of the cone with 0.1+0.2j: 94 / 100 to 61 / 69% (14 / 3% with no correction).

## Real fasteners

**A button head in the middle of a round nose** with a tube behind it: 0.375 in wide, 0.1 in high, against GHOST's solution of nose and head together ([head_on_nose.py](head_on_nose.py)). The skin falls away under the head, so each cell has two numbers: the head on the very top of the nose with a wall down to the skin, and the head with its rim on the skin. Largest difference from straight on down to 1 degree above the skin:

| Width of the nose | V, no correction | V, first version | V, now | H, no correction | H, both versions |
| --- | --- | --- | --- | --- | --- |
| 12 in | 6.0, 6.5 dB | 0.2, 0.7 dB | 0.7, 1.1 dB | 38, 37 dB | 1.1, 1.3 dB |
| 6 in | 5.9, 6.8 dB | 0.3, 1.0 dB | 1.0, 1.9 dB | 42, 41 dB | 0.8, 1.5 dB |
| 3 in | 5.8, 7.6 dB | 0.6, 1.8 dB | 1.8, 3.5 dB | 47, 45 dB | 0.5, 1.5 dB |
| 1.5 in | 5.7, 9.0 dB | 1.4, 3.6 dB | 3.5, 6.8 dB | 54, 50 dB | 3.7, 2.8 dB |
| 1 in | 6.4, 11.4 dB | 1.7, 5.9 dB | 5.6, 10.6 dB | 59, 52 dB | 5.8, 4.6 dB |

With the head on top, V agrees with the table in the guide within 1 dB; H comes out up to 3.6 dB better here. On the small noses the first version was closer. That was luck, as a very small part on the same noses shows, in the middle, 30 and 60 degrees from it (exact answer, V / H, least of the three places; [near_ends.py](../curved_skins/near_ends.py) `round:RADIUS`):

| Width of the nose | No correction | First version | Now |
| --- | --- | --- | --- |
| 1 in | 95 / 48% | 89 / 95% | 99 / 95% |
| 1.5 in | 93 / 56% | 96 / 96% | 100 / 96% |
| 3 in | 86 / 67% | 100 / 100% | 100 / 100% |
| 6 in | 86 / 74% | 100 / 100% | 100 / 100% |

In the middle of the 1 in nose, low above the skin, the first version is 3 to 4 dB too weak and the revision 1 to 2 dB too strong. What is left with the real head comes from its size: with its rim on the skin it is 4 dB too strong straight on too, where nothing is corrected.

On spheres against GHOST's solution of both together, on Windows (typical and largest difference at elevation 0):

| Fastener | Sphere | V | H |
| --- | --- | --- | --- |
| Metal half sphere, 0.1 wavelengths high | 2 wavelengths | 0.6, 1.1 dB | 0.8, 1.8 dB |
| Metal rivet with a drive hole and an open gap | 2 wavelengths | 2.1, 2.5 dB | 3.0, 3.2 dB |
| the same | 4 wavelengths | 1.1, 1.3 dB | 1.6, 1.9 dB |
| Rivet under a coating | 2 wavelengths | 0.2, 1.4 dB | 0.9, 3.7 dB |

The rivet on the smaller sphere reads 2 to 3 dB too weak at every look, also straight on (2.5 dB), where no correction acts: a rivet solved in a flat skin doesn't fit so small a sphere.

## Bodies that aren't round, edges, fins and other solids beside the fastener

[any_shape.py](../curved_skins/any_shape.py): a small half sphere on bodies of about 3 wavelengths, against a full-wave solution of the body that I wrote for these reviews (not part of GRIM). On the short tube it agrees with the round-body currents within 0.6 dB. Share of all looks within 3 dB, VV / HH about the body's long axis:

| Place | No correction | First version | Now |
| --- | --- | --- | --- |
| Short tube, on its side | 49 / 40% | 42 / 99% | 86 / 57% |
| Tube with a pod, beside the pod | 45 / 26% | 40 / 67% | 73 / 44% |
| Tube with fins, between two fins | 39 / 20% | 39 / 23% | 41 / 18% |
| Half round, on top | 45 / 31% | 30 / 69% | 79 / 39% |
| on the flat beside it | 28 / 36% | 32 / 46% | 39 / 44% |
| Oval, on its blunt side | 13 / 31% | 20 / 71% | 51 / 50% |
| on its flat side | 63 / 58% | 73 / 80% | 83 / 78% |
| Box, middle of a face | 62 / 44% | 64 / 50% | 64 / 49% |
| 0.25 wavelengths from its edge | 60 / 35% | 64 / 44% | 71 / 45% |
| 0.5 wavelengths from its edge | 53 / 46% | 57 / 53% | 62 / 53% |
| Thick block, middle | 68 / 34% | 79 / 37% | 77 / 38% |
| 0.25 wavelengths from its edge | 69 / 40% | 69 / 47% | 78 / 47% |
| Channel, on its floor | 36 / 40% | 36 / 37% | 39 / 35% |
| on the rim beside it | 50 / 14% | 47 / 18% | 55 / 18% |

VV and HH together it is as good as no correction or better, but for the floor of the channel (2 points less). In one polarization alone it loses at most 5 points (HH on that floor) and 2 (HH between two fins).

On the flat round end of a tube of 15, 30 and 61 mm radius, near its middle and beside its edge, both versions are alike: V within 10 degrees above the skin 4 to 5 dB too strong, with no correction 8 to 10 dB.

## Nothing else changes

- 228 random vehicles with other parts, for each version other ones: every build the same as in `main`.
- GHOST's files of a bare and of a coated fastener: the levels are the same (bare bit for bit, coated to 3e-16). The only new entry is the skin's impedance.
- [in_the_tab.py](in_the_tab.py): the window, a script, and the vehicle saved and opened again build the same. The window shows no new control and no warning, only "Corrected for the curve of the skin: FILE." under "Notes for the record".
- [same_ways.py](same_ways.py): the same vehicle described in other ways (moved, turned, mirrored, in inches, in a folder, two copies, open mesh, uneven meshes, the outline of a body from GHOST in place of a mesh) gives the same within 0.8 dB. A round part turned about its own axis changes by at most 0.12 dB (first version 1.0). Around a tube, a coarse mesh of 24 sides costs up to 2.2 dB, one of 48 sides 0.5 dB.
- The complete tests: 128 of 128 files on Linux, all on Windows. The new tests also on Python 3.13. Random use of the window, 2,349 actions on Windows and 1,558 on Linux: no error.

## How it works

1. The bends are measured on the body's mesh, or on the outline of a body from GHOST, in 16 directions around the fastener, beginning with the one along which the skin bends least. V and H follow the creeping wave's known functions for that bend and the skin's impedance.
2. **Slim noses.** V's change is multiplied by `max(0, 1 − 2/(k·blunt))`. `blunt` is the turn of the skin ahead, in radians, over the bend of the skin across the way. A skin that isn't round across the way keeps the full change.
3. **Looks at a slant to a tube or a cone.** There the creeping wave twists, which bends it more and mixes the two polarizations (P. H. Pathak, N. Wang, W. D. Burnside and R. G. Kouyoumjian, "A uniform GTD solution for the radiation from sources on a convex surface", 1981). A coating mixes them less, by as much as it weakens V.

## What stays

- Within about two wavelengths of a flat end, and on short thin tubes, H is up to 6 dB too strong 20 to 30 degrees off the axis and low. Right behind a flat end V stays 3 to 4 dB too strong for looks from that end (9 to 10 dB with no correction).
- On slim cones before the bend V is within 3 dB at 61 to 100% of the looks. H at 2 degrees above the skin is 3 dB too strong there (37 dB down).
- One of the 178 lines is still worse than with no correction: V half a wavelength behind the cone of 10 degrees, 86 to 77%.
- **Time.** A build with 200 fasteners, 361 × 31 looks and 21 frequencies takes 50 s, before 17 s: every copy is now computed by itself.
- A slight crease reads like a steady bend: 15 degrees half a wavelength ahead, on a body that is flat across the way, −5.9 dB at 1 degree above the skin, exactly −4.3 dB.
