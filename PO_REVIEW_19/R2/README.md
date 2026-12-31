# R2 · Independent controls on the 66 inch hull

**The ordinary reference repeats within 3 dB everywhere at 3 and 5 GHz but misses 20 of 432 grid comparisons at 7 GHz, where the W1 interior fit reduces the count to eight.**

[Every grid step and azimuth plot](tables.md) · [Method and dimensions](method.md) · [Complex fields](levels.csv.gz) · [Reference ranges](range.csv.gz) · [Design changes](paired.csv.gz) · [Timing](timing.csv)

Rebuild in a disposable review checkout with `bash PO_REVIEW_19/R2/run.sh`. Use `python -B PO_REVIEW_19/R2/check.py` to verify stored arrays and tables without new solves. Codex built this whole-conductor quadrilateral full-wave calculation outside GRIM. The reference uses no coupled trial outputs. No measurement is available here and the absolute reference error remains unknown.

## Six cases on two grids

The new 66 × 8 inch PEC hull has a 10 inch linear aft taper and a 16 inch tangent ogive. Keep the four roots centered at 12° plus quarter turns. Drawing D has an 80.433 mm span and 4.8 mm tip thickness. At 5 GHz compare D with S (span +2.117 mm), O (tangential tip offset +1.058 mm) and K (tip chord +2.117 mm at the forward end). Change only one parameter per design. Repeat D at 3 and 7 GHz.

![Four fin drawings in the local radial, tangential and axial frame](geometry.png)

Use Q246 integration, 96 circumferential cells and all angular orders. Grid a uses 305 meridian intervals, 20 × 8 × 1 fin cells, 30,624 panels and 61,152 physical fluxes. Grid b uses 425 intervals, 24 × 16 × 1 fin cells, 44,000 panels and 87,904 fluxes. The ordinary b result is the primary level for external comparisons. W1 is the control with an additional unit-weight interior electric field fit at 192 body sites. Keep the 124 other body and 24 fin sites for evaluation.

Take 0°–355° by 5° in azimuth from +x toward +y, elevations −60°, 0° and +60° from the waterline, VV and HH. The 432 samples per frequency include 108 distinct combinations and their quarter turns. Grid changes subtract the coarse level from the fine level. Depth is below the coarse peak at that elevation and polarization. No weak sample is discarded. A miss exceeds 3 dB in magnitude. For grid comparisons, this tests numerical repeatability.

## Changes under refinement

The ordinary grid step on D exceeds 3 dB at **0, 0 and 20** of 432 samples at 3, 5 and 7 GHz. At 0.5 dB the counts are 4, 24 and 136. At 3 GHz the largest step falls 43.048 dB below peak, at 75°/−60° VV, from −59.220 to −60.621 dBsm (−1.401 dB).

At 5 GHz on drawing D the largest ordinary grid change occurs at 50°/−60° VV, from −34.396 to −35.530 dBsm (−1.134 dB, 17.849 below peak). W1 changes from −34.663 to −35.714 (−1.051 dB, 18.114 down). At 0.5 dB W1 brings eight back inside tolerance and pushes four out. Weight ten clears eight with no losses but increases the largest change to 1.171 dB. The fit can improve a count while worsening a particular direction.

![D at 5 GHz on both grids, before and after the independent fit](grid_D5.png)

At **7 GHz** all 20 ordinary misses lie 10–20 dB down. Four distinct directions in +60° HH and one in −60° VV account for the misses. The largest occurs at **20°/+60° HH**, from **−41.734 to −47.586 dBsm** (−5.852 dB, 15.460 down). The four-control range is 5.852 dB. With W1 this changes to −44.087 → −47.427 dBsm (−3.339 dB, 17.932 down). W1 clears 16 samples but loses four at 45°/+60° VV and its quarter turns. That step grows from −2.145 to −3.119 dB. Weight ten clears 16 with no losses and leaves a larger maximum step than W1, 3.518 dB.

On grid b the D7 shift from ordinary to W1 stays within 0.381 dB on every look. Yet agreement within 0.5 dB among **all four** controls falls to 224/432, compared with 428 and 388 at 3 and 5 GHz. The small shift on the fine grid alone would miss this sensitivity. W1 lowers held body RMS on D7b from 0.03305 to 0.00308 and held fin RMS from 0.06362 to 0.01124. The RMS scaled surface residual rises from the numerical floor to 0.000304. Both tests matter when choosing a reference.

