# R6 · What changes when the same mesh is described differently?

**Two external normalizations cleared 51 symmetry misses and 15 diagonal misses on their respective tests, yet both left the same 399 of 1,091 screened full-wave samples outside 3 dB.**

[Every paired level and signed change](levels.csv) · [Misses](misses.csv) · [Totals](totals.csv) · [Development and held-back](samples.csv) · [By drawing, frequency and polarization](summary.csv) · [Depth](depth.csv) · [Diagnostic code](fixes.py) · [Independent stress tests](cross.csv)

I tested the [153e3a44 submission](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) from an unmodified archive. Codex built these controls and experiments outside GRIM. The trials run separately. Each has a specific purpose, and each has a separate test for regressions. The larger [Round 7 diagnostic](../../PO_REVIEW_7/R3) disabled the ray cap and computed an all-pairs diameter. Both new trials retain the standard ray limit and avoid that diameter calculation.

## Reading the comparisons

Azimuth starts on +x and increases toward +y. Elevation increases from the waterline. Each antenna look contributes VV and HH. For complex amplitude F in meters the level is 10 log₁₀(4π |F|²) dBsm. Signed differences subtract the indicated control for each method. Depth uses the largest control level over that method's sampled azimuths for the same drawing, frequency, elevation and polarization. The extra azimuths change some peak depths from those in Round 7 on a sparser cut. No sample is dropped for being weak. A miss exceeds 3 dB in magnitude and a shift exceeds 0.000001 dB.

Physical equivalence predicts zero change for these transformations within exact arithmetic on the ideal shape. Such checks measure repeatability. A control mesh cannot determine absolute physical error. The whole-body comparison below gives an independent numerical check with a sensitivity screen. The columns for surface, edge and later reflections give magnitudes of complex differences in meters where those contributions were saved. Their magnitudes do not add. The reference change column separately measures how much the control itself moved under a trial.

## 1. Rotation, reflection and vertex order

[Submitted costs and meshes](stock_cost.csv) · [Body frame costs](pose_cost.csv) · [Saved fields](pose_motion.npz) · [Driver](motion.py)

The [Round 2 geometry generator](../../PO_REVIEW_2/R11/shapes.py) seeds the drawing with 140081000 plus the case number. Here the meshes use its unrounded coordinates before the random global pose. At 2, 5 and 10 GHz with automatic bounces on bare metal, test elevation +13° and 18 azimuths, every 30° from 0° to 330° plus 11°, 37°, 79.5°, 103°, 161° and 213°. For each sample turn the vehicle and look 33° around +z, mirror x and change azimuth to 180° minus azimuth, or cycle the starting vertex of each triangle by one.

On case 39 the turn changes the longest coordinate span from 1.81531 to 1.62289 m. The same facets now get 45,919 first-surface pieces instead of 33,367 and 31,376 tubes instead of 21,056. The submitted method divides by the longest coordinate span and groups occlusion tests on an axis-aligned grid. Vertex order also changes longest-side ties and the sides used in bounce decisions. See the [Round 7 ray traces](../../PO_REVIEW_7/R3).

**Pose trial.** Compute the centroid of the set of triangle centers. Use the most distant center to define the first direction and the largest distance from that line to define the second. Orient the third direction toward the center farthest from the first two directions' plane. Ties within 10⁻¹⁰ relative distance use the first qualifying face. Apply this orthogonal coordinate change, including a reflection when needed, about the original origin. Express each radar polarization in the new coordinates, then project the returned matrix back to the radar basis. Round transformed coordinates to 10 decimal places in meters and look components to 12 before normalization. Cycle each triangle to start with its lexicographically first vertex. This is an experiment on closed three-dimensional solids. It depends on face ordering in ties and cannot be used unchanged for a plane or for dimensions approaching the rounding length.

| Operation | Submitted over 3 dB / 864 | Pose over 3 dB | Held-back misses / 540, before → after |
|---|---:|---:|---:|
| Turn | 32 | 0 | 15 → 0 |
| Mirror | 17 | 0 | 6 → 0 |
| Cycle | 2 | 0 | 0 → 0 |

