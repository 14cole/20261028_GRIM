# Codex's review of the PO Solver, with UPD-212 and 216

2026-12-29, on 91c53fe8: Codex's report in three comments on [issue 81](https://github.com/14cole/20261028_GRIM/issues/81): [1](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8197472775), [2](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8197475200), [3](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8197477644).
The orchestrator session ran the scripts from it on the same version, and measured P2, P4 and P9 with [scripts of its own](scripts/). **No number of the surface or edge part is wrong.** Five small faults are left, sentences for the guide, and a known limit.

| | Finding | Measured here | What happens |
|---|---|---|---|
| P1 | A result written by a script with `units='m'` opens as inches | "Use these settings" leaves the box on inches: -46.79 instead of +17.02 dBsm, and Assembly gets no units. GRIM's own window writes the full names, so only results of scripts are concerned. As old as `main` | To be fixed: the full name in the record, and no old choice kept silently for an unknown name |
| P5 | A coating of exactly 0 ohm is not metal | It is raised to 0.038 ohm. Over a flat plate VV then reads 9.8, 13.0, 13.4 and 3.4 dB lower than bare metal at 0, 0.001, 0.01 and 0.1 degrees, 42 to 54 dB below the peak | To be fixed: exactly 0 is metal |
| P6 | The marked run goes to Assembly although the plot leaves it out at the chosen frequency | Confirmed, against the guide (`PO_SOLVER.md`, line 59). As old as `main` | To be fixed: the button follows what is drawn |
| P7 | One look with 100,000 frequencies on a coated body asks for 18.8 GB | Confirmed; 1.9 GB for 10,001 frequencies | To be fixed: in parts, or refused |
| P3 | Two copies of GRIM that finish the same new file in the same moment: one result is lost, both say saved | Confirmed, very rare | Only if it is simple |
| P2 | Two meshes of the same body give different levels | It comes from the bounces, see below | A sentence in the guide |
| P4 | A frequency solved alone and in a sweep gives different levels | It comes from the bounces, see below | A sentence in the guide |
| P9 | A thin strip with round ends reads far too high in VV near its plane | Confirmed against GHOST's exact 2-D solution, see below | A case for the trial with thin wings that the owner has approved |
| P14 | The largest piece sizes in the guide are targets, not bounds | Right (`PO_SOLVER_METHOD.md`, lines 172 to 175 and 306 to 308) | A sentence in the guide |
| P8, P10, P12, P13 | Small radii in wavelengths; a look 1.5 micrometers off a plane; Cancel at 99%; a difference of 0.0002 | Known limits, or without effect | Nothing |
| P11 | The phase integral in C would make a run 1.4 to 2.2 times faster | Not repeated here | For the owner to decide |

## P2 and P4: what the bounces add depends a little on the mesh

`po_same.py`, the example rocket given in another way, 180 azimuths at elevations 0, 10 and 20. Share of looks that move by more than 3 dB:

| Same rocket, but | 3 GHz, down to 30 dB below the peak | 3 GHz, 30 to 40 dB below | 5 GHz, down to 30 dB below | 5 GHz, 30 to 40 dB below |
|---|---|---|---|---|
| moved | 0% | 0% | 0% | 0% |
| turned by 33 degrees | 0% | 2% | 0% | 3% |
| every triangle cut in four | 2% | 7% | 5% | 8% |
| solved together with twice the frequency | 0% | 0% | 0% | 2% |
| triangles in another order | 0% | 0% | 0% | 0% |

In the middle they move by 0.02 to 0.5 dB. Without bounces, at 5 GHz, hardly any look within 40 dB of the peak moves by more than 3 dB when the rocket is moved, turned or cut in four (3.6 dB at most), and with a second frequency nothing changes at all.
So flat faces need no finer triangles for the surface and edge part, as the guide says; the rays between the parts are samples.

**Would finer samples help?** `po_tubes.py`, against tubes 4 times finer that also split twice as early:

| Example rocket as drawn | Tubes | Time | 3 GHz, elevation 10: median, over 3 dB | 5 GHz, elevation 0: median, over 3 dB |
|---|---|---|---|---|
| as in GRIM | 14,432 | 8 s | 0.16 dB, 0% | 0.51 dB, 3% |
| 2 times finer | 36,600 | 12 to 13 s | 0.12 dB, 0% | 0.43 dB, 4% |
| split twice as early | 14,432 | 8 to 9 s | 0.14 dB, 0% | 0.31 dB, 4% |
| 4 times finer | 103,872 | 29 to 30 s | 0.03 dB, 0% | 0.04 dB, 0% |

Looks down to 30 dB below the peak; from 30 to 40 dB below it, 3% and 15% are over 3 dB as in GRIM. Only the finest one settles, at about 4 times the time, and with every triangle cut in four up to 3% are still over 3 dB. Not worth it: the sampling stays.

## P9: a thin strip with round ends

[`strip_ends.py`](../../../reviews/PO_thin_edges/strip_ends.py): metal, 300 mm deep, 2 mm thick, half-round ends in 3 to 64 steps, less GHOST's exact 2-D solution, with the edge rule of UPD-212.

| | 1 GHz | 3 GHz | 10 GHz |
|---|---|---|---|
| VV, 0.25 to 1 degree off its plane | 50.8 | 32.5 | 14.8 dB too high |
| VV, 10 degrees off | 18.3 | 9.0 | -2 dB |
| VV, 15 degrees off | 11 | 1.5 | -2 dB |
| HH, at most | 0.3 | 0.8 | 1.8 dB off |

The level itself is low there: -55.7, -37.2 and -17.5 dB in its plane. In `main` HH is 27, 18 and 9 dB too low from 8 steps on. Exactly in the plane VV also depends on the number of steps, which the guide says already.
This is the return with the field across a thin part. The owner has approved a [trial of a remedy](../../../reviews/PO_thin_edges/README.md) on a finned rocket.

## Start

`OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 python -W ignore scripts/po_same.py CHECKOUT GHZ` (some minutes), `scripts/po_tubes.py CHECKOUT GHZ ELEVATION` (five minutes).
`strip_ends.py CHECKOUT` needs the folder of [`lib.py`](../fourth_round/scripts/po/lib.py), the checkout and its `tools/GHOST` on `PYTHONPATH`.
