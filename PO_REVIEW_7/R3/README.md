# R3 · Following a reflected ray through a mirror

**A triangle can pass the tube-splitting test in one vertex order and fail it in another because the test checks two of its three sides. Checking all three and allowing for roundoff at joints cleared both reported mirror failures on the Round 6 sampling control.**

[Two local edits](trial.py) · [Ray trace](trace.py) · [Matching](match.py) · [All differing decisions](different_splits.csv) · [Held-back full-wave comparison](reference/totals.csv) · [Offline checks](check.py)

## Which result is the reference?

The application under test is [41aabfea](https://github.com/14cole/20261028_GRIM/tree/41aabfea436872bfef0e7a5c8cd0489cd7363c6a), including the new frequency grouping. Codex built the trials, traces and external controls outside GRIM. The symmetry reference for each method is its own level in the original pose. Turning the vehicle and the radar together, reflecting them together, or changing which vertex comes first in a triangle preserves co-polar level exactly. The expected change is 0 dB. Absolute physical uncertainty is unknown. The last section uses a separate numerical full-wave comparison.

The [Round 6 residual](../../PO_REVIEW_6/R4) was measured after a three-part sampling change. This review repeats that control on the newer submission, alongside the unaltered estimator. Automatic bounces, closed perfectly conducting surfaces and one CPU worker throughout. Azimuth increases from +x toward +y, elevation increases from the waterline. Reflect x by negating every CAD x coordinate and changing azimuth A to (180° − A) modulo 360°. The solver orients the triangles outward, reversing the order of their vertices under reflection.

| Trial | Changes relative to the submitted code |
|---|---|
| Stock | None |
| Local | All three sides in the bend and fan tests, plus a small joint-radius allowance |
| Quartered | [Earlier control](../../PO_REVIEW_6/R4/ties.py) with triangle subdivision based on body diameter, no cell grouping of first-surface rays and four equal subtriangles when the longest sides tie |
| Sides | Quartered plus the three-side test alone |
| Radius | Quartered plus the radius allowance alone |
| Combined | Quartered plus both local changes |

The local changes are isolated in memory on a temporary archive. The diameter in the earlier control is the largest pairwise vertex distance after shape construction. That calculation takes quadratic space and time, and disabling grouping removes a cap on ray work. This makes the combined trial a useful diagnostic on these meshes. Large assemblies need their own cost check.

## First unequal decisions

[All matched counts](decisions.csv) · [Ray events](rays.csv.gz) · [Per-launch complex returns](footprints.csv) · [Complex field checks](conservation.csv) · [Contact probes](junction.csv)

The trace labels each launched tube by triangle and all three corners of its footprint. Descendants keep the label through subdivisions and subsequent bounces. Undo the mirror before comparing positions. Within each original footprint, match each landing by reflection number, subdivision depth, launch and landing face, and both centers to a joint Euclidean tolerance of 10⁻⁹ m. The largest actual positional mismatch among matched rows is under 3.5 × 10⁻¹⁵ m. IDs and face numbers are zero-based. The trace stores coordinates in solver axes, in meters. The `root` column identifies each initial tube within a method.

For a landing, let u and v be the two side vectors stored from the designated first corner. The other side is w = v − u. The same subtraction gives its directional change and its change of normal. The [submitted test](https://github.com/14cole/20261028_GRIM/blob/41aabfea436872bfef0e7a5c8cd0489cd7363c6a/GRIM_Backend/po/calculation/mesh_estimate.py#L927-L975) takes the maximum of the two bend magnitudes on u and v. It also uses just these two sides for the fan, the relative change of landing slope. Reordering vertices can omit a different physical side from both maxima.

For bend B, the latest code rounds 2/B down to the nearest power of two in rad/m. A tube still allowed to subdivide splits for a wavenumber above that limit or a fan greater than 0.5. At 5 GHz the wavenumber is about 104.79 rad/m. The trial tests u, v and w together in both maxima, retaining the existing integration, angular frequency grouping and subdivision limits.

### Case 1057 · two swept wings · 786 triangles

At 161° versus 19°, 13° elevation, the first landing of every matched parent has the same split decision. **After the first halving, 28 of 59 matched landings differ.** The first differing split in original processing order is a child of launch 4514, base piece 9716 versus mirror piece 9613, from face 329 to face 112. Its two centers agree with their reflected counterparts to 9.8 × 10⁻¹⁷ m in the match metric.

| 5 GHz · launch 4514 | Bend u, m | Bend v, m | Bend w, m | Two-side limit | Original decision |
|---|---:|---:|---:|---:|---|
| Base | 0.004804 | 0.004804 | 0.019217 | 256 rad/m | Keep |
| Reflected | 0.004804 | 0.019217 | 0.004804 | 64 rad/m | Split |

The three-side limit is 64 rad/m on both. The contribution from this launch and its descendants differs by 0.001624 m in VV before the change. The quartered control sends 9,275 launches in one orientation and 9,290 in the other. Of these, 9,274 match. Their signed contributions sum to a VV field difference of magnitude 0.0134802 m. The unmatched set gives 0.0000225 m. The total magnitude is 0.0134884 m. Complex sums are taken before magnitudes. With both changes all 9,299 launches match, all matching split decisions agree, and the VV difference in later bounces is below 1.6 × 10⁻¹⁶ m.

An earlier, smaller difference occurs when preparing the launches. At pre-refinement piece 4207 on face 760, the distance to triangle 735 exceeds the joint search radius by 6.94 × 10⁻¹⁸ m. On the matching piece 3903 that signed gap is −3.47 × 10⁻¹⁸ m. The Boolean choice changes. Add 64 times double-precision machine epsilon times the extent to the search radius both for the candidate query and the final squared-distance test. This is 2.64 × 10⁻¹⁴ m on this case. The surface-rise test keeps the unexpanded radius. Fixing only this tie leaves a 7.017 dB VV discrepancy here. Checking the three sides alone reduces it to 0.006535 dB.

### Case 1043 · four fins · 648 triangles

At 213° versus 327°, 13° elevation, **16 of 2,497 matched first landings differ immediately**. The first such launch is 2807, face 144 to face 356. The original fan values along the three sides are 0.215302, 0.411321 and 0.626623. Reversing the winding swaps the last two values. The submitted pair gives maxima of 0.411321 and 0.626623, on opposite sides of 0.5. Both bend limits exceed 104.79 rad/m. Testing all sides therefore sends both to the same subdivision. Across all traced stages 36 decisions differ due to fan and eight due to bend. The combination clears all 44. The HH difference of 0.00109353 m in later bounces falls below 1.2 × 10⁻¹⁶ m.

The first surface and edges are left untouched by the two local edits. The trace sums per-tube fields with the solver's triangle phase integral and projects them onto the radar polarization basis. It checks the sum against the ordinary uninstrumented bounce call and the independently stored full-field difference. A single frequency was traced and the same two 5 GHz differences were checked in the four-frequency runs.

## Complete 5 GHz cuts on the two development cases

[Levels](sweep_levels.csv) · [Counts](sweep_totals.csv) · [Depth](sweep_depth.csv) · [Timing](sweep_timing.csv) · [Driver](sweeps.py)

Each case has 0° to 355° every 5° and six additional directions at 160.9°, 161°, 161.1°, 212.9°, 213° and 213.1°. Signed changes are reflected minus base. Depth uses the base peak on this 78-direction cut for the given body, method and polarization. The seven-direction test below uses its own peak. Levels are 10 log₁₀(4π |F|²) dBsm for a complex amplitude F in meters. A miss is an absolute difference over 3 dB, calculated without rounding or a depth exclusion.

| Case · azimuth · polarization | Method | Base dBsm | Reflected dBsm | Change dB | Depth dB |
|---|---|---:|---:|---:|---:|
| 1057 · 161° VV | Stock | −21.945 | −27.444 | −5.499 | 34.733 |
| | Local | −23.929 | −23.986 | −0.057 | 36.717 |
| | Quartered | −21.536 | −28.558 | −7.022 | 34.339 |
| | Combined | −24.552 | −24.552 | +1.85 × 10⁻¹³ | 37.355 |
| 1043 · 213° HH | Stock | −45.363 | −45.616 | −0.253 | 60.190 |
| | Local | −43.981 | −45.264 | −1.284 | 58.808 |
| | Quartered | −63.252 | −48.244 | +15.008 | 78.059 |
| | Combined | −49.457 | −49.457 | +2.90 × 10⁻¹² | 64.265 |

The previous quartered result at 1043 was +6.799 dB on 596312f7. The +15.008 dB result above is specific to the control on the newer version. The submitted path moved −0.253 dB on this look. The local fix alone made that difference larger.

| Trial | Mirror misses / 312 | Largest difference, dB | Base shifts over 3 dB vs stock | CPU s | Elapsed s | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| Stock | 8 | 7.382 | 0 | 13.81 | 50.25 | 114.7 |
| Local | 0 | 2.150 | 2 | 15.07 | 44.77 | 115.4 |
| Quartered | 9 | 15.008 | 14 | 17.44 | 47.06 | 127.7 |
| Combined | 0 | 2.51 × 10⁻⁹ | 15 | 16.92 | 66.81 | 126.5 |

Four of the eight stock misses lie 30–40 dB down, two at 40–50 and two at 50–60. The local edits bring all eight within 3 dB and add no misses, but 83 of the 312 discrepancies increase by more than 0.000001 dB. Combining the edits with the earlier sampling removes all nine quartered misses. Six original predictions shift by more than 3 dB relative to quartered. The body and its reflection each require one call per trial.

[1057 · stock and local](plots/local_1057.png) · [1057 · quartered and combined](plots/sweep_1057.png) · [1043 · stock and local](plots/local_1043.png) · [1043 · quartered and combined](plots/sweep_1043.png)

![Levels and signed mirror changes at 5 GHz for the swept pair](plots/sweep_1057.png)

## Test against repeated and new bodies

[All levels](levels.csv) · [Misses](misses.csv) · [Totals](totals.csv) · [By group](groups.csv) · [Development trials](development.csv) · [By case, frequency and polarization](summary.csv) · [Depth bands](depth.csv) · [Cost](timing.csv)

The [fixture generator](../../PO_REVIEW_2/R11/shapes.py) uses seed 140081000 plus case number and the original CAD coordinates before random pose and rounding. In addition to cases 1057 and 1043, this test repeats the other 13 bodies from Round 6 R4. The five new inputs were specified before inspecting their fields. They cover one member of every attachment family. No additional trial changes followed their results.

Each drawing has VV and HH at 2, 5, 5.0001 and 10 GHz, azimuths 11°, 11.0001°, 37°, 79.5°, 103°, 161° and 213°, elevation 13°. For each of 56 samples test a mirror, a 33° rotation around +z and moving the last vertex to the first position in every triangle without changing the winding. The differences subtract the matching untransformed level. Depth uses the largest untransformed return on the seven-angle cut at that frequency and polarization. Near duplicates are retained and correlated. The original-pose changes reported below count each sample once, across all three transformations.

**All 20 bodies** gave 1,120 tests per operation. Gains and losses count crossings of 3 dB relative to stock. Each timing covers construction and solution in all four poses, 80 calls in a fresh process per trial. The elapsed times differ greatly with machine load. The CPU times come from single runs and do not resolve a small speed difference.

| Trial | Mirror misses | Turn misses | Cycle misses | Gained / lost | Worst change, dB | CPU s | Elapsed s | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Stock | 16 | 45 | 7 | — | 12.238 | 85.19 | 296.44 | 163.8 |
| Local | 6 | 48 | 9 | 15 / 10 | 11.855 | 84.71 | 236.90 | 164.1 |
| Quartered | 5 | 0 | 0 | 66 / 3 | 15.107 | 94.53 | 299.24 | 176.2 |
| Combined | 0 | 0 | 0 | 68 / 0 | 2.082 | 86.53 | 186.93 | 175.9 |

The local edits clear ten mirror misses with zero new mirror misses. They add eight turn misses and two cycle misses, and clear five turn misses. Across all three operations, 1,069 differences increase by more than 0.000001 dB. The combined trial has 27 such increases. Original levels moving by more than 3 dB against stock number 0 for local, 35 for quartered and 37 for combined, out of 1,120. Five combined levels move that far relative to quartered. The 68 stock failures split 7, 8, 27, 17 and 9 over successive 10 dB depth bands starting from the peak. The local counts are 4, 11, 22, 15 and 11. The five quartered failures include two at 60–70 dB depth.

On the two development cases, the earlier quartered control misses four of the 112 mirror tests. Adding just the radius allowance still misses four. Adding just the three-side test misses none, but 16 still differ by more than 0.000001 dB. Both edits together leave a maximum mirror difference below 5 × 10⁻¹² dB there.

**Five new bodies** gave 840 comparisons. Of the ten stock misses, two were mirrors, six turns and two cycles. Local clears one mirror and adds no misses. Quartered and combined clear all ten, with maximum discrepancies of 1.799 and 0.663 dB respectively. Of 280 original levels, zero local and seven combined move by more than 3 dB vs stock. The combined trial took 24.48 CPU seconds vs 22.89 stock. The corresponding peak memory figures for their full processes were 175.9 and 163.8 MiB.

Here is the largest stock discrepancy on the five new bodies alongside the largest new local failure on the repeated bodies. Both are 10 GHz, 13° elevation, VV with a 33° turn. Case 1171 has two sets of fins and 1,112 triangles. Case 1089 also has two sets and 846 triangles.

| Case · original azimuth → turned | Trial | Original dBsm | Turned dBsm | Δ dB | Depth dB |
|---|---|---:|---:|---:|---:|
| 1171 · 37° → 70° | Stock | −28.574 | −36.145 | −7.571 | 20.091 |
| | Local | −27.992 | −34.329 | −6.337 | 20.045 |
| | Combined | −30.763 | −30.763 | −2.18 × 10⁻⁹ | 22.722 |
| 1089 · 79.5° → 112.5° | Stock | −41.162 | −43.457 | −2.295 | 35.284 |
| | Local | −39.690 | −44.496 | −4.806 | 33.710 |
| | Combined | −41.615 | −41.627 | −0.013 | 35.121 |

For every case, [the input table](stock_cost.csv) lists triangle counts, solid counts, mesh regularity, nose shape, attachment family and ray counts. The plots show all three transformations at the frequency of the largest stock discrepancy. All frequencies are in the tables.

| Set | Individual levels and signed errors over azimuth |
|---|---|
| Development | [1057](plots/case_1057.png) · [1043](plots/case_1043.png) |
| Repeated | [0](plots/case_0.png) · [13](plots/case_13.png) · [18](plots/case_18.png) · [23](plots/case_23.png) · [32](plots/case_32.png) · [39](plots/case_39.png) · [49](plots/case_49.png) · [55](plots/case_55.png) · [64](plots/case_64.png) · [78](plots/case_78.png) · [1074](plots/case_1074.png) · [1089](plots/case_1089.png) · [1107](plots/case_1107.png) |
| New | [1126 · four](plots/case_1126.png) · [1145 · swept pair](plots/case_1145.png) · [1167 · three](plots/case_1167.png) · [1171 · two sets](plots/case_1171.png) · [1196 · fairing](plots/case_1196.png) |

## What still changes

[Complex residuals](residual.csv) · [Term separation](residual.py) · [Edge grouping](edge_groups.py) · [Per-segment contributions](edge_groups.csv)

For the combined trial, all transformations with a difference above 0.000001 dB occur on two bodies. Suppressing later bounces and then setting edge weights to zero isolates three components by subtraction. At each largest discrepancy below, the change comes from the first edge term. The surface and subsequent bounces change by less than 4 × 10⁻¹⁶ m. This is where I would investigate next.

| Case · triangles | Operation | 2 GHz · az / el HH | Base dBsm | Transformed dBsm | Δ dB | Depth dB | Edge change, m |
|---|---|---|---:|---:|---:|---:|---:|
| 1089 · 846 | Mirror | 37° / 13° | −23.325 | −23.585 | −0.260 | 24.202 | 0.00080053 |
| 1089 · 846 | Turn 33° | 37° / 13° | −23.325 | −21.243 | +2.082 | 24.202 | 0.00664435 |
| 1167 · 706 | Cycle vertices | 213° / 13° | −37.076 | −36.413 | +0.663 | 23.664 | 0.00036756 |

Undo each transformation, group edge pieces by unordered endpoints rounded to 10 decimal places in meters, and sum their complex HH contributions at 2 GHz. For case 1089, only four segments change by more than 10⁻¹⁰ m. Each is 18.42 mm long, with axial midpoint between 1.547 and 1.601 m on a 1.610 m model. The contribution disappears on the 33° turn. The total edge count changes from 506 to 482 pieces. On mirroring the count stays at 506 but the four groups still change. On the new three-fin case 1167 there are 54 such groups, with 1,092 edge pieces before and after. This locates the residuals without establishing which representation is closer to a physical return.

Two [single-look probes](edge_probes.csv) hold the surface and later returns fixed. The [probe script](edge_probes.py) changes how edge geometry is computed. These probes isolate sensitivity and have no performance or accuracy claim.

* **1089** stores the rounding resolution during shape construction, before the trial substitutes the diameter. That resolution is 0.1610 mm in the original pose and 0.1398 mm after turning. The change flips the weight returned by `Roundings._ends_flat` on the bend between faces 190 and 488 from 1 to 0. The local radius of 0.551 mm is below the floor of five times that resolution in both poses. Holding the resolution at 0.1612 mm from the diameter restores the weight and all 24 pieces. The turned level becomes −23.585 dBsm (−0.260 dB), leaving the same discrepancy as the mirror. Its cause is still open.
* **1167** cycles the vertices. Letting every bend represent itself in the cell grouping within `Roundings._ends_flat` changes the cycled level from −36.413 to −37.076 dBsm. The difference becomes +0.00000053 dB. Bypassing grouping only in the later call within `Roundings.joined` leaves +0.663 dB. All three tests produce 1,092 pieces per orientation.

## Physical control on two separate conductors

[Reference and all results](reference/levels.csv) · [Totals](reference/totals.csv) · [By cut](reference/summary.csv) · [Depth](reference/depth.csv) · [Resource use](scale_timing.csv)

Use the [Round 6 whole-vehicle references](../../PO_REVIEW_6/R5/geometry.md) built by Codex outside GRIM. A 240 × 48 mm body with an ogive and a tapered tail carries either four swept fins or two unequal offset fins. Use 5,248 and 4,408 triangles respectively in the estimator. These short perfect conductors are 2.4 wavelengths long at 3 GHz. Use 3 and 5 GHz, 72 azimuths from 0° to 355° by 5°, elevations −60°, 0° and +60°, VV and HH. The comparison subtracts the nominal whole-surface electric field integral equation solution. Depth uses its peak over azimuth. The numerical screen requires all six whole-body solutions, two equations on three meshes, to span at most 0.5 dB. That spread measures numerical sensitivity. Physical uncertainty remains unknown.

| Body | Screened | Stock / local / combined misses over 3 dB | Levels and signed errors |
|---|---:|---:|---|
| Four fins | 516 | 160 / 160 / 160 | [3 GHz](plots/external_quad_3.png) · [5 GHz](plots/external_quad_5.png) |
| Two unequal fins | 575 | 239 / 239 / 239 | [3 GHz](plots/external_offset_3.png) · [5 GHz](plots/external_offset_5.png) |

No screened result crossed 3 dB in either direction. On the unequal body at 5 GHz, 320°/+60° HH, the reference was −37.530 dBsm, 2.574 dB down, with 0.327 dB spread. Stock and local both gave −46.307 dBsm (−8.777 dB). Combined gave −46.018 dBsm (−8.488 dB). The 0.289 dB movement was the largest screened base change for the combined trial. All 1,728 samples together gave 877, 875 and 874 misses. The two or three gains lie outside the screen. Among the screened samples, 33 local and 101 combined absolute errors grew by more than 0.01 dB compared with stock. Another 85 and 142 shrank by more than 0.01 dB. The largest increase was on the unequal body at 3 GHz, 20°/+60° HH. The reference was −23.406 dBsm, 0.697 dB down, with 0.413 dB spread. Stock gave −59.689 dBsm (−36.283 dB) and combined −59.883 dBsm (−36.477 dB).

CPU times were 17.80, 17.83 and 16.98 seconds and peak process memory 133.3, 134.2 and 140.5 MiB, respectively. The same jobs took 60.68, 57.32 and 59.55 elapsed seconds on a shared machine.

**Decision.** Test all three sides and allow for floating-point roundoff in both joint proximity comparisons together with the sampling corrections. The two local edits by themselves leave 63 of 3,360 symmetry checks outside 3 dB and introduce ten failures. The combined trial improves repeatability at a measured cost of about 12 MiB extra peak memory in this grid. No benefit in physical accuracy is established on the screened full-wave sample. The first edge term near the tip of case 1089 deserves its own test before extending the trial.

## Reproduction

Run `bash PO_REVIEW_7/R3/run.sh` from the review checkout with Linux, Git, the project Python requirements, SciPy, NumPy, pandas and Matplotlib 3.7+. The script extracts a pinned application archive into temporary space and reuses the archived whole-body arrays. The [local diff](local.diff) shows only the two local changes, with line endings normalized for review. The [generator](make_patch.py) emits a patch with the source file's actual line endings. The runner checks it with `git apply --check` in the archive. All solver substitutions are in memory.

Run `python -B PO_REVIEW_7/R3/check.py` to verify saved evidence offline with NumPy and pandas. Timings exclude analysis and plotting. Peaks are per-process high-water marks and include earlier calls to the same process. The shared Linux guest ran other analyses concurrently, with varying load. Signed differences and counts use unrounded values.
