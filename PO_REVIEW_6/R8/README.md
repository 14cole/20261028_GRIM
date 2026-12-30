# R8 · Can the tab rank small changes in sweep?

**In the finer test on four held-back tip positions, PO ranked 961 of 1,460 screened pairs correctly (65.8%) and the round-body option ranked 872 (59.7%), even though the option made fewer absolute errors over 3 dB.**

[Change over azimuth](refined/change.png) · [Finer levels](refined/levels.csv) · [Finer pairs](refined/pairs.csv.gz) · [By sector](refined/sector.csv) · [Predicted change](refined/size.csv) · [Tip displacement](refined/gap.csv) · [Averages](refined/ranking.csv) · [Depth](refined/depth.csv) · [Change error by depth](refined/change_depth.csv)

## Construction and test

The [R5 quad body](../R5/geometry.md) has a 240 mm length, a 48 mm cylinder, a tangent ogive and four solid fins on the taper. Translate both tip endpoints along +z by −3 to +7 mm in 1 mm steps. Span stays 24 mm, tip chord 18 mm and thickness 3 mm. All roots are fixed. Compare the first seven positions (−3 through +3), the last four held back (+4 through +7) and pairs between those groups separately. This is one family of eleven drawings. The last four are new positions on the same body, so generalization to another body is untested.

At 3 GHz there are 72 azimuths from 0° to 355° by 5° from +x toward +y, elevations −60°, 0° and +60° from the waterline, VV and HH. The submitted 596312f7 estimator uses 2,880 triangles per drawing and automatic bounces with or without the round-body option. This short body is 2.4 wavelengths long. Codex built the whole-vehicle references outside GRIM. Both equations use all four cyclic sectors. The nominal level is the finer electric field integral equation (EFIE). The range is numerical spread. The physical error remains unknown.

1. **All eleven drawings.** Compute EFIE and combined field integral equation (CFIE) on 2,880 triangles and on 1,312 triangles with either diagonal. The 55 pairs give 23,760 single-look comparisons and 95,040 including the three averaging widths. Only broadside survives the 0.5 dB screen on this set. On the first seven drawings, broadside HH gave 1,070/1,416 right for PO and 1,060/1,416 for the option. On the last four, those counts are 414/432 and 412/432. Even the HH rates differ across the two groups.
2. **Refinement on the held-back four.** Keep both tab outputs fixed. Use EFIE and CFIE on 5,248 triangles and on 2,880 triangles with either diagonal. This gives additional oblique samples. All headline comparisons use this test. Each screen requires the six reference changes to have one strict sign **and** the six absolute levels at each endpoint to span at most 0.5 dB. The two references share geometry and kernels. Agreement on sign can still reflect common error.

For each pair take the level at the larger tip position minus that at the smaller. A correct decision requires the predicted and nominal changes to have the same nonzero sign. At positive widths, integrate power with trapezoidal weights from the stated azimuth forward through 5°, 10° or 30°, wrapping at 360°, divide by width and convert to dB before differencing. No 2° interval is resolved on these data. Depth uses the smaller position's reference peak for that width, elevation and polarization. Symmetry repeats, overlapping averages and pairs sharing a drawing are correlated.

## Finer held-back result

| Elevation · pol | Screened pairs | PO right | Option right | PO / option change errors over 3 dB |
|---|---:|---:|---:|---:|
| −60° HH | 52 | 52 | 52 | 0 / 0 |
| −60° VV | 144 | 36 | 0 | 0 / 0 |
| 0° HH | 432 | 414 | 412 | 0 / 0 |
| 0° VV | 432 | 271 | 252 | 0 / 0 |
| +60° HH | 400 | 188 | 156 | 4 / 0 |
| +60° VV | 0 | — | — | — |

| Width | Screened | PO right | Option right | PO / option change errors over 3 dB |
|---|---:|---:|---:|---:|
| Single | 1,460 | 961 | 872 | 4 / 0 |
| 5° | 1,420 | 916 | 854 | 4 / 0 |
| 10° | 1,448 | 941 | 876 | 0 / 0 |
| 30° | 1,460 | 968 | 904 | 0 / 0 |

