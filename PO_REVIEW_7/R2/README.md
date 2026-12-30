# R2 · Thin joints after ca779e92

**The submitted joint fix cut earlier differences over 3 dB from 143 to 2 of 3,168, but it missed or chose the wrong shelf on 111 of 198 new contacts, including a case with a 9.532 dB discrepancy just 1.452 dB below peak.**

[Per-look levels](levels.csv) · [By case, bounce and polarization](summary.csv) · [Depth](depth.csv) · [Totals](totals.csv) · [Rim lengths and grouped runs](runs.csv) · [Matched timing](cost.csv) · [External trial](nearby7.py) · [Review patch](joint_trial.patch)

I tested the unchanged [41aabfea submission](https://github.com/14cole/20261028_GRIM/tree/41aabfea436872bfef0e7a5c8cd0489cd7363c6a), which includes [ca779e92](https://github.com/14cole/20261028_GRIM/commit/ca779e923abd5bd064c0163e2d32c6aa815bff30). The earlier field baseline is the [596312f7 archive in Round 6](../../PO_REVIEW_6/R2). Comparisons between these revisions include all submitted changes. The trials below change only joint detection on an isolated copy of 41aabfea in memory. Codex built the fixtures, one-piece controls and separate whole-conductor reference outside GRIM.

## Previous failures

All 401 contact queries now agree with geometry, including the 222 positive cases. The nine earlier gap and stacked controls found the correct shelf. All 11 submitted joint tests passed on the submission, the short retry and the combined trial, including the new pipe and partner tests and the GHOST comparison. [Contacts](new_contacts.csv) · [Gaps](new_gaps.csv) · [Submitted tests](new_tests.csv) · [Shorter confirmation](retry_tests.csv) · [Combined trial](raw_tests.csv)

The field replay uses the [eleven original drawings and meshes](../../PO_REVIEW_6/R2/README.md). Compare the two-solid calculation against a fresh one-solid calculation at 41aabfea, with both diagonal choices as a sensitivity check. The earlier calculation missed 143 of 3,168 and the new one missed two, for 141 gains and no losses. These remaining differences are at 46.762 and 51.156 dB below the corresponding peaks. Of 3,145 looks with one-solid diagonal spread at most 0.5 dB, misses fell from 127 to one.

[Between probes](union_between.png) · [1 mm](union_one_mm.png) · [Thick](union_thick.png) · [Beyond](union_beyond.png) · [A](union_A.png) · [B](union_B.png) · [C](union_C.png) · [D](union_D.png) · [E](union_E.png) · [F](union_F.png) · [G](union_G.png)

## Where the new search still fails

[Position tests](pressure.py) · [All queries](pressure.csv) · [Small step heights](short.csv) · [Cutoff tests](boundary.csv) · [Numerical exception](guard.csv)

1. **Contact confirmation can step past the solid.** The submitted [candidate search](https://github.com/14cole/20261028_GRIM/blob/41aabfea436872bfef0e7a5c8cd0489cd7363c6a/GRIM_Backend/po/calculation/joints.py#L270-L340) locates the start and calls the coverage check a quarter of the leveling tolerance beyond it. This advances by 0.0000625 times the body's largest coordinate span. On a 2,500 mm body it advances 0.15625 mm. A lip from 7.4 to 7.55 mm ends before that probe. The two-solid rim consequently measures 130 mm, versus zero on the same exterior in one solid. Increasing just the lip thickness to 0.165 mm clears this test.
2. **Very near the edge, the search can skip a whole interval.** The first sample lies one leveling tolerance from the edge and earlier beginnings are excluded. At the same 2,500 mm size the tolerance is 0.625 mm. A 0.15 mm lip starting 0.2 mm down lies entirely before the first sample. On the eleven tested step heights the submission retained an extra 130 mm on eight, the shorter confirmation on five and the combined trial on zero.
3. **For a joint with play, a scattering normal can hide a real face.** [MeshShape._straighten](https://github.com/14cole/20261028_GRIM/blob/41aabfea436872bfef0e7a5c8cd0489cd7363c6a/GRIM_Backend/po/calculation/mesh_estimate.py) replaces normals of sufficiently narrow strips with nearby normals for the field calculation. Joint detection uses those directions to select opposing faces even though intersections use the original triangles. In 59 positive queries with 0.12 mm clearance, neither of the two actual facing triangles still had a normal passing the opposition check. The tangent ray passes through the clearance. Those were exactly the 59 failures left after changing both sample positions.
4. **Parallel segment warning.** A segment parallel to the tested height can give an infinite fraction. The unused expression inside `np.where` still calculates infinity times zero at [line 322](https://github.com/14cole/20261028_GRIM/blob/41aabfea436872bfef0e7a5c8cd0489cd7363c6a/GRIM_Backend/po/calculation/joints.py#L322). At normal settings this can warn. With NumPy set to raise on invalid operations, the foil fixture stops with FloatingPointError. Rejecting out-of-segment fractions before multiplication removes the exception. I found no evidence that this discarded product itself changed a level.

### Independent stress test

Seed 720715 produces 72 new assemblies with rigid rotations, translations, sloping lips, different diagonals and either one or two shelves. Each mesh has 24 or 36 triangles. Frequencies span 1.295 to 9.644 GHz. The lip thicknesses span 0.017 to 0.311 mm, well above the mesh's 0.0012 to 0.0025 mm welding scale on these examples. Four positions per edge give 288 queries. At fractional position u, the first shelf starts at the central depth plus slope times (u − 0.5). Discard it when the normal gap exceeds the allowed play. Check any remaining shelf against the longer interpolation cutoff. All starts in this sample exceed the leveling tolerance.

| Front gap | Queries | Expected contacts | Submitted misses / deeper shelf | Shorter probe misses / deeper shelf | Combined trial misses / deeper shelf |
|---|---:|---:|---:|---:|---:|
| Touching | 96 | 87 | 37 / 15 | 0 / 0 | 0 / 0 |
| 0.12 mm | 96 | 87 | 40 / 19 | 40 / 19 | 0 / 0 |
| 3.50 mm | 96 | 24 | 0 / 0 | 0 / 0 | 0 / 0 |

All 52 touching failures had a thickness below the advance used for confirmation. The 24 positives in the last row are deeper contacting shelves. No false contacts or changes in detection when extending the search to the 1 GHz limit. At the exact interpolation cutoff, a separate 12-rotation test classified 11 contacts as inside on this host. All 12 inside by 1 μm passed and all 12 outside by 1 μm were excluded on every method.

In the figure the strip width limit is 0.0001 times the largest coordinate span of the assembly. The dashed lines mark the confirmation distance and the normal straightening threshold.

![Distance and normal cutoffs on the rotated fixtures](incidence.png)

**Trial.** In [nearby7.py](nearby7.py), `retry` rechecks a rejected start half a mesh weld distance inside and masks invalid fractions before multiplying. The `local` diagnostic additionally admits starts down to zero within 10⁻¹¹ of the mesh span for roundoff and treats a contact within the leveling tolerance as level. The full `raw` trial adds plane normals for the start search and normal-line coverage test, preserving the normals used for the scattered field. Its cached float64 normals cost 24 bytes per triangle plus array overhead. The [patch exporter](export7.py) records the exact method bodies used in this trial and verifies context with Git in the runner. The trial retains the four original sample positions along the edge. Contacts between them, grazes and curved overlaps remain separate risks.

## New field comparisons

Each new perfect-conductor drawing uses the same [independent extrusion builder](../../PO_REVIEW_6/R2/body.py). The left shelf spans x from −a to 0 and z from h minus thickness to h. The right block spans x from 0 to b and z from 0 to h plus step. Both span y from 0 to w. Multiply x by 1 + taper × y/w. The submitted assembly and the trial have 24 triangles, the single connected exterior 28. The two one-solid meshes reverse side diagonals and change the cap splits. Dimensions in mm. [Inputs](lips7.py)

| Drawing and plot | a / b / w | h / thickness / step | Taper | GHz | Elevation |
|---|---|---|---:|---:|---:|
| [Foil](union_foil.png) | 600 / 1,900 / 130 | 52 / 0.150 / 7.40 | 0 | 2.80 | 37° |
| [Control](union_control.png) | 600 / 1,900 / 130 | 52 / 0.165 / 7.40 | 0 | 2.80 | 37° |
| [H](union_H.png) | 240 / 1,390 / 190 | 91 / 0.075 / 8.50 | 0 | 2.34 | 28° |
| [J](union_J.png) | 1,040 / 1,350 / 177 | 128 / 0.120 / 3.00 | +0.18 | 6.90 | 33° |
| [K](union_K.png) | 180 / 1,040 / 114 | 110 / 0.050 / 2.20 | −0.14 | 9.37 | 61° |
| [L](union_L.png) | 685 / 1,610 / 220 | 124 / 0.130 / 14.40 | +0.09 | 1.42 | 24° |

At each elevation above the waterline, sample 0° to 355° by 5° from +x toward +y, VV and HH, one and automatic bounces. Levels are 10 log₁₀(4π |F|²) dBsm for amplitude F in meters. Signed differences subtract the one-solid level unless marked whole EFIE. Depth is below that reference's sampled azimuth peak at fixed case, frequency, elevation, bounce setting and polarization. A miss is a difference over 3 dB in magnitude. Crosses mark reference spread over 0.5 dB. Diagonal spread measures representation sensitivity. Absolute physical error is unknown.

The combined trial restores the intended upper-rim length on each drawing. The short retry alone gives identical levels on the six touching drawings and the two pipe cases. The advantage of using the geometric normals appears in the queries with clearance. Misses fall from **284 to 179 of 1,728**. VV improves from 177 to 78, HH from 107 to 101. The trial gained 180 looks and lost 75. Absolute discrepancies increased by over 0.000001 dB on 491. On H, J, K and L, held apart from the foil and control pair, misses fell from 207 to 119 of 1,152. Across the six drawings, 1,547 levels have diagonal spread at most 0.5 dB. Screened misses fell from 212 to 110 with 162 gains and 60 losses.

| Drawing and bounces · az / el / pol | One solid dBsm | Submitted dBsm (Δ dB) | Trial dBsm (Δ dB) | Depth / spread dB |
|---|---:|---:|---:|---:|
| Foil, one · 260° / 37° VV | −24.361 | −35.505 (−11.144) | −24.406 (−0.045) | 26.989 / 0.034 |
| J, one · 90° / 33° VV | −12.992 | −3.460 (+9.532) | −13.005 (−0.013) | 1.452 / 0.002 |
| J, automatic · 185° / 33° VV | −25.901 | −26.521 (−0.620) | −22.364 (+3.536) | 14.361 / 0.002 |

| Depth below peak | Samples | Submitted over 3 dB | Trial over 3 dB |
|---|---:|---:|---:|
| 0 to <10 dB | 63 | 11 | 0 |
| 10 to <20 dB | 127 | 7 | 6 |
| 20 to <30 dB | 586 | 77 | 25 |
| 30 to <40 dB | 701 | 98 | 86 |
| 40 to <50 dB | 221 | 74 | 54 |
| 50 to <60 dB | 26 | 13 | 6 |
| 60 to <70 dB | 2 | 2 | 2 |
| 70 to <80 dB | 2 | 2 | 0 |

![J, assembly versus single exterior at 6.9 GHz](union_J.png)

## Transfer to a long tube

[Mesh and field driver](pipes.py) · [Rim lengths](pipes.csv) · [Both wall thicknesses, levels and differences](pipes.png)

A separate 96 × 8 inch cylindrical body including a 40 mm pipe extension has its axis along +y. A 7.4 mm radial step is measured from the midpoint of a polygon side. Wall thicknesses are 0.075, 0.150 and 0.180 mm with 12, 24 and 36 sides. All two-piece and one-piece meshes have the same signed volume. The trial was fixed before this geometry test. The one-solid outer rim contributes zero at 2.8 GHz. The submission keeps the full outer rim in six of nine cases, both thinner walls at every side count. The trial gives zero on all nine.

At 24 sides and 288 triangles, 23° elevation, one bounce, the 0.150 mm wall gives 636.55 mm vs zero on the rim. Field misses fall from 32 to 25 of 144. On the 0.180 mm wall the rim was already correct and 27 misses remain in 144. Across both cases the trial gains 19 and loses 12. Absolute differences grow on 38. At 205° HH the thin-wall one-solid level is −35.733 dBsm and the submission gives −25.763 (+9.970 dB, 51.159 down, 0.052 spread). The trial gives −35.733 (less than 0.001 dB difference). At 60° HH, one solid −21.021, submitted −18.903 (+2.118), trial −16.617 (+4.404), 36.446 down and 0.042 spread. The control still has substantial representation error even when the rim is correct.

## Physical check and decision

[Whole EFIE F](whole_F.png) · [Whole EFIE G](whole_G.png) · [Reference solver and mesh construction](../../PO_REVIEW_6/R2/full.py)

The Round 6 closed-conductor references for F and G are reused unchanged. The finer EFIE level is nominal. The spread covers EFIE and equal-weight CFIE on 704 and 1,356 triangles for F and 1,280 and 2,136 for G. The coarser 652-triangle G results enter only the additional range column. These examples exercise the earlier defect. No physical reference is available for the new long fixtures.

Each reference sample is compared at both bounce settings. Against the 412 screened comparisons the submission changes misses from 226 to 224 relative to 596312f7. Over all 576 they increase from 332 to 339, with 13 gains and 20 losses. Neither trial changes any submitted level on the eleven previous drawings, including F and G. At F, 2.8 GHz, 215°/30° HH, automatic bounces, whole EFIE gives −26.607 dBsm, previous PO −44.677 (−18.070 dB) and submitted PO −59.028 (−32.421 dB), 4.391 below the reference peak with a 0.063 dB range. An improvement in assembly consistency does not establish an improvement in absolute accuracy.

**Recommendation.** Retain ca779e92. Test the short recheck and true triangle normals together before closing the thin-contact defect. Include the near-edge, numerical warning, gap and thin-pipe cases. The losses on J and the tube warrant a separate comparison of remaining terms. Do not transfer this result to arbitrary overlapping or curved assemblies without testing them.

## Cost and reproduction

One process per method, one worker, one BLAS thread. The [matched timing](timing.py) covers geometry through field calculation on all six new prism drawings, one and automatic bounces, target frequency alone. The 12 calls used 2.656 → 2.843 CPU seconds, 9.99 → 8.98 elapsed seconds and 125.18 → 125.61 MiB peak. The 0.187 CPU second and 0.43 MiB increases are single measurements on a shared Linux host. Concurrent load varied. The [main runs](runs.csv) also include grouped controls, adding 1 and 10 GHz, and peak values there can include preceding regression tests. Every grouped prism run reproduced the same target frequency levels as running it alone. The pipe timings in pipes.csv share a process across methods and used single frequencies.

Run `bash PO_REVIEW_7/R2/run.sh` from this review checkout with Linux, Git, the project Python requirements, NumPy, SciPy, pandas and Matplotlib 3.7+. The driver extracts the pinned solver in temporary storage, reuses the earlier archived baseline and whole-conductor fields, and replaces only this review's outputs. To check stored evidence offline run `python -B PO_REVIEW_7/R2/check.py`. To regenerate the tables and plots from the archived fields use `python -B PO_REVIEW_7/R2/report7.py`.
