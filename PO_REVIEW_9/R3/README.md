# R3 · Bare-body checks on the full-size coupled solver

**The reduced coupled solver reproduced all 864 bare-body samples within 0.42 dB at 3 and 5 GHz, but the complex-field discrepancy reached 5.88° in phase.**

[All signed levels and phases](bare_levels.csv.gz) · [By polarization and elevation](bare_cuts.csv) · [Totals](bare_totals.csv) · [Depth on each cut](bare_depth.csv) · [Across elevations](bare_all_depth.csv) · [Cost and conditioning](timing.csv) · [Matched operator changes](decompose.csv.gz)

Run `bash PO_REVIEW_9/R3/run.sh` in the review checkout. For the saved evidence run `python -B PO_REVIEW_9/R3/check.py`. Codex built the coupled solver, reference inputs and comparison scripts outside GRIM. The direct modal calculation uses [GHOST at 153e3a44](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e/tools/GHOST). It uses the whole round contour and a combined-field integral equation (CFIE). The coupled calculation uses an electric-field integral equation (EFIE), triangular wall currents and two GHOST end operators. This is a calibration test with shared operators. It cannot establish the accuracy of a finned body. No measurements enter these data.

## Shape, conventions and uncertainty

The axis is +z with the aft disk at the origin. The prescribed PEC exterior is 96 inches long and 8 inches across. Radius starts at 2/3 of 101.6 mm, tapers linearly to full radius over 254 mm and stays constant to station 1,828.8 mm. A 609.6 mm tangent ogive closes the nose. The [direct calculation](smooth.py) samples the circular arc at uniform central angles, preserves all straight runs and requests 8, 12 and 16 intervals per wavelength. The high setting is the reference. GHOST grades the rim and tip and stops the angular expansion after its tail test.

|GHz|Meridian intervals at 8 / 12 / 16|Highest density, CPU s / peak MiB|Maximum level range|Maximum phase range|
|---|---:|---:|---:|---:|
|3|212 / 313 / 414|17.78 / 938|0.034 dB|1.00°|
|5|347 / 515 / 683|46.91 / 1,087|0.032 dB|0.75°|

The direct maximum linear residual was below 1.4 × 10⁻¹⁵ and maximum condition estimate 2.06 × 10⁶. Every sample passed the 0.5 dB level-range test. The range measures sensitivity to these settings. It does not bound common bias. Absolute uncertainty remains unknown.

Azimuth is 0° through 355° by 5°, from +x toward +y. Elevation is −60°, 0° or +60° from the waterline, VV and HH. GHOST takes aspect 90° minus elevation. I centered its solve and restored the aft origin by multiplying each channel by exp(+2 i k × 1.2192 m × sin elevation), with k the free-space wavenumber. [3 GHz](ghost_3.npz) and [5 GHz](ghost_5.npz) store the complex amplitude in meters as `amp[resolution, azimuth, elevation, polarization]`. The highest resolution is last. An exact round target has six distinct channel/aspect values per frequency. I retained all repeated samples to test azimuth dependence in the numerical meshes. The counts are correlated.

Level is 10 log₁₀(4π |F|²) dBsm. Signed error subtracts the nominal reference. Signed phase is the principal argument of the candidate divided by the reference. A miss is an absolute level difference strictly over 3 dB before rounding. Depth below the highest sampled azimuth on a fixed elevation and polarization cut is identically zero on this smooth body. The bare-body tables therefore also report depth below the maximum across all three elevations in the same polarization and frequency. The examples below use this second depth.

[Phase checks](phase.csv) compare 12 distinct 0°-azimuth samples with the tab’s extracted GHOST field. With the stated convention, median absolute phase mismatch was 0.085°. Omitting the translation raised it to 46.79°, reversing the phase factor to 94.24° and conjugating the field to 31.06°. All three errors leave levels unchanged. Exchanging VV and HH gave up to 7.54 dB of spurious disagreement. This tests consistency of coordinates and phasing against the tab.

