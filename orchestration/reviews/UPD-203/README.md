# UPD-203, GHOST: round bodies of foam-like material, and a saved frequency survives a full disk

It corrects findings 1 and 5 of the Codex review of GHOST. The orchestrator repeated both first.

[Submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8181065090), `b50fefd8`.

**State: approved.**

## Finding 1, repeated

The reference is a volume solver of my own (dipoles on a grid, nothing from GHOST). For spheres of permittivity 1.05 and 1.2 it is 0.1 to 0.3% of the peak off the exact series. Bodies: a cone, a double cone, a cylinder and an ogive, 1 to 1.4 wavelengths long and 0.7 wide, 1 GHz.

| Permittivity 1.02 and 1.05 | `main` | with the correction |
| --- | --- | --- |
| Checked default | refuses 7 of 8 | refuses 1 of 8 (ogive, 1.02) |
| Unchecked, largest error | 3 to 16% of the peak, up to 14 dB within 30 dB of it | 0.3 to 1.1% of the peak (ogive of 1.02: 1.8%), within 0.4 dB |

The checked results are within 0.5% of the peak and 0.2 dB.

With 16 and 24 cells per wavelength my solver itself is 4 to 5% off for the cone at 0 degrees, because its flat end lies between two cells. The numbers for the cone and the ogive come from 20 and 30 cells.

## The usual bodies

Seven shapes (cone, double cone, cylinder, ogive, needle, sphere, rocket) of bare metal, metal with two coatings, and dielectrics of permittivity 1.2 to 9, one of them magnetic: 56 bodies in both versions, every 5 degrees, checked and unchecked. Changes in dB are those within 30 dB of the peak.

- **Metal:** none, but for the ogive with 0.04 dB (checked) and 0.08 dB (unchecked).
- **Coated metal:** at most 0.02 dB (checked) and 0.05 dB (unchecked).
- **Permittivity 2 to 9:** at most 0.05 dB (checked) and 0.09 dB (unchecked).
- **Permittivity 1.2:** up to 0.6 dB (checked) and 1.1 dB (unchecked), more than the 0.05 dB that the submission gives for 1.2 to 4. The new values are the better ones: against my solver the checked cone goes from 0.7 to 0.35% of the peak, and the double cone from 0.9 to 0.45%.
- **Spheres:** the same to 0.02 dB.
- **Run time:** 3% more in all.

Bodies with a surface impedance of 200 or 20 - 60j ohms, four of the shapes: at most 0.002 dB.

The PO tab's example rocket with "Solve the round body with GHOST", 1 and 2 GHz, 61 azimuths, two elevations: at most 0.0001 dB.

## Finding 5

The new test for a full disk fails on `main` and passes with the correction. On a really full small drive the loss didn't happen in 7,600 refused saves, so it is rare.

## Complete checks

- **Windows Server 2025, Python 3.11:** all tests (103 of 103 files), all 14 probes, and random use without an error.
- **Linux:** GHOST's tests of round bodies, kept files, pages and stopping, the tests of the PO Solver and of round bodies in Assembly, and the probes of the solvers: 16 of 16.
- **Recorded numbers:** only the round bodies move, by less than 0.0001% of the peak.

Scripts: [ghost_weak_bodies.py](../../cross_review/results/second_round/scripts/ghost_weak_bodies.py), [ghost_usual_bodies.py](../../cross_review/results/second_round/scripts/ghost_usual_bodies.py), [ghost_full_disk.py](../../cross_review/results/second_round/scripts/ghost_full_disk.py).
