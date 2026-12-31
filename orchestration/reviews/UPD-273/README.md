# UPD-273, Assembly: fasteners from GHOST on curved skins

GHOST session, commits `7d840d57`, `3692776d` and `9252c8a5`, [submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8242061664). Reviewed on 2026-12-31, on `main` with UPD-271 and 272.

**Result: goes back once. It is right on spheres, around cylinders and on large noses, with a large gain there, and it leaves everything else as it was.**
**On and behind slim noses, looks from the nose are worse than with no correction: V reads 4 to 6 dB too weak behind such a nose, before it was within about 2 dB.**
**A trial that corrects this is ready, with its tests: [twist_and_slim_noses.diff](../curved_skins/twist_and_slim_noses.diff). It should go in before the merge, so that results change only once.**

GHOST's run "Fastener in a flat skin" solves a fastener in a flat skin. Assembly now corrects such a file by itself for the bend of the skin at the place where it puts it.

## How it was checked

With [exact answers](../curved_skins/README.md) that were written without looking at the update: a very small metal half sphere on a sphere, on an endless cylinder, and anywhere on a round body with a nose, an edge or a rear end. They were checked once more against a full-wave solution that shares no code with GRIM, GHOST or them: a whole cone of 15 degrees with a tube, with and without a real half sphere of 0.05 wavelengths, one wavelength behind the bend. All looks within 20 dB of the strongest agree within 1 dB.

"Within 3 dB" is the share of single looks above the fastener's own horizon and within 20 dB of the strongest one. Two numbers: E in the plane of the look and the skin's normal (V, the stronger one near the horizon) / E square to it (H). All at 10 GHz on bare metal if nothing else is said.

## What is right

| Body | No correction | UPD-273 | With the trial |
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

Coated spheres of 50 and 150 mm (impedance 0.1+0.2j, 0.5 and 0.3−0.3j over 377 ohm): 100 / 100%. Coated cylinders of the same radii: 100 / 100% for the last two, and for the first 100 / 100% around them, 100 / 84 to 86% at a slant and 95 to 100% along them. The trial leaves coated skins as UPD-273 has them.

Real fasteners from GHOST on spheres against GHOST's solution of both together, UPD-273 on Windows: a button head on a radius of 2 wavelengths and a rivet on one of 4: all looks within 3 dB, also with the trial. The rivet on 2 wavelengths: see "For information".

**Nothing else changes.**

- 228 random vehicles with other parts: every build the same as in `main`.
- GHOST's files of a bare and of a coated fastener: the levels of the bare one are the same bit for bit, those of the coated one to rounding (2e-14). The only new entry is the skin's impedance.
- [in_the_tab.py](in_the_tab.py): the window, a script, and the vehicle saved and opened again build the same. The window shows no new control and no warning, only "Corrected for the curve of the skin: FILE." under "Notes for the record".
- [same_ways.py](same_ways.py): the same vehicle described in other ways (moved, turned, mirrored, in inches, in a folder, two copies, open mesh, coarse and uneven meshes, the outline of a body from GHOST in place of a mesh) gives the same as far as it did before.
  One exception: a round fastener that is turned about its own axis changes by up to 1.0 dB, because the bends are measured in 16 directions from the part's x axis. With the trial 0.12 dB. A coarse mesh of 24 sides costs more with the trial, up to 2.2 dB (0.6 dB with UPD-273, 0.45 with no correction), one of 48 sides 0.5 dB.
- The complete tests on Windows, together with UPD-271 and 272: passed. 2,529 random actions in the window: no error.

## Finding: looks from the nose on slim noses

All looks within 20 degrees of the nose, all places on all bodies together (share within 3 dB, rms difference). A line is one place on one body in one polarization; "worse" means that its share is more than 5 points lower and its rms more than 0.2 dB higher than with no correction.

| Bodies | No correction | UPD-273 | With the trial |
| --- | --- | --- | --- |
| 14 bodies with which the trial's numbers were chosen, V | 59.7%, 4.1 dB | **46.8%, 4.6 dB** | 84.9%, 2.3 dB |
| H | 77.3%, 2.8 dB | 84.3%, 2.2 dB | 95.7%, 1.5 dB |
| lines that are worse, of 178 | | **93** | 1 |
| 6 bodies not used for that, V | 64.7%, 3.6 dB | **45.6%, 4.3 dB** | 89.2%, 2.1 dB |
| H | 81.6%, 2.2 dB | 87.1%, 2.1 dB | 100.0%, 1.2 dB |
| lines that are worse, of 68 | | **38** | 0 |

Over all looks above the horizon, on 5 and 6 bodies: V 76.9 and 78.5% with no correction, 72.4 and 72.7% with UPD-273, 91.6 and 93.7% with the trial; H 70.8 and 72.1%, 96.4 and 96.5%, 96.4 and 97.7%. Worse lines 14 of 60 and 19 of 62, with the trial none.

Single bodies, looks within 20 degrees of the nose, V / H, least to most over the places:

| Body | No correction | UPD-273 | With the trial |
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

Straight from the nose, V, Assembly less exact, median within 2 degrees: one wavelength behind the cone of 15 degrees and 38 mm +1.2 dB with no correction, −4.4 with UPD-273, +0.7 with the trial; two wavelengths behind the ogive of 304 mm +0.1, −5.0 and +1.6 dB.

**Cause.** For V, any bend takes 6 dB off the return at the horizon, however slight the bend is. That is right where the skin turns away as on a cylinder, or on a sphere that is large against the wavelength. On a slim round nose the wave closes in around the body from the sides, which makes the field on the skin stronger, by up to 3 dB both ways on the nose and another 1 to 2 dB along the tube behind it. That is most of what the bend takes. On large noses it is over again: behind a cone of 200 mm and 12 degrees UPD-273 is right.

