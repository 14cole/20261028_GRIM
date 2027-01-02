# PO at 6 and 10 GHz: from which level on can it be believed?

PO is the quick method, and at 10 GHz it is the only one so far that fits a desktop PC. Codex and the orchestrator each counted where it is within 3 dB of full wave, for finned vehicles 84 to 100 in long ([brief](../../cross_review/po_at_6_to_10_ghz.md), [Codex's report](https://github.com/14cole/20261028_GRIM/blob/codex/po-at-6-to-10-ghz/PO_6_TO_10/REPORT.md)). This page has the orchestrator's count, the solutions it rests on, and what it says of Codex's.

**State, 2027-01-02, 21:10 UTC:** final. Since 21:00 UTC the two vehicles with large wings are counted at 10 GHz and with the coating, too. That raised most of these limits. The two without large wings alone had given -10, -15, -15 and -25 dBsm at 10 GHz, and -25, -30, -35 and -40 dBsm with the coating.

## The rule

It goes by the level that PO itself shows, because its user sees no other. From these levels on, at least 90% of its values are within 3 dB, and at least 85% on the worst vehicle in the worse polarization:

| | Vehicles | Single look | Average over 5 degrees of azimuth | Over 10 degrees | Over 30 degrees |
|---|---|---|---|---|---|
| 6 GHz, bare metal | 5 | 0 dBsm | -5 dBsm | -5 dBsm | -10 dBsm |
| 10 GHz, bare metal | 4 | +5 dBsm | 0 dBsm | -5 dBsm | -15 dBsm |
| 6 GHz, magnetic coating all over | 4 | -15 dBsm | -30 dBsm | -35 dBsm | -40 dBsm |

- The averages are averages of the power. In **Plotting**, **Sector Stats** with the statistic **Mean** makes them.
- **PO with GHOST's round body** has nearly the same limits. The table gives the higher one of the two. Right at the nose the round body helps: for the finned rocket at 6 GHz, elevation 0, VV, full wave gives -19.8 dBsm, PO -37.2 and PO with the round body -22.1.
- **Below the limits** on bare metal about half of the single looks and two thirds of the averages are within 3 dB, and nothing in PO's result tells which. The averages there are mostly too low: three in ten at 6 GHz and one in four at 10 GHz are more than 3 dB too low, and at most one in twenty is more than 3 dB too high.
- **Near the nose** bare vehicles hardly ever reach the limits. Within 30 degrees of azimuth it is none of 1,240 single looks at 6 GHz and none of 992 at 10 GHz, and of all averages a single one (over 30 degrees, at 10 GHz). Of these looks 47% are within 3 dB at 6 GHz and 49% at 10 GHz, and 35% and 38% are more than 3 dB too low.
- **Where PO shows less than -40 dBsm on bare metal at 6 GHz,** full wave is above -40 dBsm nearly always, 74 of 75 looks.
- **With the magnetic coating** PO is much closer, also near the nose: where full wave is at -40 dBsm or more within 30 degrees, 86% of the looks and 93% of the averages over 5 degrees are within 3 dB.

**Does it hold for a vehicle that it wasn't made from?** Limits made from four of the five vehicles and tried on the fifth, for each method, polarization and width: at least 90% of the values are within 3 dB in 71 of 80 cases, and at least 80% in 78. The worst vehicle is the one with mid wings and tail fins: left out, the others would give -10 instead of -5 dBsm for averages over 5 degrees, and then only 76% of its values in HH are within 3 dB. So another vehicle with large wings can lie a little outside the rule, too. With only four vehicles the same test is harder: at least 90% in 54 of 64 cases at 10 GHz and in 51 of 64 with the coating, at least 80% in 60 and 58, and 73% in the worst one.

A rule by direction is worse. In the same test a table by sectors of 30 degrees and four elevations is wrong in 136 of 348 cells (39%).

The simplest and the hardest of the five vehicles at 6 GHz, and the hardest at 10 GHz, drawn with [`over_azimuth.py`](over_azimuth.py):

![PO against full wave over azimuth, finned rocket at 6 GHz](finned_rocket_6.png)

![PO against full wave over azimuth, mid wings and tail fins at 6 GHz](mid_wings_6.png)

![PO against full wave over azimuth, mid wings and tail fins at 10 GHz](mid_wings_10.png)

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

**10 GHz, bare metal, PO, 4 vehicles**

| PO shows at least | Single looks | Over 5 degrees | Over 10 degrees | Over 30 degrees |
|---|---|---|---|---|
| -40 dBsm | 55% (45%) of 5,662 | 69% (62%) of 5,608 | 74% (64%) of 5,469 | 84% (73%) of 4,832 |
| -35 dBsm | 57% (47%) of 5,445 | 70% (62%) of 5,493 | 75% (64%) of 5,375 | 84% (73%) of 4,827 |
| -30 dBsm | 60% (51%) of 4,944 | 72% (64%) of 5,212 | 76% (64%) of 5,168 | 84% (73%) of 4,667 |
| -25 dBsm | 66% (59%) of 4,033 | 79% (73%) of 4,230 | 83% (77%) of 4,283 | 89% (80%) of 4,193 |
| -20 dBsm | 72% (63%) of 2,829 | 85% (75%) of 2,947 | 89% (80%) of 2,893 | 94% (84%) of 2,922 |
| -15 dBsm | 78% (62%) of 1,627 | 90% (73%) of 1,672 | 92% (77%) of 1,678 | 97% (86%) of 1,977 |
| -10 dBsm | 82% (66%) of 1,003 | 91% (73%) of 1,074 | 95% (79%) of 1,114 | 99% (91%) of 1,457 |
| -5 dBsm | 89% (77%) of 586 | 95% (79%) of 653 | 98% (86%) of 715 | 100% (100%) of 1,100 |
| 0 dBsm | 95% (85%) of 292 | 100% (98%) of 336 | 100% (100%) of 436 | 100% (100%) of 1,014 |
| +5 dBsm | 97% (95%) of 138 | 100% (100%) of 235 | 100% (100%) of 368 | 100% (100%) of 425 |
| +10 dBsm | 100% (100%) of 65 | 100% (100%) of 160 | 100% (100%) of 125 | 100% (100%) of 91 |

**6 GHz, magnetic coating all over, PO, 4 vehicles**

| PO shows at least | Single looks | Over 5 degrees | Over 10 degrees | Over 30 degrees |
|---|---|---|---|---|
| -40 dBsm | 76% (68%) of 5,123 | 90% (76%) of 5,188 | 94% (79%) of 5,104 | 97% (88%) of 4,662 |
| -35 dBsm | 80% (71%) of 4,616 | 92% (87%) of 4,783 | 96% (93%) of 4,784 | 98% (93%) of 4,486 |
| -30 dBsm | 85% (74%) of 3,699 | 94% (89%) of 3,843 | 97% (93%) of 3,798 | 99% (95%) of 3,639 |
| -25 dBsm | 89% (77%) of 2,543 | 96% (89%) of 2,709 | 98% (92%) of 2,700 | 99% (95%) of 2,768 |
| -20 dBsm | 91% (81%) of 1,426 | 97% (91%) of 1,431 | 99% (97%) of 1,449 | 100% (99%) of 1,791 |
| -15 dBsm | 95% (87%) of 823 | 99% (96%) of 876 | 100% (98%) of 927 | 100% (100%) of 1,279 |
| -10 dBsm | 96% (85%) of 426 | 99% (95%) of 499 | 100% (100%) of 557 | 100% (100%) of 1,033 |
| -5 dBsm | 100% (100%) of 162 | 100% (100%) of 249 | 100% (100%) of 383 | 100% (100%) of 798 |
| 0 dBsm | 100% (100%) of 77 | 100% (100%) of 192 | 100% (100%) of 212 | 100% (100%) of 150 |
| +5 dBsm | 100% (100%) of 49 | 100% (100%) of 39 | 100% (100%) of 49 | – |
| +10 dBsm | 100% of 18 | 100% of 8 | – | – |

## The files

`F` (724, 2), complex, in meters, VV and HH as the PO Solver tab names them; level in dBsm = 20·log10|F| + 10.99. The looks stand in the order elevation 0, 10, 20, 30 degrees, each with 181 azimuths from the nose (0) to the tail (180) in steps of 1.

**Full wave.** Made by the orchestrator session with the equations of GRIM's **Full Wave**, in quarters between the mirror planes: bare metal and the two coated ones with large wings with [`packed_planes.py`](../full_wave_long_bodies/packed_planes.py), the other two coated ones with [`mirrored.py`](../accuracy_goal/mirrored.py). These scripts aren't part of GRIM. `N` is the number of unknowns.

| Vehicle ([drawings](../accuracy_goal/drawings)) | 6 GHz, bare | 6 GHz, coated all over | 10 GHz, bare |
|---|---|---|---|
| Finned rocket, `cad_codex` | [`codex_6.npz`](codex_6.npz) | [`codex_6_coated.npz`](codex_6_coated.npz) | [`codex_10.npz`](codex_10.npz) |
| Four canards, `cad_canards` | [`canards_6.npz`](canards_6.npz) | [`canards_6_coated.npz`](canards_6_coated.npz) | [`canards_10.npz`](canards_10.npz), made by Codex |
| Straight wings and a tail, `cad_cruise` | [`cruise_6.npz`](cruise_6.npz) | [`cruise_6_coated.npz`](cruise_6_coated.npz) | [`cruise_10.npz`](cruise_10.npz) |
| Mid wings and tail fins, `cad_cruciform` | [`cruciform_6.npz`](cruciform_6.npz) | [`cruciform_6_coated.npz`](cruciform_6_coated.npz) | [`cruciform_10.npz`](cruciform_10.npz) |
| Seven fins (one tail fin missing) | [`seven_6.npz`](seven_6.npz) | – | – |

The coating is GRIM's example `magnetic_100mil.csv`, 220.4+262.1j ohm at 6 GHz. A dash: the vehicle has one mirror plane only, and its halves are too large for the machine that I have here (16 GB).

**PO**, in [`po/`](po): `NAME_GHZ_po.npz` is PO alone, `NAME_GHZ_box.npz` PO with GHOST's round body, both by GRIM's `estimate_body_from_mesh` on irregular triangles from gmsh by the table in GRIM's guide: 60 sides around for PO at 6 GHz, 72 for PO at 10 GHz and with the round body at 6, 103 with the round body at 10.

## How far to trust the full-wave solutions

- **Bare metal at 6 GHz:** sides of 0.16 wavelengths and the corrections that **Full Wave** is about to get ([why](../full_wave_long_bodies/README.md)). The earlier ones, made as the tab solves today with sides of 0.22 wavelengths, missed 35, 1, 12 and 12 of 1,448 looks against them, in the order of the table above. Every limit for 6 GHz is the same with the earlier ones. The one of the seven fins is still such an earlier one. Codex's own solver agrees with it within 3 dB on 1,433 of 1,441 looks.
- **10 GHz:** the finned rocket has sides of 0.15 wavelengths and the corrections. The other three have the corrections and the tab's sides, 0.22 wavelengths, and nothing finer stands behind them; the one with four canards was made by Codex with the same scripts. On the finned rocket such a solution misses 3 looks of 1,448 against the finer one.
- **Coated:** the finned rocket and the one with four canards as the tab solves today, the two with large wings with the corrections. On a long round body the corrections change next to nothing with this coating.
- **Flat sides:** the drawings have 48 flat sides around, at 10 GHz 96. That matters for weak looks only. Solved twice in the same way, with 48 and with 96 sides, the finned rocket at 6 GHz has 98.9% of its looks at -40 dBsm or more within 3 dB and 92.1% within 1 dB. All the others lie below -30 dBsm, and above -20 dBsm the two are never more than 0.7 dB apart.
- No solution here was compared with SENTRi or with a measurement.

## Codex's count

Codex used the same drawings, mesher and full-wave solutions, but its own scripts for the runs and the counts.

- Its PO runs and mine give the same levels, wherever it ran them: all five vehicles at 6 GHz, and the finned rocket and the one with four canards at 10 GHz and coated, with both methods.
- I counted its table by direction again: all 288 cells alike. So are its numbers for the fifth vehicle.
- **A fault that it found, repeated here:** with GHOST's round body, two solids whose outer skin changes eight times or more from one to the other are refused with "A round part inside or around the longest one lies apart from it", though they overlap. It is passed on to the PO Solver session.
- Its second finding, 0.03 dB between a mesh and its mirror image on a rounded edge, can be repeated, too. It is far below anything that counts here.
