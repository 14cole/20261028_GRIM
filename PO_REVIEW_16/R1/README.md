# R1 · Current refinement on one fixed triangular surface

**At 10 GHz on tapered A, L12 gains 184 passes against the whole-vehicle control, yet even the smallest adjacent change of complex root current across the three refinement studies exceeds 37%.**

[Method and definitions](method.md) · [All complex fields and root currents](currents.npz) · [Levels](levels.csv.gz) · [All changes](changes.csv.gz) · [Screen results](screen.csv.gz)

Run `bash PO_REVIEW_16/R1/run.sh` in a checkout of this branch or `python -B PO_REVIEW_16/R1/check.py` to audit the saved data. Codex built the coupled trial and the separate whole-surface electric field integral equation controls outside GRIM. No application code changed.

## What happened to the levels

Each row uses one fixed matrix for the same 96 × 8 inch closed PEC ogive with four swept fins. The seams, wall and geometry stay fixed. In the fin band keep 18 chord cells, 12 physical span cells, three cells through the thickness, 13,104 triangles and 168 shared root edges. All span resolutions below refer to independent current groups on that surface. The 733 meridian intervals and orders through ±40 of the GHOST ends stay fixed. T uses the original diagonal basis, L allows a circulating current, and G allows two charge slopes per patch.

The nose points along +z. Azimuth runs from +x toward +y at 0° through 355° by 5°. Elevations are −60°, 0° and +60° above the waterline. VV and HH give 432 samples including every weak return. There are 108 distinct combinations under quarter turns. Count absolute differences strictly over 3 dB against F871, the connected 87,840-quadrilateral control with 16 span cells and 175,584 flux unknowns.

|Misses / 432|3|6|8|10|12|8 middle first|10 middle first|
|---|---:|---:|---:|---:|---:|---:|---:|
|[T](A_T_ladder.png) · [middle](A_T_center.png)|220|204|256|240|208|196|184|
|[L](A_L_ladder.png) · [middle](A_L_center.png)|196|168|184|116|24|180|76|
|[G](A_G_ladder.png) · [middle](A_G_center.png)|196|200|216|140|36|168|124|

Splitting near the root and tip first gives L 100 gains and eight losses on its last step. Starting in the middle gives 64 gains and 12 losses on the last step to the **same** L12 result. Changing just the placement at ten groups moves 132 L levels by over 3 dB. For T the corresponding count is 240 and for G it is 132. On the first path, only 20 T, 36 L and 36 G levels get closer to F871 at every step.

At **40° azimuth, −60° elevation, HH**, F871 gives **−22.817 dBsm**, 1.461 dB below peak. The eight earlier control levels span 0.395 dB. The two span grids with and without the interior fit span 0.223 dB. Moving freedom along the span changes the conclusion even at a strong return.

|Trial|Level dBsm|Trial − F871 dB|Relative root difference, 18 bins per side|
|---|---:|---:|---:|
|T12|−3.965|+18.852|987.4%|
|L10|−21.868|+0.949|227.1%|
|L12|−21.270|+1.548|51.9%|
|G10|−22.413|+0.404|95.6%|
|G10 middle first|−14.896|+7.922|133.8%|
|G12|−22.145|+0.673|72.5%|

## Which results survive the checks

|At 12 groups|Misses 0–10 dB down / 372|10–20 down / 60|Miss all four / 432|Miss F871 on four within 0.5 dB / 348|On eight within 0.5 dB / 292|Also stable components / 168|
|---|---:|---:|---:|---:|---:|---:|
|T|152|56|200|136|96|24|
|L|0|24|16|4|0|0|
|G|16|20|28|16|8|8|

The four controls use 16 and 24 span cells, each solved ordinarily and with interior equations at weight one. The eight earlier controls vary other parts of the discretization. The two selections are separate. No sample is 20 dB or more down in F871. No measured uncertainty bound is available. Compared with T12, L12 gains 184 passes and G12 gains 172, both with zero losses on this drawing. Against the two fitted controls L12 misses 16 and 24. Its maximum discrepancy from ordinary F871 is 8.471 dB.

![Endpoint level and relative current differences against the quadrilateral reference](A_roots.png)

Across all 432 samples, the median relative change of the 168 complex root currents on the last step is 68.5% for T, 87.9% for L and 64.0% for G when splitting the ends first. On L, 176 levels change by at most 0.5 dB at that step, yet the smallest root change is 68.4%. Every step along both paths changes every root vector by over 10%. The minimum across the steps and the placement comparisons is 37.65%. Requiring both a final three-level range of at most 0.5 dB and two current changes of at most 10% accepts **zero** samples. For L the level test alone accepts all 144 broadside samples and no oblique ones.

The median L12 root discrepancy against F871 is 39.9% using 18 intervals per long side, or 54.4% using two whole-edge sums per side. For G12 the corresponding values are 44.6% and 65.1%. At the finer comparison resolution the reference's own 16-to-24 change is 9.05% for ordinary equations and 3.52% for fitted ones. Fitting changes the 16-cell reference by 15.74%. Cancellation and spatial averaging affect these comparisons. Their purpose is to detect changes that a scalar level may hide.

## Cost and decision

Assembly and export took 710.1 CPU seconds and 739.0 elapsed seconds. All 21 projections together took another 274.4 CPU seconds and 335.1 elapsed seconds. Peak memory was 4,957 MiB. After the shared build T12, L12 and G12 cost 13.85, 15.05 and 25.37 CPU seconds respectively. T12 and L12 both have 13,056 unknowns, G12 has 15,288. No projection raised the build peak. The largest retested equation residual was below 9.73 × 10⁻¹⁴. The three 12-group solutions replay the earlier fields to within 1.32 × 10⁻¹² relative and root currents to within 2.92 × 10⁻¹¹.

**Decision.** Keep L and G as experiments. The gain on tapered A is real relative to the stated numerical controls. Neither the three-level test nor the last current step demonstrates convergence at oblique looks. This is a limitation of the external trial. The next tests separate integration effects and transfer the fixed spaces to a new aft section.

[By cut](level_cuts.csv) · [By depth](level_depth.csv) · [Control selections](selected.csv) · [Gains and losses](endpoints.csv) · [Steps](step.csv) · [Steps by depth](step_depth.csv) · [Screens](screen.csv) · [Timing and conditioning](timing.csv) · [Replay](replay.csv)