Every held-back pair has a 1, 2 or 3 mm displacement. PO ranked 490/740, 323/488 and 148/232 correctly at these separations. The option ranked 432/740, 304/488 and 136/232. No improvement with increasing displacement held across both methods. For a predicted change below 0.25 dB in magnitude, PO was right on 901/1,236 and the option on 704/1,215. At 0.5 dB or above PO was right on 23/159 and the option on 124/124. The latter 124 are all oblique HH, selected with knowledge of the numerical reference. This is insufficient evidence for a general confidence threshold. All screened nominal changes were below 0.436 dB in magnitude.

**Absolute error and ordering give different answers.** The finer 1,728 individual levels had 1,160 PO misses and 864 option misses. Of 1,052 screened individual levels, misses fell from 484 to 376, 108 gains with zero losses. Absolute errors grew on 356. All these levels fall within 10 dB of the corresponding azimuth peak. For ordering, switching to the option corrected 168 directions of change and spoiled 257. Four PO change errors over 3 dB were rotational repeats of the same pair. The [raw and sign-only results](refined/ranking.csv) retain the less settled cases.

### Two single looks

| +4 to +7 mm | Nominal dBsm (change) | PO dBsm (change) | Option dBsm (change) | Depth at +4 | Six changes |
|---|---|---|---|---:|---|
| 300° / 0° VV | −11.514 → −11.597 (−0.082) | −11.955 → −11.896 (+0.059) | −12.196 → −12.102 (+0.094) | 0.037 dB | −0.082 to −0.069 dB |
| 65° / +60° HH | −25.104 → −25.053 (+0.052) | −37.272 → −40.451 (−3.179) | −34.791 → −32.965 (+1.826) | 5.563 dB | +0.052 to +0.075 dB |

On the first cut the PO level errors are −0.440 and −0.299 dB. Its change is wrong by +0.141 dB, enough to reverse the order. Largest endpoint range 0.1105 dB. The coarser solutions also gave a negative change. On the second cut the PO change error is −3.231 dB and the largest endpoint range 0.498 dB. All counts use unrounded levels.

## Individual cuts and resources

Finer references [4](refined/cuts_4_3.png) · [5](refined/cuts_5_3.png) · [6](refined/cuts_6_3.png) · [7](refined/cuts_7_3.png)

First comparison [−3](cuts_-3_3.png) · [−2](cuts_-2_3.png) · [−1](cuts_-1_3.png) · [0](cuts_0_3.png) · [+1](cuts_1_3.png) · [+2](cuts_2_3.png) · [+3](cuts_3_3.png) · [+4](cuts_4_3.png) · [+5](cuts_5_3.png) · [+6](cuts_6_3.png) · [+7](cuts_7_3.png) · [Change](change.png)

[All levels](levels.csv) · [Depth](depth.csv) · [Pair data](pairs.csv.gz) · [Rankings](ranking.csv) · [By sector](sector.csv) · [Size](size.csv) · [Tip shift](gap.csv) · [Timing](timing.csv) · [Finer timing](refined/timing.csv)

Across the eleven drawings the PO and option calls used 96.37 and 140.78 CPU seconds, respectively, or 226.33 and 320.18 elapsed seconds. Initial whole-body solves used 158.05 CPU seconds. Their shared process peaked at 607 MiB, so no separate memory difference can be attributed to the option. The additional held-back reference runs used 141.13 CPU seconds and up to 1,212 MiB. Timings omit plotting. Elapsed times depend on host load.

From the review checkout run `bash PO_REVIEW_6/R8/run.sh` on Linux with Git, g++, the project Python packages, SciPy, pandas and Matplotlib 3.7+. To replay both comparisons from the stored fields use `python -B PO_REVIEW_6/R8/score.py`.
