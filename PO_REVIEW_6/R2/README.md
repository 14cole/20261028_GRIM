# R2 · Finding a thin solid between contact probes

**On 96 rotated assemblies the submitted search missed 187 of 212 known contacts, a first-hit ray alone missed 95, and the ray with a separate check for allowed gaps found all 212.**

[Trial source](first.py) · [Analytic contact results](contacts.csv) · [Gap and stack controls](gaps.csv) · [Cutoff ties](boundary.csv) · [All levels](levels.csv) · [Timing and rim length](cost.csv) · [Summary](summary.csv) · [Depth](depth.csv) · [Totals](totals.csv)

This tests [596312f7](https://github.com/14cole/20261028_GRIM/tree/596312f7cd24237c1eed5d1fa55338bdf1d68f03), including the submitted crease, frequency splitting and compiled phase changes. It follows [the joint review](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8211179756) and [Round 5 R3](../../PO_REVIEW_5/R3). Codex built the geometry checks, trial code, one-solid controls and separate whole-conductor reference outside GRIM. All substitutions run in memory on an isolated copy of the submission.

## Why the contact is missed

[The submitted search](https://github.com/14cole/20261028_GRIM/blob/596312f7cd24237c1eed5d1fa55338bdf1d68f03/GRIM_Backend/po/calculation/joints.py#L270-L303) doubles the distance traveled along each face until it sees coverage. A short shelf may start and end between probes. In our 1 mm example the body extent is 315 mm. The probes at 5.04 and 10.08 mm straddle the entire 7.4–8.4 mm contact. At 2.8 GHz the solver's longer interpolation cutoff is 12.5 mm. The submitted two-solid computation keeps the full 130 mm rim. The same exterior as one solid keeps 0 mm. This repeats the reported mechanism with our own dimensions.

I tested two replacements for the single method `Joints._feet`. Both retain the submitted near-edge check at the geometric level tolerance and leave the four sampling positions along each edge unchanged.

1. **Ray.** Cast a ray along the face from just outside it. Accept an entering hit on a different closed solid, subject to the same distance limit.
2. **Ray plus gap check.** Also find the first opposing triangle within the permitted range along the face normal. The original method allows some play. A single ray hugging the face can pass between two skins separated by less than that play.

For the second check, start at p, travel distance t along the unit tangent d, and intersect the normal line through p + td with an opposing triangle. Its plane equation gives the signed normal separation h(t). That separation and the three barycentric coordinates of the intersection are affine in t. Intersect the five intervals for nonnegative barycentric coordinates and for the lower and upper limits on h. Keep the earliest eligible start across candidates, including candidates *before* a successful ray hit. Use the submission's facing test, play and sag allowances. Ignore projected intervals shorter than 10⁻¹¹ of body extent to suppress point grazes. The triangle search uses a bounding ball around this strip. See [first.py](first.py) for the tested implementation.

A concrete counterexample to the simple ray appears in the [stacked case](gaps.py). At 2.8 GHz a lip starts 7.4 mm down with a 0.085 mm gap, inside the 0.315085 mm play. A second touching shelf begins 10.4 mm down. The ray lands on the second one, leaving 58.082 mm of effective upper rim. The gap check finds the first lip and leaves 0 mm. At a 0.700 mm gap the first shelf is outside play and the second one is correct. On a thick shelf with the smaller gap, the submission already kept 0 mm and the ray alone brings back all 130 mm. The simple replacement introduces a regression.

![How the submitted probes and a single grazing ray each miss a shelf](geometry.png)

## Independent geometric checks

[Fixtures and seed](contacts.py) · [Arithmetic cutoff test](boundary.py)

| Sample | Queries | Expected hits | Missed by submission | Missed by ray | Missed by ray and gap check |
|---|---:|---:|---:|---:|---:|
| Round 5 midpoints | 17 | 10 | 9 | 2 | 0 |
| New, touching at the first lip | 144 | 114 | 94 | 0 | 0 |
| New, 0.085 mm gap | 144 | 98 | 93 | 95 | 0 |
| New, 0.700 mm gap | 96 | 0 | 0 | 0 | 0 |

These counts test presence within the target's longer interpolation cutoff. There were no invented contacts or changed decisions when extending the search to the 1 GHz limit. Of the three nominal ray hits on the 0.085 mm row, all landed on the wrong shelf, by 4.013 mm. The combined trial's largest absolute distance discrepancy on a positive query was below 4 × 10⁻¹⁴ mm. That agreement describes arithmetic on these constructed coordinates.

The new sample uses seed 6602 and 96 random rigid rotations and translations. Each right prism has one or two inclined shelves alongside. Evaluate its four quarter-edge midpoints, 384 queries. Dimensions and frequencies vary independently of the trial's output. Shelf thickness is 0.15–0.52 mm. The left and right lengths span 110–260 and 120–230 mm, width 80–180 mm, frequency 1–10 GHz. A shelf's exact distance at fraction u along the rim is its center depth plus slope times (u − 0.5). Discard gaps exceeding the solver's play. Take the smallest remaining depth. Twenty-four assemblies have a second shelf that is deeper and touches. Results on a single shape are correlated. This is a targeted stress test, with no fleet prevalence implied.

A separate 12-rotation check at 2.8 GHz moved a 1 mm shelf to the exact cutoff and 1 μm to either side. For the inside positions the ray and combined trial detected all 12 contacts, the submission none. Outside, all three detected none. At exact equality the ray classified 8 as inside and the combined method 12, on this host. Floating point ties are sensitive to arithmetic. The hard transition is still present. None of these tests resolves coverage strictly between the four positions **along** the edge or proves the first contact in general overlapping, curved or open assemblies.

## One-solid comparison

These are [closed PEC extrusions](body.py) in mm. The lip spans x = −a to 0 and z = h − thickness to h. The block spans x = 0 to b and z = 0 to h + step. Both span y = 0 to w. Multiply x by 1 + taper × y/w. The assembly has 24 triangles. The 28-triangle single exterior excludes both internal contact faces. Its second triangulation changes the two cap splits and the side diagonals. All three representations have the same signed volume. The `thick` control spans more than one probe, and `beyond` starts past the cutoff. A–G are additional cases using the fixed trial.

| Case and azimuth plots | a / b / w | h / thickness / step | Taper | GHz | Elevation |
|---|---|---|---:|---:|---:|
| [Between probes](union_between.png) | 200 / 170 / 110 | 60 / 0.60 / 7.50 | 0 | 3.40 | 40° |
| [1 mm](union_one_mm.png) | 179 / 136 / 130 | 52 / 1.00 / 7.40 | 0 | 2.80 | 37° |
| [Thick](union_thick.png) | 179 / 136 / 130 | 52 / 9.00 / 7.40 | 0 | 2.80 | 37° |
| [Beyond](union_beyond.png) | 179 / 136 / 130 | 52 / 1.00 / 13.50 | 0 | 2.80 | 37° |
| [A](union_A.png) | 155 / 143 / 97 | 42 / 0.35 / 5.15 | +0.22 | 3.80 | 19° |
| [B](union_B.png) | 82 / 93 / 72 | 39 / 0.45 / 3.45 | −0.12 | 6.10 | 26° |
| [C](union_C.png) | 112 / 86 / 91 | 33 / 0.40 / 2.41 | +0.17 | 9.60 | 44° |
| [D](union_D.png) | 280 / 320 / 260 | 110 / 1.20 / 12.45 | −0.16 | 1.35 | 23° |
| [E](union_E.png) | 230 / 167 / 138 | 68 / 0.85 / 9.60 | +0.29 | 2.50 | 53° |
| [F](union_F.png) | 43 / 42 / 31 | 18 / 1.00 / 7.40 | 0 | 2.80 | 30° |
| [G](union_G.png) | 43 / 42 / 31 | 18 / 0.42 / 1.75 | 0 | 7.60 | 41° |

For each, run both one and automatic bounces, azimuth 0° to 355° by 5° from +x toward +y. Elevation increases from the waterline. Each cut contains 72 VV and 72 HH levels. Signed error is the tested level minus the reference. Depth is below that reference's azimuth peak for the same case, bounce setting, frequency, elevation and polarization. Count a miss above 3 dB in magnitude. A cross marks a spread above 0.5 dB in the reference. For PO the spread is the absolute difference between the two single-solid triangulations. This checks representation consistency only. Their shared physical uncertainty is unknown.

The two ray methods agree to numerical precision on these touching solids. Both reproduce the one-solid upper-rim length on every cut, including the two controls where the rim was already correct. In the results, `base` denotes the submitted search, `ray` the tangent ray alone and `ribbon` the one that also checks permitted gaps. The trials changed only their own search. Merely changing the frequency list from the target alone to [target, 1, 10] GHz moved no stored co-polar level by over 0.000001 dB in this experiment.

| Bounce setting | Samples | Submitted misses | Combined trial misses | Gained / lost within 3 dB | Larger absolute discrepancy by >0.000001 dB |
|---|---:|---:|---:|---:|---:|
| One | 1,584 | 75 | 1 | 74 / 0 | 87 |
| Automatic | 1,584 | 68 | 1 | 67 / 0 | 93 |
| One, screened | 1,575 | 69 | 1 | 68 / 0 | 87 |
| Automatic, screened | 1,570 | 58 | 0 | 58 / 0 | 93 |

The combined trial reduces discrepancies over 3 dB from **143 to 2 of 3,168**. VV goes from 47 to zero and HH from 96 to two. On the additional A–G cases, the count falls from 109 to two of 2,016. The weak residuals occur on different shapes, one also sensitive to the diagonal choice. The plotted reference uses each one-solid cut's standard triangulation.

| Case · bounces | Az / el / pol | One solid dBsm | Submitted dBsm | Δ dB | Trial dBsm | Δ dB | Depth dB | Spread dB |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 mm · one | 165° / 37° VV | −43.765 | −36.026 | +7.739 | −43.668 | +0.097 | 29.600 | 0.080 |
| 1 mm · auto | 160° / 37° HH | −27.278 | −30.962 | −3.683 | −27.269 | +0.009 | 14.897 | 0.011 |
| B · one | 185° / 26° HH | −53.711 | −32.138 | +21.574 | −52.396 | +1.315 | 37.762 | 0.010 |
| C · one | 145° / 44° HH | −61.622 | −48.551 | +13.072 | −58.352 | +3.270 | 46.762 | 0.180 |
| A · auto | 175° / 19° HH | −58.777 | −31.139 | +27.637 | −65.077 | −6.300 | 51.156 | 3.776 |

![1 mm lip, 2.8 GHz](union_one_mm.png)

## Does the correction improve physical accuracy?

[Full-wave implementation](full.py) · [Signed levels](whole_levels.csv) · [By polarization](whole_summary.csv) · [Depth](whole_depth.csv) · [Totals](whole_totals.csv) · [Reference cost](whole_cost.csv) · [F, 2.8 GHz](whole_F.png) · [G, 7.6 GHz](whole_G.png)

I solved both small conductors as entire closed exteriors with Codex's [external 3D Galerkin code](https://github.com/14cole/20261028_GRIM/tree/74a63159f82d4c92bb5e8c67fb76d7826c12a29f/PO_SOLVER_CROSS_REVIEW/followup/maxwell). These are PEC models without internal faces, and their areas and volumes agree with the one-solid PO geometries. Each surface carries a single system of Rao–Wilton–Glisson currents. The reference is the electric field integral equation (EFIE) on the finest mesh. Use the range over EFIE and the equal-weight combined field integral equation (CFIE) on the two finest meshes as a sensitivity check. F has 704 and 1,356 triangles. G initially had 652 and 1,280. Their maximum spread reached 19.51 dB, so I added a finer 2,136-triangle solve. G still spans up to 17.03 dB across the finer pair. All fields are retained. F and G respectively have 143 and 63 of 144 samples with range ≤0.5 dB. Including the coarsest G pair leaves only 39 of 144 there. These ranges do not bound shared error. Absolute physical uncertainty is unknown.

Each full-wave sample is compared twice because the PO bounce settings differ. Against the screened reference the count over 3 dB fell by two for one bounce and stayed the same for automatic bounces. Requiring all six G solutions to agree within 0.5 dB gives the same net change. On all samples the count increases by seven. Counting only the threshold crossings also hides large changes that stay on the same side of the threshold. These results do not establish a general gain in physical accuracy.

| Bounces | Samples | Submitted misses | Trial misses | One-solid PO misses | Trial gained / lost |
|---|---:|---:|---:|---:|---:|
| One | 288 | 169 | 168 | 170 | 8 / 7 |
| Automatic | 288 | 163 | 171 | 173 | 5 / 13 |
| One, screened | 206 | 114 | 112 | 114 | 4 / 2 |
| Automatic, screened | 206 | 112 | 112 | 114 | 4 / 4 |

| Case · bounces | Az / el / pol | EFIE dBsm | Submitted dBsm | Δ dB | Trial dBsm | Δ dB | Depth dB | Spread dB |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| F · one | 155° / 30° VV | −28.471 | −32.194 | −3.723 | −31.178 | −2.707 | 8.793 | 0.051 |
| F · one | 50° / 30° VV | −26.239 | −28.708 | −2.469 | −29.572 | −3.334 | 6.561 | 0.055 |
| F · auto | 215° / 30° HH | −26.607 | −44.677 | −18.070 | −59.028 | −32.421 | 4.391 | 0.063 |
| G · auto | 20° / 41° HH | −28.990 | −32.391 | −3.401 | −31.268 | −2.278 | 5.509 | 0.048 |

At 215° on F, the corrected two-solid level agrees to 0.075 dB with the one-solid PO level while differing from fine EFIE by 32.421 dB. This is a clear case where matching the same geometry in PO leaves the underlying physical approximation far off.

| Depth | One-solid comparison, samples | Over 3 dB, submitted → trial | Whole-conductor comparison, samples | Over 3 dB, submitted → trial |
|---|---:|---:|---:|---:|
| 0 to <10 dB | 946 | 7 → 0 | 402 | 218 → 221 |
| 10 to <20 dB | 1,350 | 52 → 0 | 144 | 90 → 92 |
| 20 to <30 dB | 751 | 55 → 0 | 22 | 16 → 18 |
| 30 to <40 dB | 114 | 23 → 0 | 4 | 4 → 4 |
| 40 to <50 dB | 6 | 5 → 1 | 4 | 4 → 4 |
| 50 to <60 dB | 1 | 1 → 1 | 0 | 0 → 0 |

![Whole conductor F](whole_F.png)

## Resources and reproduction

Each PO row covers 22 standalone field calculations including mesh construction, search, both polarizations and both bounce settings. The peak includes the grouped controls run in that same process. Every method used a separate process. The timing excludes interpreter startup and writing arrays. The five reference solves together used 31.82 CPU seconds and 99.34 summed wall seconds, peak process RSS 800.5 MiB. One solver worker and one BLAS thread were used. Other jobs occupied this host during the tests. Single-run changes in wall time have little significance.

| Method | CPU s | Wall s | Peak MiB |
|---|---:|---:|---:|
| Submitted | 19.03 | 36.86 | 110.3 |
| Ray alone | 15.79 | 32.25 | 109.5 |
| Ray with gap check | 16.94 | 26.14 | 109.3 |
| One solid | 17.93 | 40.55 | 108.9 |

The combined trial used 2.08 fewer CPU seconds than the submitted search on these small meshes. The additional check allocated candidate arrays for nearby triangles. It cost 1.15 CPU seconds relative to the simple ray. Scaling to large, densely tessellated joints remains untested.

[Submitted tests](base_tests.csv) · [Trial tests](ribbon_tests.csv) · [Round-body benchmark](bor_tests.csv) · [Runner](run.sh) · [Offline checks](check.py)

All nine submitted Joints tests passed both on the submitted search and on the combined trial. The eight assembly tests and the separate GHOST round-body comparison used the existing test criteria. The rejected ray-only approach was excluded from these regression runs.

I recommend retaining the near-edge test, using the entering ray for touching solids and checking the permitted normal gap across the entire path up to that hit. A fallback only when the ray misses leaves the stacked case wrong. Treat this as a geometric correction. Its physical benefit is uncertain and the extra projected search needs broader tests on curved and intersecting assemblies.

Run `bash PO_REVIEW_6/R2/run.sh` from the review checkout on Linux with Git, g++, the GRIM and GHOST Python requirements, NumPy, SciPy, pandas and Matplotlib 3.7 or newer. The runner obtains the pinned PO submission and earlier external boundary-equation kernels by hash if needed. It uses a temporary archive and loads the two trial methods there, with no change to the application. The separate regression drivers use the submission's own Joints test class and set the worker budget to one. The NPZ arrays store complex amplitudes in meters. Rebuild the field tables and figures with `python -B PO_REVIEW_6/R2/score.py` and check the saved evidence with `python -B PO_REVIEW_6/R2/check.py`.