## Two bare-body paths

The [R8 captured fields](../../PO_REVIEW_8/R2/parts.npz) separate the PO calculation on the extracted body from GHOST on that body. These are two internal terms of the tab option. The complete vehicle result also includes PO on the finned assembly. The tab used the full 14,752-triangle finned input and automatic bounces. The [recognition replay](outline.py) recovers the axis and origin, estimates 44 sides and generates 3,344 bare triangles. Its input to GHOST has 20 ogive segments at 3 GHz and 36 at 5 GHz after frequency-dependent simplification.

The [external coupled control](bare.py) removes all fins while keeping the seams at 38.1 and 215.9 mm and the original nonuniform angular mesh. Band 4 uses 1,792 triangles and 2,752 unknowns with 367 end intervals and modes through ±16. Band 5 uses 2,720 triangles and 4,160 unknowns with 550 intervals and modes through ±24. Diagonal changes act on planar wall panels.

|GHz and plots|Bare PO misses / 432|Extracted GHOST maximum error|Band 4 maximum error / phase|Band 5 maximum error / phase|
|---|---:|---:|---:|---:|
|[3](estimates_bare_3.png)|72|0.334 dB|0.382 dB / 2.57°|0.209 dB / 1.22°|
|[5](estimates_bare_5.png)|144|0.022 dB|0.419 dB / 5.88°|0.323 dB / 2.84°|

All three alternatives gained 216 comparisons with zero losses against bare PO. The 72 misses at 3 GHz were all at −60° VV. At 5 GHz 72 were at −60° VV and 72 at +60° HH. By the across-elevation peak, 72 misses were 30–40 dB down, 72 were 40–50 dB down and 72 were 50–60 dB down. There were no excluded weak samples.

|GHz, az / el, pol|Smooth CFIE dBsm|Depth / range dB|Bare PO dBsm (Δ dB)|Extracted GHOST dBsm (Δ dB)|Band 4 dBsm (Δ dB)|
|---|---:|---:|---:|---:|---:|
|3, 0° / −60° VV|−24.200|36.686 / 0.023|−27.469 (−3.269)|−24.180 (+0.020)|−24.579 (−0.379)|
|3, 0° / +60° HH|−31.022|43.149 / 0.019|−32.615 (−1.594)|−31.356 (−0.334)|−31.068 (−0.047)|
|5, 0° / −60° VV|−25.501|40.351 / 0.032|−42.320 (−16.819)|−25.524 (−0.022)|−25.705 (−0.204)|
|5, 0° / +60° HH|−35.532|50.349 / 0.002|−39.979 (−4.447)|−35.546 (−0.015)|−35.692 (−0.160)|

The 5 GHz, 0° / −60° VV example is also a phase test. Bare PO shifted −177.79° and the extracted GHOST field shifted +0.30°. A level-only score cannot capture the effect of adding either of those complex fields to a fin contribution.

Band 4 took 11.53 and 11.74 CPU seconds at 3 and 5 GHz, peaking at 299 MiB or less. Band 5 took 33.06 and 33.72 seconds, up to 655 MiB. The larger grids improved the worst error without gaining a 3 dB pass. Flipping band 5 diagonals moved levels by no more than 0.0012 and 0.0064 dB respectively. Dropping the band 4 mode cap from 16 to 12 moved them by under 0.000053 dB at 3 GHz but as much as 0.373 dB at 5 GHz. Lowering the band 5 cap from 24 to 16 moved neither frequency by 0.00035 dB. All costs use one requested worker in Linux processes. Elapsed time varies under shared load.

[Three band grids at 3 GHz](density_bare_3.png) · [5 GHz](density_bare_5.png) · [Band 5 reversal at 3 GHz](ends_bare_3.png) · [5 GHz](ends_bare_5.png)