The [D7 bare hull](parts_D7.png) moves at most 0.458 dB. The connected minus bare field moves over 3 dB in 28 samples. At 75°/−60° VV that component changes from −47.698 to −36.149 dBsm (+11.549 dB, 27.182 down). It includes the response of the entire body to the fins. The median change of the signed junction flux vector falls from 52.71% ordinary to 14.36% with W1. Even the ordinary levels within 0.5 dB include 280 samples in which the junction vector changes by over 10%.

![D at 7 GHz with the strongest grid dependence](grid_D7.png)

## Can the references separate the designs?

The signed design change is X minus D, using positive values when X returns more. The [ordinary qualification](method.md) requires both levels individually to move at most 0.5 dB across grids, with both signed changes in the same direction and each exceeding 0.5 dB in magnitude. Apply the same rule separately to W1. For the strict four-control subset require both qualifications, consistent signs and a range at most 0.5 dB on each drawing. The 16 pairings use the four reference choices on D and on X independently.

On all 1,296 design comparisons at 5 GHz, the four matched controls give the same sign in 1,268. Requiring the same sign across all 16 crossed comparisons lowers that count to **780**. No crossed result differs from the ordinary b change by over 3 dB. This includes 24 samples over 20 dB below the variant peak. The 3 dB test alone would miss the disagreements in direction.

|Selection|S|O|K|All 16 agree in sign|Worst discrepancy from ordinary b, dB|
|---|---:|---:|---:|---:|---:|
|All|432|432|432|780 / 1,296|1.784|
|Ordinary qualifies|56|52|92|200 / 200|0.781|
|W1 qualifies|68|60|92|216 / 220|1.784|
|Both qualify in the same direction|56|52|88|196 / 196|0.781|
|Strict four-control subset|52|48|72|172 / 172|0.491|
|All 16 beyond ±0.5 dB plus complex checks|20|16|36|72 / 72|0.540|

At **25°/+60° VV** ordinary b gives D **−43.312** and K **−48.249 dBsm**, 23.632 and 28.103 dB down. The −4.937 dB change spans −5.642 to −3.153 dB across the 16 choices. The ordinary selection excludes this case. At **0°/+60° VV** the D and K levels of −41.325 and −44.034 dBsm (21.645 and 23.888 down) give −2.709 dB. The ordinary selection retains this case and all 16 signs agree, but the range from −3.351 to −1.928 dB crosses the 3 dB mark.

A smaller step illustrates the sign problem. At 50°/−60° VV, D and S return −35.530 and −36.521 dBsm, 18.839 and 19.762 dB down. The ordinary b step of −0.991 dB spans −2.327 to +0.631 dB over the mixed choices. Neither ordinary grid test passes at this sample.

[All changes](paired.csv.gz) · [Counts](paired_counts.csv) · [By depth](paired_counts_depth.csv) · [By cut](paired_counts_cuts.csv) · [Span](design_S.png) · [Tip offset](design_O.png) · [Chord](design_K.png)

## Checks, cost and limits

The [compact direct QR comparison](compact.csv) at 5 GHz agrees with the structured solution across all five prescriptions to within 6.48 × 10⁻¹⁴ relative amplitude norm, 1.36 × 10⁻¹³ relative root norm and 2.84 × 10⁻¹² dB. It used 624 physical panels, 1,152 fluxes, 8.19 CPU seconds, 8.21 elapsed seconds and 223 MiB peak. This verifies the reduction and fitting algebra on a small problem.

Across six cases, grid a averaged **39.9 CPU seconds** and 43.5 elapsed seconds, with a maximum 1,530 MiB peak RSS. Grid b averaged **95.5 CPU seconds** and 124.1 elapsed seconds, with a maximum 3,676 MiB. The change adds 55.6 CPU seconds per case and about 2.1 GiB at peak. With the reciprocal products available, the fit stage took at most 0.098 CPU seconds and added no observed peak RSS. These runs always prepared those products, so the full cost over an ordinary-only implementation is unknown.

The checks establish numerical sensitivity under simultaneous changes to meridian, chord and span resolution. They share circumference, one thickness cell, integration rule and conducting boundary model. A sharp change in an incremental field can have little effect on the total and vice versa. Treat D7 as a candidate for further refinement, especially near 20°/+60° HH. No result here establishes a defect in GRIM or justifies changing its solver.
