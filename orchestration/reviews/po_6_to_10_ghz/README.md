# PO at 6 and 10 GHz: from which level on can it be believed?

PO is the quick method, and at 10 GHz it is the only one so far that fits a desktop PC. Codex and the orchestrator each counted where it is within 3 dB of full wave, for finned vehicles 84 to 100 in long ([brief](../../cross_review/po_at_6_to_10_ghz.md), [Codex's report](https://github.com/14cole/20261028_GRIM/blob/codex/po-at-6-to-10-ghz/PO_6_TO_10/REPORT.md)). This page has the orchestrator's count, the solutions it rests on, and what it says of Codex's.

**State, 2027-01-02, 19:45 UTC:** bare metal at 6 GHz is final. At 10 GHz and with the coating only the two vehicles without large wings are counted so far. The two with large wings are being solved and may raise these limits: at 6 GHz in bare metal, the same two alone would have given 0, -10, -10 and -20 dBsm.

## The rule

It goes by the level that PO itself shows, because its user sees no other. From these levels on, at least 90% of its values are within 3 dB, and at least 85% on the worst vehicle in the worse polarization:

| | Vehicles | Single look | Average over 5 degrees of azimuth | Over 10 degrees | Over 30 degrees |
|---|---|---|---|---|---|
| 6 GHz, bare metal | 5 | 0 dBsm | -5 dBsm | -5 dBsm | -10 dBsm |
| 10 GHz, bare metal | 2 | -10 dBsm | -15 dBsm | -15 dBsm | -25 dBsm |
| 6 GHz, magnetic coating all over | 2 | -25 dBsm | -30 dBsm | -35 dBsm | -40 dBsm |

- The averages are averages of the power. In **Plotting**, **Sector Stats** with the statistic **Mean** makes them.
- **PO with GHOST's round body** has nearly the same limits. The table gives the higher one of the two. Right at the nose the round body helps: for the finned rocket at 6 GHz, elevation 0, VV, full wave gives -19.8 dBsm, PO -37.2 and PO with the round body -22.1.
- **Below the limits** about half of the single looks and two thirds of the averages are within 3 dB, and nothing in PO's result tells which. On bare metal the averages there are mostly too low: at 6 GHz three in ten are more than 3 dB too low, and at most one in twenty is more than 3 dB too high.
- **Near the nose** no bare vehicle reaches its limit at 6 GHz: none of 1,240 single looks within 30 degrees of azimuth, and none of the averages. 47% of these looks are within 3 dB, 35% are more than 3 dB too low.
- **Where PO shows less than -40 dBsm on bare metal at 6 GHz,** full wave is above -40 dBsm nearly always, 74 of 75 looks.
- **With the magnetic coating** PO is much closer, also near the nose: 93% of the looks within 30 degrees and at -40 dBsm or more are within 3 dB.

**Does it hold for a vehicle that it wasn't made from?** Limits made from four of the five vehicles and tried on the fifth, for each method, polarization and width: at least 90% of the values are within 3 dB in 71 of 80 cases, and at least 80% in 78. The worst vehicle is the one with mid wings and tail fins: left out, the others would give -10 instead of -5 dBsm for averages over 5 degrees, and then only 76% of its values in HH are within 3 dB. So another vehicle with large wings can lie a little outside the rule, too.

A rule by direction is worse. In the same test a table by sectors of 30 degrees and four elevations is wrong in 136 of 348 cells (39%).

The simplest and the hardest of the five vehicles, drawn with [`over_azimuth.py`](over_azimuth.py):

![PO against full wave over azimuth, finned rocket at 6 GHz](finned_rocket_6.png)

![PO against full wave over azimuth, mid wings and tail fins at 6 GHz](mid_wings_6.png)

## All counts

The share within 3 dB of all values that **PO** shows at the level or above, in parentheses the lowest one of any vehicle and polarization, and how many values these are. `python trust.py` ([script](trust.py)) gives the limits for both methods, `python trust.py table` the shares.

**6 GHz, bare metal, PO, 5 vehicles**

| PO shows at least | Single looks | Over 5 degrees | Over 10 degrees | Over 30 degrees |
|---|---|---|---|---|
| -40 dBsm | 53% (46%) of 7,165 | 68% (60%) of 7,038 | 72% (66%) of 6,840 | 78% (71%) of 6,040 |
| -35 dBsm | 54% (47%) of 6,996 | 68% (60%) of 6,957 | 72% (66%) of 6,792 | 78% (71%) of 6,040 |
| -30 dBsm | 56% (49%) of 6,562 | 70% (60%) of 6,736 | 73% (66%) of 6,611 | 78% (71%) of 5,926 |
| -25 dBsm | 61% (52%) of 5,650 | 75% (63%) of 5,919 | 78% (68%) of 5,947 | 81% (74%) of 5,629 |
| -20 dBsm | 68% (60%) of 4,165 | 83% (70%) of 4,461 | 87% (74%) of 4,469 | 90% (79%) of 4,241 |
| -15 dBsm | 76% (66%) of 2,266 | 88% (71%) of 2,298 | 92% (77%) of 2,271 | 95% (86%) of 2,546 |
| -10 dBsm | 83% (67%) of 1,255 | 93% (76%) of 1,316 | 96% (82%) of 1,384 | 99% (95%) of 1,806 |
| -5 dBsm | 89% (81%) of 697 | 98% (95%) of 776 | 99% (97%) of 841 | 100% (99%) of 1,354 |
| 0 dBsm | 93% (88%) of 337 | 99% (96%) of 402 | 100% (100%) of 523 | 100% (100%) of 1,233 |
| +5 dBsm | 96% (85%) of 135 | 100% (100%) of 283 | 100% (100%) of 420 | 100% (100%) of 303 |
| +10 dBsm | 100% (100%) of 87 | 100% (100%) of 121 | 100% (100%) of 100 | 100% (100%) of 66 |

**10 GHz, bare metal, PO, 2 vehicles**

| PO shows at least | Single looks | Over 5 degrees | Over 10 degrees | Over 30 degrees |
|---|---|---|---|---|
| -40 dBsm | 61% (56%) of 2,804 | 73% (67%) of 2,792 | 79% (71%) of 2,733 | 90% (84%) of 2,416 |
| -35 dBsm | 63% (57%) of 2,669 | 75% (67%) of 2,683 | 80% (71%) of 2,639 | 90% (84%) of 2,411 |
| -30 dBsm | 66% (59%) of 2,398 | 77% (68%) of 2,474 | 82% (71%) of 2,457 | 91% (84%) of 2,251 |
| -25 dBsm | 71% (63%) of 1,974 | 82% (73%) of 2,063 | 87% (77%) of 2,075 | 94% (88%) of 2,021 |
| -20 dBsm | 78% (70%) of 1,458 | 87% (80%) of 1,508 | 92% (85%) of 1,463 | 96% (93%) of 1,436 |
| -15 dBsm | 86% (75%) of 779 | 94% (88%) of 795 | 96% (92%) of 813 | 99% (97%) of 957 |
| -10 dBsm | 92% (85%) of 482 | 96% (90%) of 514 | 98% (94%) of 541 | 100% (100%) of 721 |
| -5 dBsm | 97% (92%) of 289 | 98% (96%) of 328 | 100% (100%) of 355 | 100% (100%) of 540 |
| 0 dBsm | 99% (97%) of 130 | 100% (100%) of 153 | 100% (100%) of 210 | 100% (100%) of 506 |
| +5 dBsm | 98% (96%) of 56 | 100% (100%) of 110 | 100% (100%) of 182 | 100% (100%) of 123 |
| +10 dBsm | 100% (100%) of 27 | 100% (100%) of 75 | 100% (100%) of 34 | 100% (100%) of 60 |

**6 GHz, magnetic coating all over, PO, 2 vehicles**

| PO shows at least | Single looks | Over 5 degrees | Over 10 degrees | Over 30 degrees |
|---|---|---|---|---|
| -40 dBsm | 78% (68%) of 2,439 | 90% (76%) of 2,470 | 93% (79%) of 2,440 | 96% (88%) of 2,255 |
| -35 dBsm | 82% (79%) of 2,139 | 94% (87%) of 2,195 | 97% (93%) of 2,192 | 98% (93%) of 2,094 |
| -30 dBsm | 88% (86%) of 1,733 | 95% (93%) of 1,764 | 98% (95%) of 1,739 | 100% (99%) of 1,659 |
| -25 dBsm | 91% (88%) of 1,269 | 96% (89%) of 1,383 | 98% (93%) of 1,389 | 100% (99%) of 1,394 |
| -20 dBsm | 92% (89%) of 686 | 96% (91%) of 673 | 99% (97%) of 690 | 100% (100%) of 860 |
| -15 dBsm | 96% (92%) of 391 | 98% (97%) of 412 | 100% (99%) of 434 | 100% (100%) of 630 |
| -10 dBsm | 96% (93%) of 202 | 98% (95%) of 248 | 100% (100%) of 277 | 100% (100%) of 516 |
| -5 dBsm | 100% (100%) of 62 | 100% (100%) of 117 | 100% (100%) of 191 | 100% (100%) of 319 |
| 0 dBsm | 100% (100%) of 29 | 100% (100%) of 86 | 100% (100%) of 68 | 100% (100%) of 62 |
| +5 dBsm | 100% (100%) of 26 | 100% (100%) of 16 | 100% (100%) of 22 | – |
| +10 dBsm | 100% of 7 | 100% of 8 | – | – |

## The files

`F` (724, 2), complex, in meters, VV and HH as the PO Solver tab names them; level in dBsm = 20·log10|F| + 10.99. The looks stand in the order elevation 0, 10, 20, 30 degrees, each with 181 azimuths from the nose (0) to the tail (180) in steps of 1.

**Full wave.** Made by the orchestrator session with the equations of GRIM's **Full Wave**, in quarters between the mirror planes: bare metal with [`packed_planes.py`](../full_wave_long_bodies/packed_planes.py), coated with [`mirrored.py`](../accuracy_goal/mirrored.py). These scripts aren't part of GRIM. `N` is the number of unknowns.

| Vehicle ([drawings](../accuracy_goal/drawings)) | 6 GHz, bare | 6 GHz, coated all over | 10 GHz, bare |
|---|---|---|---|
| Finned rocket, `cad_codex` | [`codex_6.npz`](codex_6.npz) | [`codex_6_coated.npz`](codex_6_coated.npz) | [`codex_10.npz`](codex_10.npz) |
| Four canards, `cad_canards` | [`canards_6.npz`](canards_6.npz) | [`canards_6_coated.npz`](canards_6_coated.npz) | [`canards_10.npz`](canards_10.npz), made by Codex |
| Straight wings and a tail, `cad_cruise` | [`cruise_6.npz`](cruise_6.npz) | being made | being made |
| Mid wings and tail fins, `cad_cruciform` | [`cruciform_6.npz`](cruciform_6.npz) | being made | being made |
| Seven fins (one tail fin missing) | [`seven_6.npz`](seven_6.npz) | – | – |

The coating is GRIM's example `magnetic_100mil.csv`, 220.4+262.1j ohm at 6 GHz. A dash: the vehicle has one mirror plane only, and its halves are too large for the machine that I have here (16 GB).

**PO**, in [`po/`](po): `NAME_GHZ_po.npz` is PO alone, `NAME_GHZ_box.npz` PO with GHOST's round body, both by GRIM's `estimate_body_from_mesh` on irregular triangles from gmsh by the table in GRIM's guide: 60 sides around for PO at 6 GHz, 72 for PO at 10 GHz and with the round body at 6, 103 with the round body at 10.

## How far to trust the full-wave solutions

- **Bare metal at 6 GHz:** sides of 0.16 wavelengths and the corrections that **Full Wave** is about to get ([why](../full_wave_long_bodies/README.md)). The earlier ones, made as the tab solves today with sides of 0.22 wavelengths, missed 35, 1, 12 and 12 of 1,448 looks against them, in the order of the table above. Every limit for 6 GHz is the same with the earlier ones. The one of the seven fins is still such an earlier one. Codex's own solver agrees with it within 3 dB on 1,433 of 1,441 looks.
- **10 GHz:** the finned rocket has sides of 0.15 wavelengths and the corrections. Codex made the one with four canards with the same scripts and the tab's sides; nothing finer stands behind it. On the finned rocket such a solution misses 3 looks of 1,448 against the finer one.
- **Coated:** as the tab solves today. On a long round body the corrections change next to nothing with this coating.
- **Flat sides:** the drawings have 48 flat sides around, at 10 GHz 96. That matters for weak looks only. Solved twice in the same way, with 48 and with 96 sides, the finned rocket at 6 GHz has 98.9% of its looks at -40 dBsm or more within 3 dB and 92.1% within 1 dB. All the others lie below -30 dBsm, and above -20 dBsm the two are never more than 0.7 dB apart.
- No solution here was compared with SENTRi or with a measurement.

## Codex's count

Codex used the same drawings, mesher and full-wave solutions, but its own scripts for the runs and the counts.

- Its PO runs and mine give the same levels, on all five vehicles at 6 GHz, both at 10 GHz and both coated ones, with both methods.
- I counted its table by direction again: all 288 cells alike. So are its numbers for the fifth vehicle.
- **A fault that it found, repeated here:** with GHOST's round body, two solids whose outer skin changes eight times or more from one to the other are refused with "A round part inside or around the longest one lies apart from it", though they overlap. It is passed on to the PO Solver session.
- Its second finding, 0.03 dB between a mesh and its mirror image on a rounded edge, can be repeated, too. It is far below anything that counts here.