## Isolate changes in the operator and geometry

I used [a continuous conical strip](onepiece.py) with the same end nodes and axial strip stations as each coupled test. Changing one setting per step provides a check on the origin of the discrepancy.

1. Compare smooth CFIE to the CFIE on the matched meridian. This changes end spacing, the rim and tip grading, the approximation of the ogive and the maximum angular order.
2. Change that matched solve from CFIE to EFIE, preserving its geometry.
3. Replace the conical strip in the continuous EFIE with the triangular belt and the two seams.
4. At 5 GHz on band 4, lower the coupled cap from 24 to 16 to match the proposed cheap setting.

The signed dB changes telescope exactly. These diagnostics are path dependent. The third change includes faceting, the triangular basis and the seam treatment.

At 5 GHz, [the direct EFIE stopped at a cap of 16](mode_attempt.txt) because its last relative angular increment was 0.000332, above the 0.000001 internal test. I raised the cap to 24 and repeated the continuous and coupled calculations. The coupled levels moved by at most 0.00058 dB and phases by 0.0056°. This small change measures the coupled response only. GHOST returns no direct field from its rejected attempt.

|GHz, band|Meridian max dB|Equation max dB|Triangles max dB|Total max dB|
|---|---:|---:|---:|---:|
|3, 4|0.351|0.090|0.053|0.382|
|3, 5|0.189|0.073|0.019|0.209|
|5, 4|0.312|0.089|0.102|0.419|
|5, 5|0.220|0.196|0.109|0.323|

The maxima can occur at different angles. The meridian change makes the largest maximum contribution on all four grids. For example, at 5 GHz, 0° / +60° VV on band 4, the reference is −28.005 dBsm (42.854 dB down, range 0.004 dB) and the coupled result −28.413. The four successive changes are −0.3121, −0.0053, −0.0914 and +0.00025 dB. At 0° / −60° VV the phase changes are +5.367°, +0.706°, −0.214° and +0.0002°. Even with identical nodes on the continuous cone, the EFIE and CFIE can give appreciably different levels. At 5 GHz, band 5 the estimated condition number rose from 3.31 × 10⁴ to 9.75 × 10⁷ when changing CFIE to EFIE, with residuals below 2.4 × 10⁻¹³. Small residuals alone do not bound field errors.

[Replaying the detected profile](detected.py) with 12 intervals per wavelength reproduced the tab’s isolated GHOST term to within 0.00000046 dB and 0.000004° at both frequencies. The 3 and 5 GHz solves took 15.86 and 30.95 CPU seconds and peaked at 981 and 1,039 MiB. The recorded tab times are for the entire vehicle and frequency list. There is no isolated PO timer for its bare term.

I also exchanged the two detected outlines, keeping the frequency and solver settings fixed. At 3 GHz the more detailed 5 GHz outline reduced the maximum level error from 0.334 to 0.016 dB, with no change in the 3 dB count. It took 15.80 seconds and 942 MiB. At 5 GHz, imposing the simpler 3 GHz outline increased the error from 0.022 to 0.919 dB and the maximum phase shift to 8.37°. These trials also change the generated meridian mesh. They show sensitivity to shape processing without identifying a code defect.

[Matched meridians at 3 GHz](round_bare_3.png) · [5 GHz](round_bare_5.png) · [Outline at 3 GHz](outline_bare_3.png) · [5 GHz](outline_bare_5.png)

## Transfer of a complex-field correction

[All signed levels](trial_levels.csv.gz) · [Totals](trial_totals.csv) · [By elevation and polarization](trial_cuts.csv) · [By depth](trial_depth.csv) · [Costs](trial_timing.csv)

I tested a correction that keeps the coupled fin increment and replaces its bare field. In complex meters the result is the coupled finned field plus direct smooth CFIE minus the same coupled mesh with all fins removed. It adds no tunable coefficient. The idea requires the bare-body error to persist after adding fins. Coupling and destructive interference may violate that assumption.

