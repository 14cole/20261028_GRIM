# R6 · How often did PO rank the pair correctly?

**None of the 15 VV thresholds that earned 90% correct on the training families retained 90% on the other three families. No HH threshold met the training criterion.** The study does not support a general minimum change to trust.

## Held-out test

The following percentages count the correct sign among resolved pairs of variants for the same view. The five rows have different denominators because of the reference screen and the endpoints of each angular average. These are correlated samples on small 1 GHz calibration models, not probabilities for other populations.

| Power average | VV correct / resolved | % | HH correct / resolved | % |
|---|---:|---:|---:|---:|
| Single | 10,560 / 17,334 | 60.9 | 7,973 / 12,492 | 63.8 |
| 2° | 10,511 / 17,280 | 60.8 | 8,012 / 12,587 | 63.7 |
| 5° | 10,400 / 17,184 | 60.5 | 8,045 / 12,782 | 62.9 |
| 10° | 10,254 / 17,179 | 59.7 | 8,350 / 13,228 | 63.1 |
| 30° | 9,963 / 16,973 | 58.7 | 8,127 / 13,478 | 60.3 |

For single looks, conditioning on how far apart the **predicted** levels were gave the following result.

| Absolute PO difference | VV correct | HH correct |
|---|---:|---:|
| Below 1 dB | 50.0% | 54.5% |
| 1 to <2 | 58.8% | 63.0% |
| 2 to <3 | 60.1% | 64.7% |
| 3 to <5 | 62.2% | 66.2% |
| 5 to <10 | 82.0% | 80.1% |
| At least 10 | 94.3% | 91.0% |

The last row pools sectors and families. It cannot certify a particular comparison. See [by predicted difference](predicted.csv), [by reference difference](actual.csv), [by index separation](step.csv), [by family](family.csv), [overall](overall.csv) and [threshold transfer](rule.csv).

## Decision test

For each polarization, sector and averaging width, take the lowest threshold in 0, 1, 2, 3, 5 and 10 dB of absolute PO difference giving at least 90% correct among at least 100 resolved training samples from 15 or more distinct within-family pairs. The support counts and 90% target are review choices. Freeze the threshold and test on the other families. A blank threshold in the CSV means no qualifying rule. In that case counts include all resolved pairs. The last four columns always show a separate fixed ≥3 dB check.

| Single look | VV training cutoff | VV training → held-out accuracy at that cutoff | Held-out VV at ≥3 dB | Held-out HH at ≥3 dB |
|---|---:|---:|---:|---:|
| Nose | 3 dB | 99.0% → 83.8% | 1,190/1,420 | 1,630/1,804 |
| Side | 1 dB | 98.0% → 79.8% | 1,845/2,150 | 889/1,445 |
| Tail | 2 dB | 97.1% → 61.7% | 1,319/2,047 | 431/573 |

A counterexample on the count family at 1 GHz, azimuth −89° (271°), elevation 0°, HH follows. Going from index 0 to 2, EFIE changed by +3.098 dB and PO by −6.955 dB. The EFIE change moved 0.106 dB under refinement.

| Index | EFIE dBsm | PO dBsm | PO − EFIE dB | Below EFIE peak dB | EFIE movement dB |
|---|---:|---:|---:|---:|---:|
| 0 | −19.203 | −21.666 | −2.463 | 15.829 | 0.012 |
| 2 | −16.105 | −28.622 | −12.516 | 12.764 | 0.094 |

## What was varied

Each family has ten members, indexed 0 through 9. The first three supply training data. The last three are held out by family. They are different meshes, though most share a base profile. No material or frequency fitting was involved.

| Family and azimuth plot | Change from one index to the next | PO triangles |
|---|---|---:|
| [Sweep](sweep.png) | 7 mm axial displacement at the tip, linear in distance from the root | 608 |
| [Span](span.png) | 6 mm more radial extension | 608 |
| [Nose](nose.png) | 12 mm more nose length | 608 |
| [Opening](opening.png) | 8 mm more depth in a blind cylindrical recess | 704 |
| [Tip](tip.png) | Combined shift and 7 mm reduction in tip chord. See the station mapping in run.py | 608 |
| [Count](count.png) | Zero through nine attachments on a separate 20-sided body. Roots are placed at integer facet indices, so angular spacing need not be uniform | 440 + 32 per attachment |

At c7edff98 use the standard PO entry point, PEC, automatic bounces, azimuths −90° to +90° every degree from +x toward +y, elevation 0°, nose at +90°. Nose sector ≥45°, tail ≤−45°, side between. No reflection of the sampled half into an unmeasured half is assumed. The 0.64 m basic geometry is only 2.13 wavelengths long at 1 GHz. These counts cannot be extrapolated to high frequencies or to the GHOST option.

The [Round 1 EFIE](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/core) is Codex's separate full-wave calculation outside GRIM. It uses the PO triangle count at n=1 and four times that at n=2. Use fourfold symmetry except for the count family, which uses dense solves. The tip mapping can move intermediate stations under refinement. Its sensitivity therefore includes geometry as well as current discretization. All figures plot indices 0 and 9. The numerical files cover every member.

Average linear power by integrating its piecewise-linear interpolation over the exact window. Use only complete windows. Compute the dB difference after averaging. For each of 45 pairs per family, compare higher index minus lower. Both endpoint levels and the change must move by no more than 0.5 dB between EFIE grids. Also require the absolute reference change to exceed its movement plus 10⁻⁸ dB. Zero predicted change cannot score a correct direction. Of 462,780 comparisons, 408,434 passed the mesh check and 353,455 had a resolved reference sign. These screens are sensitivity checks, not formal uncertainty bounds. Window overlap, common endpoints, model symmetries and the shared base profile preclude treating counts as independent trials.

[All paired changes and flags, gzip CSV](pairs.csv.gz) · [Absolute levels](levels.csv) · [Misses by depth](depth.csv). Depth is below the peak of the respective member's reference cut for that polarization. Difference misses use |predicted change − reference change| > 3 dB. Raw complex arrays use method (PO, EFIE coarse, EFIE fine), azimuth, polarization (VV, HH).

Run `bash PO_REVIEW_2/prior.sh R6` on Linux with g++, GRIM dependencies and pandas. Replay the analysis only with `python PO_REVIEW_2/R6/evaluate.py`.
