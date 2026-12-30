# R4 · Repeat the 1,000 geometry checks and test equal looks on 15 vehicles

**All 31 earlier radius errors over 1% cleared, but turning the vehicle and radar together still moved 41 of 840 levels by over 3 dB, including four within 10 dB of the sampled peak.**

[All mesh checks](shapes.csv) · [Outline comparison](outlines.csv) · [Strict suite](strict/observations.json) · [All field comparisons](levels.csv) · [By case](summary.csv) · [Totals](totals.csv) · [Depth](depth.csv) · [Trial gains and losses](movement.csv) · [Matched costs](timing.csv)

Codex built these comparisons outside GRIM against [596312f7](https://github.com/14cole/20261028_GRIM/tree/596312f7cd24237c1eed5d1fa55338bdf1d68f03). Each reference uses either a known input dimension or the same method before a geometric or electromagnetic transformation with exactly zero expected level change after normalization. None measures absolute physical error. All scores use unrounded levels. Weak returns remain in the counts.

## Independent acceptance suite

The earlier [15 checks](../../PO_REVIEW_3/R2) gave **nine passes and six failures** on the new submission, the same status as on 47475c63. All controls passed. The joint-list fixture and both outline regressions passed. The slot in [R1](../R1) is a different input. Of 238 field comparisons including controls, five shifted by over 3 dB. One was 20–30 dB below the peak, two were 40–50 dB down and two were 50–60 dB down. All three ranges include the lower bound.

| Test | Triangles | GHz | Original az / el / pol | Original dBsm | Changed dBsm | Δ dB | Depth dB |
|---|---:|---:|---|---:|---:|---:|---:|
| Turn case 39 | 840 | 10 | 79.5° / 13° VV | −49.166 | −39.551 | +9.615 | 44.481 |
| Mirror case 39 | 840 | 10 | 79.5° / 13° VV | −49.166 | −55.991 | −6.825 | 44.481 |
| Flip example diagonals | 3,664 | 10 | 222° / 60° HH | −40.457 | −33.802 | +6.655 | 53.531 |
| Mixed zero impedance | 12 | 1.018 | 20° / 0° VV | −26.59669 | −26.60628 | −0.00959 | 4.164 |

[Strict levels](strict/levels.csv) · [Depth](strict/depth.csv) · [Transform plots](strict/motion.png) · [Frequency plots](strict/frequency.png) · [Resources](strict/cost.json)

The example has 1,082 flipped interior diagonals on coplanar faces. That criterion still fails on two of 22 levels. The metal test changes just a separate 1 GHz row to zero impedance. Its 0.00959 dB shift exceeds the strict 0.000001 dB independence threshold and stays below 3 dB. The remaining two failures concern the three missing raw corner edges below and the earlier six-file selection test. The latter still leaves files 2–6 in Plotting without a modal prompt. Five files work. The five-slot limit is intentional. The criterion tests displacement of a prior selection. All files survive on disk.

## Geometry

[Generator](../../PO_REVIEW_2/R11/shapes.py) · [Current runner](survey.py) · [Counts and cost](mesh_summary.csv)

Cases 0–999 repeat the Round 2 inputs, seed 140081000 + case. Each uses 24, 32, 40 or 48 sides, one of four front profiles, and one of five attachment arrangements. These include a swept pair, three or four panels, forward plus rear panels and a closed side fairing. Open ducts are outside this sample. The 80 combinations of family, nose, regular or irregular mesh, and single or touching solids repeat through this sequence. The survey applies the same pose, translation and binary32 rounding schedule as Round 2.

All 1,000 enter the checks for exceptions, component count, closure, raw right-angle tip corners and stray sharp candidates in a selected smooth band. The expected corner positions come from the generator with a coordinate tolerance of one millionth of body length. Outline recognition was repeated on 185. This set contains all 31 earlier radius discrepancies over 1%, the first 80 inputs and another 80 spread across later poses. For j = 0 to 79 the second block uses case 80 × (1 + ((7j + 3) mod 11)) + j. The sets overlap. The runner skips the outline function entirely on the other 815 meshes. Blank columns denote untested outlines. This keeps wall time available for the field checks and precludes estimating the rate of new outline errors across all 1,000.

The 1,000 meshes have 544 to 1,428 triangles with lengths of 0.373 to 2.569 m and radii of 33.0 to 101.0 mm. No crashes, wrong component counts, open components or unexpected sharp edges in the smooth band. **Three expected corners out of 8,688 are still missing**, one each on cases 39, 787 and 851. All three have irregular meshes and separate solids. These are raw sharp candidates. The test says nothing about the size of the associated field contribution.

All 185 probes found a round outline. The largest absolute errors in radius, axial span and axis direction were 0.10264%, 0.04102% and 0.00960° or less. The largest center offset was below 0.176% of radius. Case 372, an ogive with forward and rear panels on a 768-triangle mesh, has an input radius of 48.96739 mm. Its recovered radius went from 100.24959 to 48.96739 mm. These tests check dimensions and alignment. A complete profile could still differ between its endpoints.

## Equal looks on transformed vehicles

[Original and new groups](by_set.csv) · [Matches to Round 2](prior.csv) · [Case 39](plots/case_39.png) · [Case 1074](plots/case_1074.png) · [Duality](plots/duality.png) · [All plots](plots)

The field checks repeat the ten [Round 2](../../PO_REVIEW_2/R11) meshes 0, 13, 18, 23, 32, 39, 49, 55, 64 and 78. They add cases 1043, 1057, 1074, 1089 and 1107, one per attachment family. The five additions all have conical noses. The field checks use the original coordinates before the geometry survey's pose and rounding steps. They exercise the submitted PO mesh path with automatic bounces and rotation to the radar polarization basis.

At 13° elevation above the waterline the sampled azimuths are 11°, 11.0001°, 37°, 79.5°, 103°, 161° and 213° from +x toward +y. Each mesh has VV and HH at 2, 5, 5.0001 and 10 GHz. This gives 56 samples per mesh per law. The near duplicates count separately. The counts do not estimate independent probabilities. Depth is the peak minus level in the original sampled cut at fixed case, frequency, elevation and polarization. The strict suite has a different set of sampled angles. Signed change is transformed minus original. A miss is an absolute change greater than 3 dB.

| Test | VV misses | HH misses | All | Largest absolute change |
|---|---:|---:|---:|---:|
| Turn by 33° about +z and add 33° to radar azimuth | 18/420 | 23/420 | 41/840 | 12.238 dB |
| Negate x and use 180° minus radar azimuth | 8/420 | 4/420 | 12/840 | 8.456 dB |
| Double all lengths, halve frequency and divide field by two | 0/420 | 0/420 | 0/840 | 1.18 × 10⁻¹² dB or less |
| Replace normalized Z = 0.48 + 0.26i by 1/Z and swap VV and HH | 0/420 | 0/420 | 0/840 | 1.42 × 10⁻¹² dB or less |

Only the duality check uses a coating. Moving from 11° to 11.0001° changed 0/120 levels by over 3 dB, maximum 0.01453 dB. Moving from 5 to 5.0001 GHz changed 0/210 levels by over 3 dB, maximum 0.06582 dB. These two comparisons test local sensitivity and have no exact zero target.

| Depth, dB | Turn misses / looks | Mirror misses / looks |
|---|---:|---:|
| 0 to <10 | 4/374 | 1/374 |
| 10 to <20 | 5/267 | 2/267 |
| 20 to <30 | 15/145 | 4/145 |
| 30 to <40 | 11/45 | 2/45 |
| 40 to <50 | 6/9 | 3/9 |

The 2,460 matched comparisons in prior.csv show 24 → 21 turn misses and 7 → 7 mirror misses on the original ten. Only signed changes are compared across versions. Round 2 used a different peak for depth. The five additional meshes produced 20/280 turn misses and 5/280 mirror misses.

| Case · test | Triangles | GHz | Original az / el / pol | Original dBsm | Transformed dBsm | Δ dB | Depth dB |
|---|---:|---:|---|---:|---:|---:|---:|
| 49 · turn | 1,298 | 10 | 11° / 13° HH | −26.310 | −21.406 | +4.904 | 8.805 |
| 78 · mirror | 1,020 | 10 | 213° / 13° HH | −43.190 | −34.734 | +8.456 | 28.386 |
| 1074 · turn | 740 | 10 | 213° / 13° VV | −35.687 | −47.924 | −12.238 | 37.100 |
| 1057 · mirror | 786 | 5 | 161° / 13° VV | −21.945 | −27.444 | −5.499 | 21.964 |

![Levels and signed changes on case 1074](plots/case_1074.png)

## Which sampling choices matter?

[Driver](laws.py) · [Tie splitting](ties.py) · [Counts](tied_edges.csv) · [Paired comparisons](paired.csv) · [Turning](plots/turn.png) · [Mirroring](plots/mirror.png)

Removing later bounces on the same prepared bodies leaves 23/840 turn misses and 5/840 mirror misses. Of 1,680 comparisons, 39 come within 3 dB and 14 leave that range. This rules out later bounces as the only source of inconsistency.

The submitted length scale is the longest span along any coordinate axis. On case 39 a turn alone changes that span from 1.81531 to 1.62289 m. First-surface pieces increase from 33,367 to 45,919 and ray tubes from 21,056 to 31,376. Some first-surface rays represent neighbors chosen in an axis-aligned grid. A further choice occurs in [longest-side subdivision](https://github.com/14cole/20261028_GRIM/blob/596312f7cd24237c1eed5d1fa55338bdf1d68f03/GRIM_Backend/po/calculation/mesh_estimate.py#L670-L686). An exact or near tie can choose a different side after reordering or rotation.

The external tests change the sampling on in-memory copies only. They retain automatic bounces.

1. **Diameter** replaces the span after MeshShape construction with the largest pairwise distance among unique vertices. The earlier welding and feature tests keep their original tolerances. Computing every pair is practical on these small fixtures and costs quadratic memory and time.
2. **Separate** turns off the cell grouping of first-surface rays. Each eligible piece gets its own ray. Both combines this with diameter.
3. **Quartered** also splits a triangle requiring subdivision into four by joining all side midpoints when two or more longest sides agree to relative tolerance 10⁻¹². It applies to surface pieces, ordinary tubes and the extra splitting at joints. A unique longest side keeps the usual bisection. On case 39 the original pose encountered 9,441 ties during surface subdivision alone.

The development group contains 39, 78, 1043 and 1089. Each row compares to the same submitted looks. Gains and losses count crossings of 3 dB for turn and mirror combined. The last column compares each variant with the submitted prediction **before** any turn or mirror. This column quantifies the risk of moving a previously good prediction.

| Sampling | Turn misses / 224 | Mirror misses / 224 | Gained / lost, 448 | Base changes over 3 dB / 224 |
|---|---:|---:|---:|---:|
| Submitted | 18 | 6 | — | — |
| Diameter | 9 | 7 | 18 / 10 | 7 |
| Separate | 16 | 3 | 10 / 5 | 1 |
| Both | 5 | 4 | 17 / 2 | 4 |
| Quartered | 0 | 2 | 24 / 2 | 10 |

The fixed three-part test was applied to three held-back inputs, a swept pair (1057), three fins (1074) and a fairing (1107). **Turn misses fell from 8/168 to zero. The same two mirror misses remained out of 168.** No new misses, eight gained. Eight of the 168 original predictions changed by over 3 dB, maximum 5.179 dB. The worst turn difference after the trial was 1.641 dB. The worst mirror difference increased from 5.513 to 7.022 dB.

| Case · quartered | Triangles | GHz | Original az / el / pol | Original dBsm | Transformed dBsm | Δ dB | Depth dB |
|---|---:|---:|---|---:|---:|---:|---:|
| 39 · turn | 840 | 10 | 79.5° / 13° VV | −48.151 | −48.036 | +0.115 | 43.819 |
| 1043 · mirror | 648 | 5 | 213° / 13° HH | −54.615 | −47.816 | +6.799 | 54.960 |
| 1074 · turn | 740 | 10 | 213° / 13° VV | −37.334 | −37.005 | +0.329 | 38.798 |
| 1057 · mirror | 786 | 5 | 161° / 13° VV | −21.536 | −28.558 | −7.022 | 21.461 |

[Held-back turn](plots/variant_1074.png) · [Held-back mirror](plots/variant_1057.png) · [Complex separation](residual.py) · [Term changes](residual.csv)

On 1043 and 1057, [repeat runs](residual.npz) separate the first surface, first edge contribution and later bounces by first suppressing later bounces and then zeroing the edge shares. Subtract in complex field units. Over 112 comparisons the mirrored surface and edge terms agree to 2.82 × 10⁻¹⁴ m and 4.17 × 10⁻¹⁴ m or better, respectively. The four misses come from later bounces, two near-identical frequency samples on each body. At the 1057 example the later-bounce field changes by 0.0134884 m. This locates the remaining discrepancy in the calculation. It does not identify the first unequal ray or establish which result is closer to a measurement.

**Decision.** Keep an invariant length and symmetric handling of tied sides in the next trial. Trace the later reflected rays on 1057 at 161° and its mirror at 19° before considering this ready for GRIM. The present test neither bounds absolute error nor justifies removing the cap on traced rays for large jobs.

## Resources and reproduction

[Input costs](stock_cost.csv) · [All variants](timing.csv) · [Held-back calls](validation_cost.csv)

One worker on shared Linux. The geometry survey used 185.62 CPU s, 567.82 elapsed s and 99.77 MiB peak. The strict suite used 20.69 CPU s, 70.23 elapsed s and 326.82 MiB peak. The full field run including the controls, reciprocal impedances, scale and one-bounce diagnostics used 131.79 CPU s, 434.51 elapsed s and 166.14 MiB peak. Trial costs below cover matched original, turn and mirror calls including geometry setup and the initial automatic field computation. They exclude control calls, later term separation, plotting and file output. Peaks are process high-water marks and include earlier calls in each process. The submitted run includes extra controls, so lower trial peaks do not establish a memory saving. Elapsed times reflect variable load.

| Sampling | Calls | CPU s | Elapsed s | Peak MiB |
|---|---:|---:|---:|---:|
| Submitted | 12 | 15.65 | 46.13 | 166.14 |
| Diameter | 12 | 14.31 | 60.77 | 136.04 |
| Separate | 12 | 16.51 | 64.13 | 147.33 |
| Both | 12 | 14.96 | 51.06 | 139.32 |
| Quartered | 12 | 17.11 | 45.25 | 160.80 |
| Submitted, held back | 9 | 10.24 | 26.56 | 166.14 |
| Quartered, held back | 9 | 10.75 | 21.12 | 155.29 |

From the review checkout on Linux run `bash PO_REVIEW_6/R4/run.sh` with Git, the project's Python dependencies, NumPy, SciPy, pandas and Matplotlib 3.7 or later. The script unpacks the pinned submission in scratch space and verifies import paths. It accepts a completed strict run with reported failures, rejects bad controls and checks the precise six-failure set afterward. Repeating the solves replaces review outputs and timings. Use `python -B PO_REVIEW_6/R4/check.py` to verify saved data offline or `python -B PO_REVIEW_6/R4/score.py` to regenerate field tables and plots. Complex arrays in each method's NPZ are indexed by case and operation, then azimuth, frequency and polarization. Scale fields are stored before division by two. The validation archive applies the quartered variant. The original flag in the tables distinguishes the ten Round 2 IDs from the five new ones.