I used the [Round 8 comparison set](../../PO_REVIEW_8/R4) and retained samples where the checked reference levels span at most 0.5 dB. The original 12° fin orientation uses eight controls, nominally band 5 with 4,896 triangles, 550 end intervals and modes through ±24. The controls include a band 4 calculation at higher end resolution. For a transfer check I kept the formula fixed and applied it to the second drawing with longer, thinner swept fins at 19°. Its six controls exclude the candidate meshes and use band 6 with 7,536 triangles, 550 end intervals and modes through ±24 as nominal. Both reference sets use the same coupled kernels as the candidate. This trial measures agreement with the earlier numerical evidence. It cannot detect shared bias.

All candidates use 367 end intervals and modes through ±16. Bands 3 and 4 use 1,696 and 3,136 triangles on the original drawing. Band 4 on the second drawing uses 3,360. The correction uses the highest direct setting, with columns for 8 and 12 intervals per wavelength in the files under `low` and `middle`. The `worse` count uses an absolute error increase above 0.000001 dB. CPU times add separate runs without assuming reuse. Memory uses the largest peak across sequential processes.

|Drawing, GHz, band and plots|Screened|Over 3 dB before → after|Over 0.5 dB before → after|Max dB before → after|Worse|Added CPU s / MiB|
|---|---:|---:|---:|---:|---:|---:|
|[Original, 3, 3](trial_full3_3.png)|428|0 → 0|8 → 4|0.570 → 0.749|216|26.62 / 606|
|[Original, 5, 3](trial_full3_5.png)|368|52 → 52|156 → 168|11.165 → 10.674|168|55.35 / 753|
|[Original, 3, 4](trial_full4_3.png)|428|0 → 0|0 → 4|0.313 → 0.516|268|29.31 / 439|
|[Original, 5, 4](trial_full4_5.png)|368|0 → 0|0 → 4|0.404 → 0.515|160|58.65 / 586|
|[Swept, 5, 4](trial_swept4_5.png)|348|0 → 0|40 → 40|2.429 → 1.981|128|58.52 / 484|

All five screened trials gained and lost zero 3 dB passes. On the original band 3 mesh at 5 GHz, 20 VV and 32 HH samples still missed 3 dB. By depth below the azimuth peak, misses were 36/344 at 0–10 dB, 12/20 at 10–20 dB and 4/4 at 20–30 dB. Across all 432 samples on that mesh, misses increased from 96 to 104. The remaining four trials had zero misses against nominal on all samples. Check the totals for differences against any or all controls separately.

|Drawing and band, GHz, az / el, pol|Nominal dBsm|Depth / range dB|Uncorrected dBsm (Δ dB)|Corrected dBsm (Δ dB)|
|---|---:|---:|---:|---:|
|Original 3, 5, 40° / −60° VV|−28.634|10.732 / 0.493|−37.267 (−8.632)|−39.308 (−10.674)|
|Original 4, 3, 45° / −60° VV|−29.475|12.502 / 0.407|−29.788 (−0.313)|−28.959 (+0.516)|
|Original 4, 5, 55° / −60° VV|−24.909|7.006 / 0.484|−25.078 (−0.169)|−24.394 (+0.515)|
|Swept 4, 5, 25° / +60° HH|−44.463|23.320 / 0.430|−42.034 (+2.429)|−42.482 (+1.981)|

The small 0.5 dB crossings on the original band 4 grid disappear when using either coarser direct setting. They are sensitive to the calibration field and the shared numerical controls. On the swept drawing 12 samples gained a 0.5 dB pass and 12 lost one. The worst discrepancy decreased but the correction left the 3 dB score unchanged and added 58.52 CPU seconds to a 23.02-second run. These tests support keeping the bare-body calculation as a diagnostic. They give no 3 dB reason to add this adjustment to the coupled solver.