The largest remaining change was less than 1.78 × 10⁻¹³ dB. All 51 gains were at least 30 dB down. Counts by consecutive 10 dB bands starting at 30 dB down are 10, 17, 9, 10 and 5. No losses on these tests. **29 of the 864 original levels themselves changed by more than 3 dB.** The new frame forces equivalent inputs to share a sampling grid. It provides no preference for that grid's absolute prediction.

| Case · triangles · GHz · az / el / pol | Submitted pair dBsm | Δ / depth dB | Pose pair dBsm | Δ / depth dB |
|---|---:|---:|---:|---:|
| 39 · 840 · 10 · 79.5° / +13° VV, turn | −49.166 → −39.551 | +9.615 / 65.451 | −38.519 → −38.519 | 0.000 / 54.810 |
| 1089 · 846 · 2 · 37° / +13° HH, turn | −23.043 → −20.126 | +2.917 / 26.380 | −24.072 → −24.072 | 0.000 / 27.376 |
| 1232 · 904 · 10 · 30° / +13° VV, turn | −60.756 → −35.976 | +24.780 / 77.921 | −37.502 → −37.502 | 0.000 / 54.688 |

The [recorded complex terms](stock_motion.npz) on case 39 at 79.5° VV give changes of about 0.00023 m on the surface and 0.00283 m on later bounces, with an edge change below 0.00001 m. At 37° HH on 1089 the edge change alone is 0.00766 m. A correction limited to subsequent reflections would leave the first-surface and edge discrepancies.

Levels and signed changes at the frequency of the largest submitted discrepancy per body follow. The full table contains every frequency. Development cases [39](plots/pose_39.png), [1089](plots/pose_1089.png), [1167](plots/pose_1167.png). Held-back cases [1201](plots/pose_1201.png), [1219](plots/pose_1219.png), [1232](plots/pose_1232.png), [1253](plots/pose_1253.png), [1266](plots/pose_1266.png).

## 2. Coplanar diagonals

[Submitted and alternative mesh fields](stock_motion.npz) · [Trial fields](planar_motion.npz) · [Cost](planar_cost.csv) · [Example and 1200](plots/flip_pair1.png) · [1216 and 1232](plots/flip_pair2.png)

At 10 GHz and +60° elevation use every 30° from 0° to 330° plus 45°, 89°, 144°, 222°, 265° and 310°. Use automatic bounces. The [Round 3 procedure](../../PO_REVIEW_3/R2/regressions.py) replaces disjoint diagonals on convex coplanar pairs, preserving area and signed volume. The 3,664-triangle example rocket and held-back cases 1200, 1216 and 1232 undergo 1,082, 520, 344 and 432 such replacements. In the tables d-1 denotes the example.

**Planar trial.** Keep the same vertices. For each interior edge of a convex coplanar pair test the sum of the cotangents of the two opposite angles. If negative beyond 10⁻⁹, exchange the diagonal. Within that tolerance choose the diagonal with the lexicographically smaller endpoint. Work in disjoint passes until the queue is empty, ordering face indices and cycling vertices consistently. Require both plane distances within 10⁻¹³ of the bounding box diagonal and verify area and signed volume to 2 × 10⁻¹¹ relative. This uses a local Delaunay criterion with a tie rule, on uniform closed manifolds only. A shared boundary of two materials or separate solids would need constraints before any remeshing.

The resulting ordered triangle arrays were identical within each pair, including the three held-back drawings. All 15 differences over 3 dB in 144 comparisons disappeared, including 10 of 108 held back. Three were 30–40 dB down, five 40–50, five 50–60, one 60–70 and one 70–80. Ten original predictions themselves moved more than 3 dB. At the worst held-back sample on 1232 the later reflection term changed by 0.004632 m under the original diagonal flip. The surface change was 0.000088 m and the edge change was below 10⁻¹⁵ m.

| Case · azimuth, +60° HH | Submitted pair dBsm | Δ / depth dB | Planar pair dBsm | Δ / depth dB |
|---|---:|---:|---:|---:|
| Example · 89° | −37.911 → −33.041 | +4.870 / 50.984 | −33.761 → −33.761 | 0 / 46.815 |
| Example · 222° | −40.457 → −33.802 | +6.655 / 53.530 | −34.642 → −34.642 | 0 / 47.696 |
| 1232 · 60° | −55.366 → −34.953 | +20.413 / 70.973 | −34.730 → −34.730 | 0 / 50.335 |

