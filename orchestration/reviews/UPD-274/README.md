# UPD-274, PO Solver: "Full wave" for whole bodies of bare metal

PO Solver session, commit `81a60a1365c6c89c34c0e5b0bed2734b0d29d033` ([submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8247722761)). Reviewed on 2026-12-31, on `main` with 273 updates.

**Result: back to the session, for two faults. What it calculates is right.**

- Its levels hold against exact solutions, against GHOST and against a full-wave solver written for these reviews: 98.3 to 99.9% of the settled looks at four finned vehicles are within 3 dB. Where it is further off, the level lies at least 29 dB below the strongest one.
- Ordinary runs of the PO Solver write the same files as before, to the last bit.

## The two faults

**1. Meshes of more than about 92,700 triangles are refused, with a wrong reason.** "Full wave needs a closed skin, in which every side of a triangle meets one other. Here more than two meet at some sides." comes for a whole ball of 327,680 triangles. In `skin_of` one of the two products that number the sides of the triangles stays in 32 bits:

```python
begin, end = faces.ravel().astype(np.int64), faces[:, [1, 2, 0]].ravel()
```

`end * len(first)` overflows with more than 46,340 corners. With both in 64 bits the same ball takes 10 s and is within 0.002 dB of the exact series, and two vehicles whose triangles were cut to 126,848 and 132,992 give what they gave with 2,000 (see below).

**2. On Windows a run waits forever if its process ends while it starts,** as when Windows has no memory left for it or a virus scanner stops it. RESULT_WINDOWS

Both remedies were tried: [`remedies.diff`](remedies.diff). RESULT_REMEDY

## Checked

| What | Result |
| --- | --- |
| All tests on Linux | 129 of 129 files |
| All tests on Windows | right but for fault 2, and for a test that was fickle before (below) |
| The compiled parts, built again from their source with Zig 0.13.0 | the same bytes |
| Ordinary runs before and now: rocket bare, with one bounce, coated, with a coating for a block, with GHOST; a box with its normals turned; millimeters | all 24 entries of the nine files the same to the last bit |
| Ball, 1 MHz to 3 GHz, against its exact series | within 0.04 dB and 0.7 degrees |
| The same at 101 frequencies from 1.29 to 1.34 GHz, around its false resonance | within 0.033 dB, smooth from one to the next to 1.5e-7 |
| Names and signs: a box from all sides against PO, an irregular tetrahedron all around against the reviews' solver | VV, HH and VH right, VH with its sign; phase within 8.1 degrees |
| Units: meters, inches, feet, millimeters; triangles facing in or some of them turned | the same within 0.1 dB; UNITS |
| Computers without AVX2 | the same fields, the matrix takes 6.1 s instead of 5.6 s |
| Open skins, solids that touch, meet at an edge or a corner, or run into each other | refused in plain words; solids that lie apart are solved right |
| **Cancel** | the run ends within 0.25 s, at the start, in the matrix and in the factors; no file and no process is left |
| GRIM killed during a run | its solver process ends at once |
| The tab: texts, both boxes, a coating, too little memory, a mesh with a hole | right |
| MAIN_WINDOW | |

## Against known answers

Share of single looks within 1 and 3 dB, all looks from nose to tail counted, nulls too; and the largest difference with its distance to the strongest look. The round bodies were solved by GHOST.

| Body | Frequencies | Within 1 dB | Within 3 dB | Largest |
| --- | --- | --- | --- | --- |
| Can, 0.2 m wide, 0.5 m long | 0.75 to 3 GHz | 97.8 to 100% | 99.7 to 100% | 5.6 dB at -52 dB |
| Disk, 36 mm thick | 1 to 5 GHz | 98.1 to 100% | 99.7 to 100% | 3.2 dB at -60 dB |
| Pointed body, 1.6 m long | 1 to 2 GHz | 92.8 to 99.4% | 98.9 to 100% | 9.7 dB at -55 dB |
| Cone with a sharp rim | 1 to 3 GHz | 97.0 to 100% | 99.6 to 100% | 23.0 dB at -45 dB, a null |
| Disk, 2 mm thick | 1 to 5 GHz | 98.3 to 100% | 100% | 2.5 dB at -52 dB |
| Disk, 0.5 mm thick | 1 to 5 GHz | 80.5 to 100% | 99.7 to 100% | 3.1 dB at -41 dB |
| Lens with a knife edge of 3.8 degrees | 1 to 4 GHz | 78.2 to 97.8% | 98.6 to 100% | 15.8 dB at -67 dB, 6.3 dB at -45 dB |
| Tube, 20 mm wide, 1.2 m long | 0.5 to 3 GHz | 95.4 to 100% | 99.6 to 100% | 5.0 dB at -55 dB |
| Deep round duct, 0.16 m wide, 0.45 m deep | 0.9 to 3 GHz | 98.8 to 100% | 99.9 to 100% | 3.5 dB at -44 dB |
| Can with a groove 3 mm wide and 20 mm deep | 1 to 3 GHz | 80.7 to 100% | 97.8 to 100% | 10.1 dB at -39 dB |
| Can with a step of 2 mm around it | 1.5, 3 GHz | 99.2 to 100% | 100% | 2.9 dB at -52 dB |
| Can with 12 ribs, 3 mm wide, 2 mm high | 1.5, 3 GHz | 94.6 to 100% | 98.9 to 100% | 7.5 dB at -54 dB |
| Disk, 6 mm thick, its rim rounded and drawn in 3, 6, 12 and 24 steps | 1.5 to 5 GHz | 84.4 to 100% | 100% | 2.6 dB at -47 dB |

