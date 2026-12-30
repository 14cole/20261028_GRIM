# R1 · A slotted rail on a ringed body changes frequency-list results

**On a new 800 mm body at 3.4 GHz, adding 7 GHz changed an automatic-bounce VV level by +5.271 dB. Testing the candidate heights independently eliminated all 354 list shifts in 3,312 comparisons.**

[Levels and signed differences](levels.csv) · [By case and polarization](summary.csv) · [By depth](depth.csv) · [Totals](totals.csv) · [Timing](timing.csv) · [Ray intersections](ray_paths.csv) · [Individual lift tests](isolation.csv)

Codex tested [596312f7](https://github.com/14cole/20261028_GRIM/tree/596312f7cd24237c1eed5d1fa55338bdf1d68f03) after the bounce, frequency splitting and phase changes. The [trial](../../PO_REVIEW_5/R5/slot.patch), the new [test bodies](rigs.py) and all comparisons are external to GRIM. The first reference is the same target frequency solved alone. A list change should have exactly zero effect. Count shifts over 0.000001 dB and misses over 3 dB in magnitude. These are repeatability tests. Absolute electromagnetic uncertainty is unknown.

## A closed body with two rings and a rail

The PEC body is a polygonal cylinder along +y, from −350 mm to +300 mm, with a conical tip at +450 mm. Distance from the axis to a flat panel is R. Two full rings raise it by 5 mm from y = −300 to −250 mm and by 3 mm from +160 to +210 mm. Both rings belong to the same closed surface. The rail is a build-up of seven touching rectangular solids centered on the top panel. A foot from x = −4 to +4 mm supports a deck extending past the outer wall. The inner rail ends at z = R + 25 mm. A 2 mm thick wall centered at x = X has a slot centered h mm above the inner rail, closed at each end by an 8 mm post. The length W is along y. The lid-off control removes the upper wall and both posts. Every mesh is checked for closure.

| Case | Sides | R / W / X / h, mm | Full gap, mm | Elevation | Triangles | Shifts / 144, one bounce | Largest absolute shift, dB |
|---|---:|---|---:|---:|---:|---:|---:|
| Rail | 24 | 48 / 120 / 25 / 6 | 2 | 10° | 564 | 4 | 0.435 |
| Lid off | 24 | 48 / 120 / 25 / 6 | Open | 10° | 528 | 0 | 0 |
| Wide | 32 | 60 / 180 / 20 / 5.5 | 2 | 10° | 724 | 4 | 0.391 |
| Narrow | 20 | 40 / 106 / 27 / 7 | 2.4 | 10° | 484 | 4 | 0.129 |
| D | 28 | 54 / 147 / 22 / 6.7 | 1.7 | 11° | 644 | 4 | 0.395 |
| E | 26 | 51 / 136 / 24 / 6 | 1.5 | 9° | 604 | 4 | 0.505 |
| F | 36 | 62 / 172 / 23 / 6.3 | 2.3 | 8° | 804 | 36 | 5.118 |

Wide and E reverse diagonals. D, E and F were held back from the initial 3.4 GHz rail checks. Each had four or more shifts on one bounce and on automatic bounces. The checks use 72 azimuths at 5° intervals from 0° to 355° from +x toward +y, elevation up from the waterline, VV and HH. The one-bounce rails compare 3.4 GHz alone with [3.4, 7] GHz. The automatic runs reverse the frequency order to [7, 3.4]. Difference means grouped minus standalone. Depth is below the sampled standalone peak of each cut for that frequency and polarization.

| Case · bounces | GHz | Az / el / pol | Alone dBsm | Grouped dBsm | Δ dB | Depth dB |
|---|---:|---|---:|---:|---:|---:|
| Rail · one | 3.4 | 70° / 10° HH | −27.865 | −27.430 | +0.435 | 29.050 |
| Wide · one | 3.4 | 65° / 10° VV | −38.682 | −38.291 | +0.391 | 42.490 |
| D · auto | 3.4 | 295° / 11° HH | −37.651 | −38.939 | −1.288 | 38.671 |
| E · auto | 3.4 | 295° / 9° HH | −29.378 | −29.005 | +0.374 | 30.001 |
| F · one | 3.4 | 350° / 8° VV | −30.147 | −25.029 | +5.118 | 33.319 |
| F · auto | 3.4 | 350° / 8° VV | −29.555 | −24.284 | +5.271 | 33.184 |
| Earlier pilot · one | 3.387 | 15° / 9° VV | −66.990 | −55.452 | +11.538 | 65.021 |

[One-bounce rail plots](rails.png) · [Automatic-bounce plots](auto.png) · [Earlier base set](base.png) · [Earlier selected set](selected.png)

The [earlier tests](../../PO_REVIEW_5/R5) reproduce 70 of 864 shifts at 3.4 GHz plus 180 of 864 at 3.387 GHz, including the deliberately selected weak minimum and five correlated repeats. The new rails add 56 shifts in 1,008 one-bounce comparisons and 48 in 576 automatic-bounce comparisons. Across all list tests, 177 shifts occurred in each polarization. The eight shifts over 3 dB were all VV. Two were 30–40 dB below peak on F, one 50–60 dB down and five 60–70 dB down on the selected repeats. The trial gains eight with no 3 dB losses. Counting the one-bounce and automatic versions separately does not give independent estimates of frequency of occurrence.

## What produced the change

The [submitted loop](https://github.com/14cole/20261028_GRIM/blob/596312f7cd24237c1eed5d1fa55338bdf1d68f03/GRIM_Backend/po/calculation/mesh_estimate.py#L1240-L1250) marks a hidden ray clear as soon as a lift lets it escape. All higher candidate lifts inherit this decision. For F the 3 mm height appears only with the additional frequency, and carries zero interpolation weight at 3.4 GHz. The full weight goes to 5 mm. Yet the zero-weight ray decides the visibility.

The [ray audit](trace.py) selected 231 contributing edge-ray pairs on Rail, D, E and F that were blocked, clear, then blocked at the three origins. The control had none. Direct plane intersections and oriented triangle tests on the input CAD surface verified every selected triple independently of the solver's acceleration tree. On F at 350°/8° edge 333 hits the wall at z = 90.711 mm, clears it when lifted by 1.01 × 3 mm, then hits the upper wall at z = 95.761 mm after a 1.01 × 5 mm lift. The slot spans 92.15 to 94.45 mm. This explains how an additional frequency can contribute at a height with no weight.

For Rail, D, E and F the complex changes from adding the frequency agree between one bounce and automatic bounces to within 1.6 × 10⁻¹⁷ m across both polarizations. The baseline field changes with the bounce setting, so the same complex shift can give a different dB change. The trial leaves the standalone list-test fields unchanged.

![Automatic-bounce results](auto.png)

## Check on the meaning of a visible lift

The [independent recombination](isolated.py) keeps all target-frequency incident, edge and interpolation data fixed. It runs the **unmodified** field solver once per candidate lift, assigning that single lift unit weight each time. It then combines the resulting complex fields with the original lift weights. Because the weights sum to one on these tests, unchanged terms enter exactly once. This tests visibility independently of the trial's grouped Boolean patterns. A single-lift call has no first-clear shortcut across heights. The field weights remain the model's assumed ones.

At 3.4 GHz the audit uses the lifts obtained from [3.4, 7] GHz. In the 5 GHz standalone comparison the solver already interpolates between two active heights. Then independent height tests can change a standalone prediction even without a frequency-list change. The latter comparison uses the separately weighted field as its numerical reference. Delta is computed with that reference subtracted, and depth uses that reference's peak.

The 5 GHz lifts carry weights 0.119784 and 0.880216. The submitted method differs from the weighted calculation on 86/1,152 [single-frequency levels](single.png), 43 per polarization. None exceeds 3 dB. At 335°/8° VV on F it gives −27.746 dBsm versus −28.684 dBsm (+0.938 dB, depth 31.755 dB). The trial agrees with the independent weighted calculation to within 5.6 × 10⁻¹⁷ m on all 5 GHz samples. This agreement verifies the implementation of the chosen visibility rule. Whether that change brings the absolute level closer to a measured field remains open.

## Cost, decision and reproduction

The [submitted calls](stock_timing.csv) and [independent calls](trial_timing.csv) ran in separate processes on shared Linux, one worker each, including mesh setup, visibility, fields and conversion to the radar basis. The trial used 6.04 more CPU seconds for all 46 calls. Timing excludes imports, applying the trial in scratch, output and the additional isolation checks. Single-run elapsed times varied strongly with host load. Memory is the process high-water mark. These small tests do not predict memory on a large mesh with many lift heights.

| Set | Calls per version | CPU s, submitted → trial | Elapsed s | Peak MiB |
|---|---:|---:|---:|---:|
| Earlier base | 12 | 9.92 → 11.09 | 11.57 → 19.26 | 108.03 → 108.50 |
| Earlier selected | 12 | 11.13 → 10.83 | 14.06 → 13.79 | 108.16 → 109.35 |
| Rails, one bounce | 14 | 23.32 → 23.18 | 29.00 → 36.81 | 139.21 → 140.11 |
| Rails, automatic | 8 | 62.88 → 68.19 | 107.42 → 164.24 | 174.52 → 171.18 |
| All | 46 | 107.25 → 113.28 | 162.06 → 234.10 | 174.52 → 171.18 |

**Recommendation.** Test each distinct relevant lift independently for initially blocked rays. Keep F as a regression alongside the earlier weak prism minimum. Verify list independence and the weighted single-lift control separately. The trial uses a Boolean table per initially hidden ray and lift plus grouping workspace and a 32-bit pattern index. It only changes a method on an in-memory copy during each tested run.

Run `bash PO_REVIEW_6/R1/run.sh` from this review checkout on Linux with Git, the project's Python dependencies, NumPy, pandas and Matplotlib 3.7+. The [driver](solve.py) checks that application imports come from the scratch archive. The files stock.npz and trial.npz store complex amplitudes in meters by case, standalone and grouped, azimuth, then VV and HH. In separate.npz the first three arrays of each case hold the weighted reference, submitted field and trial field, followed by the individual contributions before weighting. Use `python -B PO_REVIEW_6/R1/score.py` to regenerate the tables and plots, or `python -B PO_REVIEW_6/R1/check.py` to verify the stored comparisons offline.