## The trial

[twist_and_slim_noses.diff](../curved_skins/twist_and_slim_noses.diff) goes on top of `main` + UPD-273. It changes bare metal only; coated skins stay exactly as in UPD-273, because there V weakens along the skin as H does, and both changes made it worse.

1. **Slim noses.** V's change (bent less flat) is multiplied by `max(0, 1 − 2/(k·blunt))`. `blunt` is the turn of the skin ahead, in radians, over the bend of the skin across the way, both measured on the mesh for each direction. The turn is taken at the largest distance at which the skin has fallen by no more than 0.7 of the radius across the way. A skin that isn't round across the way keeps the full change.
2. **Looks at a slant to a tube or a cone.** There the creeping wave twists, which bends it more and mixes the two polarizations (P. H. Pathak, N. Wang, W. D. Burnside and R. G. Kouyoumjian, "A uniform GTD solution for the radiation from sources on a convex surface", 1981). With `κ` the bend toward the look, `τ` half its slope over the angle around the part, `G = τ²/κ`, and `c` the sine of the look's height, the bend that counts is `κ + c²G`; with `Δ = (H_bent − H_flat) − c·(V_bent − V_flat)` the wave V makes `V_bent + cG/κe·Δ` and `−cτ/κe·Δ`, the wave H `H_bent − c²G/κe·Δ` and `−τ/κe·Δ`. A round part gets a small cross-pol that way.
3. **The 16 directions begin at the one along which the skin bends least**, such as the length of a tube, however the part is turned.
4. A least bend of up to 0.02 of the largest counts as none (a tube is straight up to its ends), and the twist is at most what the measured bends allow. Beside edges and fins the bends follow no smooth law.

Its tests are in the diff: 9 in `test_curved_skin.py` (7 before; one held the old rule that nothing changes along a tube, now it is checked against the exact series) and a fastener on a slim nose through Assembly in `test_assembly_features.py`, which fails on UPD-273 with V −3.8 and −3.3 dB at 2 and 5 degrees above the skin. All pass on Python 3.11 and 3.13.

The guides' sentences still hold. The table in the Assembly guide with noses 1 to 12 in wide should be measured again: on small spheres the trial gives more (13 mm radius, V at the horizon −4.3 dB with UPD-273, +0.5 with the trial).

## Bodies that aren't round, edges, fins and other solids beside the fastener

[any_shape.py](../curved_skins/any_shape.py): a small half sphere on bodies of about 3 wavelengths, against a full-wave solution of the body that I wrote for these reviews (not part of GRIM). On the short tube it agrees with the round-body currents within 0.6 dB. Share of all looks within 3 dB, VV / HH about the body's long axis:

| Place | No correction | UPD-273 | With the trial |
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

VV and HH together the trial is as good as no correction or better, but for the floor of the channel (2 points less). In one polarization alone it loses at most 5 points (HH on that floor) and 2 (HH between two fins). UPD-273 loses up to 15 points in VV (half round). On such short bodies the trial's HH is behind UPD-273's, see "What stays".

On the flat round end of a tube of 15, 30 and 61 mm radius, near its middle and beside its edge, UPD-273 and the trial are alike: V within 10 degrees above the skin 8 to 10 dB too strong with no correction, 4 to 5 dB with either.

## What stays, also with the trial

- Within about two wavelengths of a flat end, and on short thin tubes, the twist acts too early, as the wave needs some way along the tube before it has closed in: on the short tube H is up to 6 dB too strong 20 to 30 degrees off the axis and low. UPD-273 has V up to 16 dB too weak there.
- Right behind a flat end V stays 3 to 4 dB too strong for looks from that end (9 to 10 dB with no correction).
- On slim cones before the bend V is within 3 dB at 61 to 100% of the looks. H at 2 degrees above the skin is 3 dB too strong there (37 dB down).
- One of the 178 lines is still worse than with no correction: V half a wavelength behind the cone of 10 degrees, 86 to 77%.
- Coated slim noses are much better with UPD-273 than before (impedance 0.5, half a wavelength behind the cone of 15 degrees: 5 / 3% to 100 / 100%), but only 24 to 69% for V 2 to 4 wavelengths behind it.

## For information

- **Time.** 200 fasteners, 361 × 31 looks, 21 frequencies: 16 s before, 44 s with UPD-273, 51 s with the trial. `main` computes each orientation once and moves the result to all copies that share it. With the bends in the key every copy is computed anew: turning the polarizations, interpolating and correcting. The first two are the same for all copies of one orientation and could be kept.
- **A bare rivet on a sphere of 2 wavelengths radius** against GHOST's full solution: V within 3 dB at 100% of the looks at elevation 0 (60% before), H at 31% (100% before), evenly 2.6 to 3.6 dB too weak. That is not the correction's fault: a rivet solved in a flat skin is 2.5 dB too weak on so small a sphere at every look, also straight on, where no correction acts. Before, the flat skin's excess near the horizon hid it. On 4 wavelengths it is 1.1 to 1.8 dB, and all looks are within 3 dB. With the trial H is within 3 dB at 54% of the looks at elevation 0, V still at 100%.
- **A slight crease** reads like a steady bend: 15 degrees half a wavelength ahead, on a body that is flat across the way, −5.9 dB at 1 degree above the skin, exactly −4.3 dB. Only a lead.

## Still to do after the revision

The complete tests on Linux and Windows, Python 3.13, random use, the 228 random vehicles again, and these tables once more on the new commit.