Ducts and deep grooves, which the submission had not checked against anything else, are right too.

## Four finned vehicles

Against full-wave solutions of a solver that was written for these reviews and is not part of GRIM, on finer triangles of its own. 724 looks from nose to tail at elevations 0, 10, 20 and 30 degrees, VV and HH. "Settled" are the looks where two such references agree within 0.5 dB.

| Vehicle | Settled looks within 1 / 3 dB | Largest | All looks within 3 dB | Average within 30 degrees of the nose, VV / HH |
| --- | --- | --- | --- | --- |
| Rocket with four tail fins, 1.5 GHz | 97.6 / 99.9% | 4.2 dB | 99.7% | -0.30 / -0.31 dB |
| the same drawn with 126,848 triangles (fault 1 corrected) | 97.3 / 100% | 2.9 dB | 99.9% | -0.34 / -0.32 dB |
| Rocket with canards and tail fins, 1.5 GHz | 93.9 / 99.8% | 5.2 dB | 99.2% | +0.04 / +0.10 dB |
| the same drawn with 132,992 triangles (fault 1 corrected) | 94.3 / 99.9% | 5.4 dB | 99.2% | -0.00 / +0.07 dB |
| Cruise missile with one straight wing, 1.5 GHz | 90.1 / 99.5% | 8.0 dB | 98.9% | -0.31 / +0.07 dB |
| Rocket with wings and tail fins, 1.5 GHz | 88.7 / 99.3% | 8.1 dB | 98.3% | -0.19 / -0.29 dB |
| Rocket with four tail fins, 3 GHz | 83.5 / 98.3% | 8.2 dB | 94.3% | -0.34 / -0.45 dB |

Every look that is more than 3 dB off lies at least 29 dB below the strongest one. The reference at 3 GHz has sides of 0.2 wavelengths and is not much finer than GRIM's own.

## False resonances

The electric field equation alone fails at single frequencies at which the closed body could hold a field of its own. These frequencies were calculated for GRIM's own triangles, and GRIM solved the body right on them, with and without the share of the magnetic field equation that the update adds. Looks more than 3 dB off, and the largest difference:

| Body | Frequency | Electric equation alone | As submitted |
| --- | --- | --- | --- |
| Plate, half an inch thick | 1,498.65 MHz | 20.9%, 40.6 dB | none, 2.0 dB |
| | 1,484.63 MHz | 13.2%, 57.9 dB | 0.3%, 3.1 dB (0.5 dB within 30 dB of the peak) |
| | 1,476.42 MHz | 21.0%, 47.3 dB | none, 2.0 dB |
| Plate, 2 in thick | 1,497.97 MHz | 3.8%, 17.4 dB | none, 1.7 dB |
| | 1,488.57 MHz | 1.1%, 4.6 dB | none, 0.9 dB |
| | 1,475.17 MHz | 0.5%, 3.6 dB | none, 0.6 dB |
| Rocket with canards and tail fins | 1,509.37 MHz | 1.2%, 10.5 dB | none, 1.6 dB |
| | 1,509.30 MHz | 0.4%, 4.6 dB | none, 1.6 dB |
| | 1,508.24 MHz | none, 0.3 dB | none, 1.6 dB |
| Rocket with four tail fins | 1,512.40 MHz | 0.5%, 7.8 dB | 0.1%, 4.1 dB (0.4 dB within 30 dB of the peak) |
| | 1,491.12 MHz | none, 2.6 dB | none, 1.4 dB |
| | 1,492.47 MHz | none, 0.6 dB | none, 1.2 dB |

## Time and memory

TIME_TABLE

## What stays

- Bare metal and one closed skin around everything that touches. Coatings follow as step 2.
- THIN_SHELL
- Not tried: more than TOP_UNKNOWNS unknowns. The machine of these reviews has 16 GB.
- A test of Assembly failed once on Windows, and passed when it ran alone: `test_a_process_that_ends_as_another_one_starts` needs about 1.2 GB of free memory for its processes, and gets none if the runner is short of it. This is not from the update.

## Scripts

`bodies.py CHECKOUT KIT [odd]` in [`checks/full_wave`](../../checks/full_wave) writes the bodies with their known answers; the others stand here. Each says at its top how it is started.

| Script | What it does |
| --- | --- |
| `known.py`, `more_round.py`, `extremes.py`, `signs.py` | known answers, names and signs, very low and very fine cases, units |
| `vehicles.py` | the four vehicles against saved references |
| `on_resonance.py`, `resonances.py` | false resonances |
| `odd.py`, `thin_shell.py` | meshes that are open, touch, cross or face inward; a thin wall that runs into itself |
| `same_files.py` | ordinary runs of two versions |
| `in_window.py`, `main_window.py` | the tab, and the result in the rest of GRIM |
| `killed_early.py`, `left_alone.py`, `time_and_memory.py`, `on_windows.py` | the solver's process, time and memory, all of it on Windows |