## 3. Tip edges lost in the normal replacement

[Construction and controls](corners.py) · [Submitted normals](corners_stock.csv) · [Protected normals](corners_trial.csv) · [Unsplit controls](corners_parent.csv)

On the three [prior failures](../../PO_REVIEW_3/R2), two incident triangles meet at 90°. A vertex placed just inside one of the original panels divides that triangle into three smaller ones. The triangle against the true tip is so thin that [MeshShape._straighten](https://github.com/14cole/20261028_GRIM/blob/153e3a44f76f37cbc9c5ed317077da4fc6289f6e/GRIM_Backend/po/calculation/mesh_estimate.py#L633-L663) copies the normal across the tip onto it. The turn used to classify the tip becomes zero.

| Case and azimuth plot | Mesh / unsplit triangles | Tip index | Minimum altitude, mm | Smoothing threshold, mm |
|---|---:|---:|---:|---:|
| [39](plots/tip_39.png) | 840 / 838 | 5 | 0.09323 | 0.18153 |
| [787](plots/tip_787.png) | 1,274 / 1,272 | 0 | 0.13484 | 0.13592 |
| [851](plots/tip_851.png) | 1,120 / 1,118 | 6 | 0.06581 | 0.17038 |

**Trial.** Preserve a thin triangle's own normal if it has at least two neighbors that exceed the width threshold and agree with its geometric normal to a dot product above 1 − 10⁻⁷. This protects the thin triangle in an otherwise flat panel without disabling strip smoothing globally. It restored all three missing edges among 32 surveyed. It has no special protection against a fan of multiple adjacent slivers.

For each original fixture, collapse only the offending three-triangle fan to recover the reference. On five new regular meshes insert such a vertex against every long tip edge and use the original unsplit drawing as reference. Check area and signed volume before comparing fields. The test uses four ratios of inserted altitude to threshold, 0.20, 0.50, 0.95 and 1.25. All 44 edges disappeared at each of the first three ratios, and all 44 remained at 1.25. The trial recovered the 132 losses and preserved the 44 controls. These cases were constructed to isolate that threshold.

| Held-back case and azimuth plot | Inserted / original triangles | Tip edges tested per ratio |
|---|---:|---:|
| [1280](plots/tip_1280.png) | 928 / 912 | 8 |
| [1296](plots/tip_1296.png) | 728 / 720 | 4 |
| [1312](plots/tip_1312.png) | 740 / 728 | 6 |
| [1328](plots/tip_1328.png) | 624 / 592 | 16 |
| [1344](plots/tip_1344.png) | 940 / 920 | 10 |

At ratio 0.50 on the new fixtures and the original geometry on the first three, use the 18 directions of section 1 at +13° elevation, 5 and 10 GHz, bare metal and automatic bounces. **Differences over 3 dB fell from 10 to six of 576.** Six gains, two losses, 121 discrepancies increased by more than 0.000001 dB. The held-back count fell from six to four of 360. Starting at 30 dB down, the successive 10 dB bins had 1, 1, 6, 2 misses before and 0, 3, 3, 0 after. Correct identification alone leaves differences in ray sampling and subdivision.

| 10 GHz · case · az / pol | Unsplit dBsm | Submitted dBsm (Δ dB) | Protected dBsm (Δ dB) | Depth dB |
|---|---:|---:|---:|---:|
| 39 · 330° VV | −39.516 | −49.494 (−9.978) | −39.516 (0.000) | 55.765 |
| 851 · 30° VV | −28.258 | −25.852 (+2.406) | −23.417 (+4.841) | 46.765 |
| 1328 · 103° HH | −35.283 | −35.770 (−0.487) | −39.335 (−4.051) | 48.175 |

## 4. A zero-impedance input still changes another frequency

[File-level checks](metal.py) · [Submitted cost](metal_stock.csv) · [Partitioned cost](metal_trial.csv) · [Unchanged estimator table](https://github.com/14cole/20261028_GRIM/blob/153e3a44f76f37cbc9c5ed317077da4fc6289f6e/GRIM_Backend/po/calculation/coated_skin.py#L185-L217)

One bounce, all 72 azimuths by 5° plus ±0.01° around the four cardinal directions. The driver writes an ASCII STL and impedance CSV, solves the mesh and reopens the saved GRIM file. Each coating is constant for the control. Change only the first frequency's impedance to zero, verify that the first row agrees with bare metal and compare the remaining two. The supplied rows are independent. The [Round 7 trial](../../PO_REVIEW_7/R1/mixed.py) groups lookup-table columns by which adjacent faces are metal. The standalone two-face table test covered all four patterns and seven wedge angles, with a largest absolute coefficient discrepancy of 0.003660 before and zero after.

| Mesh and plot | Triangles | Elevation | GHz | Impedance Ω | Shifts / 320, before → after |
|---|---:|---:|---|---|---:|
| [190 × 140 × 60 mm box](plots/metal_box.png) | 12 | 0° | 1, 1.018, 10 | 100 + 80i | 320 → 0 |
| [110 × 303 × 20 mm box](plots/metal_flat.png) | 12 | 0° | 1.01, 2.9, 9.99 | 32 + 8i | 320 → 0 |
| [460 × 210 × 9 mm panel](plots/metal_panel.png) | 12 | +0.05° | 2, 5, 8 | 190 − 65i | 316 → 0 |
| [Case 1200](plots/metal_round.png) | 1,088 | +0.01° | 1.5, 2.45, 4.7 | 49 + 138i | 38 → 0 |

All **994 of 1,280** shifts vanished, including 674 on the three additional meshes. Neither method had a single 3 dB miss. At 1.018 GHz, 20°/0° VV, the original box gave −26.596688 → −26.606279 dBsm (−0.009591 dB, 4.164 down). At 2.9 GHz, 105°/0° VV, the held-back flat box gave −27.698539 → −27.664535 dBsm (+0.034003 dB, 12.916 down). Each trial gave the unmodified control level for both inputs. This is an independence defect even though the effect was small.

## 5. Do the pose and diagonal changes improve full-wave agreement?

[All levels](physical/levels.csv) · [Totals](physical/totals.csv) · [By cut](physical/summary.csv) · [Depth](physical/depth.csv) · [Cost](physical/cost.csv)

Use the [external Round 6 references](../../PO_REVIEW_6/R5/geometry.md) on 240 × 48 mm conductors, independent of the repeatability tests. Compare each estimator with the nominal whole-surface EFIE, with the range across EFIE and CFIE on three meshes as a sensitivity check. Retain range ≤0.5 dB when screening. Physical uncertainty remains unknown. At 3 and 5 GHz take all 72 azimuths every 5° from 0° to 355°, elevations −60°, 0° and +60°, automatic bounces and both polarizations.

| Mesh | Eligible levels | Misses >3 dB, submitted / pose / planar | Cuts |
|---|---:|---:|---|
| Four fins · 5,248 triangles | 516 | 160 / 160 / 160 | [3 GHz](physical/physical_quad_3.png) · [5 GHz](physical/physical_quad_5.png) |
| Two unequal fins · 4,408 triangles | 575 | 239 / 239 / 239 | [3 GHz](physical/physical_offset_3.png) · [5 GHz](physical/physical_offset_5.png) |

All three missed the same 399 of 1,091 eligible levels. Among those 1,091, 77 absolute discrepancies grew by more than 0.01 dB with the pose trial and 102 shrank that much. With the planar trial, 149 grew and 158 shrank. Using all 1,728 levels gives 877, 877 and 875 misses, respectively. Both gains came from outside the screen.

At 5 GHz, 250°/+60° HH on the unequal body, the reference was −39.271 dBsm, 4.314 down with 0.417 dB spread. The submitted result was −55.833 (−16.563 dB), the pose result −56.006 (−16.736 dB). On the four-fin body at 5 GHz, 175°/−60° HH, the reference was −26.829 dBsm, 1.914 down with 0.328 dB spread. The submitted result was −33.548 (−6.718 dB), the planar result −33.733 (−6.903 dB).

## 6. Trying to break each normalization

[Cross-check driver](cross.py) · [Cross-check levels](cross.csv) · [Totals](cross_totals.csv) · [Depth](cross_depth.csv) · [Example](plots/cross_d-1.png) · [1200](plots/cross_d1200.png) · [1216](plots/cross_d1216.png) · [1232](plots/cross_d1232.png)

On the four diagonal-test meshes and the same 10 GHz, +60° cut, repeat each diagonal change, apply a 33° turn and separately permute only the order of whole triangles with seed 8300 plus case number (−1 for the example). The flip samples overlap section 2 and do not add independent evidence. Each method uses its own unchanged reference.

| Operation | Submitted misses / 144 | Pose misses (gains / losses) | Planar misses (gains / losses) |
|---|---:|---:|---:|
| Turn | 15 | 0 (15 / 0) | 12 (8 / 5) |
| Shuffle | 0 | 5 (0 / 5) | 0 (0 / 0) |
| Flip | 15 | 14 (8 / 7) | 0 (15 / 0) |

The pose trial is sensitive to which of several equally distant triangle centers comes first. On case 1200, 1,088 triangles, 310°/+60° VV, a shuffle gave −35.012 dBsm in both submitted calls (42.576 dB down). Pose gave −30.755 → −34.882 (−4.127 dB, 38.344 down). The planar trial reorders triangles and resolves equal diagonal choices in the current coordinate frame. On 1232, 904 triangles, a turn at 60°/+60° VV moved the submitted result −42.612 → −44.484 (−1.872 dB, 59.518 down). Planar gave −49.911 → −38.534 (+11.376 dB, 66.830 down). Both failures arose on held-back meshes.

## 7. Cost, decisions and reproduction

| Workload | Submitted → trial CPU s | Elapsed s | Peak MiB |
|---|---:|---:|---:|
| 32 pose calls | 38.66 → 40.80 | 68.20 → 102.11 | 150.8 → 137.6 |
| Eight diagonal calls | 8.83 → 8.64 | 20.13 → 29.19 | 150.8 → 128.8 |
| Tip positions and eight field calls | 8.99 → 8.78 | 29.61 → 30.53 | 140.2 → 141.0 |
| Twelve coating file calls | 4.22 → 4.14 | 10.96 → 10.33 | 130.1 → 130.4 |
| Two physical-control calls, pose | 12.43 → 12.50 | 34.44 → 32.45 | 147.1 → 147.6 |
| Two physical-control calls, planar | 12.43 → 13.11 | 34.44 → 38.34 | 147.1 → 146.9 |

One worker, one BLAS thread, Linux, changing machine load. These totals cover geometry preparation inside the timed routines and the field calls. They exclude generating the inputs, constructing alternatives and plotting. The pose and diagonal probes include extra surface and first-bounce calls on the development motion cases and all diagonal meshes. The submitted motion and diagonal cases shared a process, so their reported peak can include previous calls. Cross-check times are in [submitted](cross_stock.csv), [pose](cross_pose.csv) and [planar](cross_planar.csv). They use different numbers of fresh calls because the submitted and planar flips reuse section 2. None of these single timings resolves small speed differences.

**Decision.** Keep the metal-table partition as an independence correction. Regress the isolated sliver rule against genuine narrow strips before adoption, including both reported field losses. Retain the pose and diagonal calculations as diagnostics only. Their shared-grid agreement comes with new failures under other changes to the input. Neither demonstrates an accuracy gain on the independent screened sample.

Run `bash PO_REVIEW_8/R6/run.sh` from the review checkout on Linux with Git, the GRIM and GHOST dependencies, NumPy, SciPy, pandas and Matplotlib 3.7+. The driver exports the pinned application to a temporary directory, uses the earlier frozen whole-surface data and replaces only the review outputs. Use `python -B PO_REVIEW_8/R6/check.py` for offline checks with NumPy and pandas. To redraw from the stored complex fields use `python -B PO_REVIEW_8/R6/score.py && python -B PO_REVIEW_8/R6/score.py --cross`.
