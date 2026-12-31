# R6 · Is the refinement result an integration effect?

**On the original taper, raising integration order moves 284 of 432 levels over 3 dB in the eight-group diagonal space T8 and zero in T8c, which has exactly the same number of unknowns.**

[Levels and integration shifts for T](T_ends.png) · [T middle first](T_center.png) · [L](L_ends.png) · [G](G_ends.png) · [All comparisons and definitions](comparison.md)

Run `bash PO_REVIEW_16/R6/run.sh` on the review checkout. Verify the stored fields with `python -B PO_REVIEW_16/R6/check.py`. Codex built this coupled experiment and the external whole-surface references outside GRIM. Nothing in GRIM changed.

## One placement is exceptionally sensitive

Keep the entire [R1 system](../R1) fixed on the 96 × 8 inch, four-fin PEC ogive at 10 GHz, including 13,104 band triangles, 168 root edges, 733 meridian intervals and GHOST orders through ±40. Vary the integration rule at all 21 current spaces. Use azimuth from +x toward +y at 0° to 355° by 5°, elevations −60°, 0° and +60° above the waterline, VV and HH. The vehicle points along +z. Each comparison includes 432 samples, 108 distinct by symmetry.

For the first test raise the three triangle rules from 7, 25 and 144 points to 12, 36 and 256. The T8 basis has 11,040 coordinates and splits groups at the root and tip first. The upgrade moves all 144 oblique HH and 140 of 144 oblique VV levels by more than 3 dB. The corresponding counts at 0° elevation are zero. By depth below the original T8 cut peak the 284 movements split 184, 64, 32 and four in successive 10 dB bins. Moving those same splits to midspan gives T8c a maximum change of 0.939 dB. The estimated one-norm condition numbers of their worst higher-order sectors are 52.19 million and 0.91 million. Both solve their projected equations to better than 5 × 10⁻¹³ relative. The large condition number indicates susceptibility. It cannot establish the size of any particular error.

At **55°/−60° VV**, the connected 87,840-quadrilateral F871 reference gives **−20.713 dBsm**, 1.376 dB below the peak. The eight numerical controls span 0.254 dB. T8 changes from −36.612 (−15.899 dB from F871) to −5.424 (+15.289 dB), a **+31.189 dB** movement. Both calculations miss a strong return, on opposite sides. At T8 the upgrade increases misses from 256 to 284. At T12 it reduces them from 208 to 192. Across all 14 L and G spaces, no single integration change of this first kind exceeds 3 dB. Small shifts can still cross the 3 dB threshold against F871. No measured absolute error bound exists for the controls.

## A diagnostic using phase

![Observed changes and the complex square of the projection on one root pattern](pattern.png)

Fit the leading spatial pattern of the higher minus base complex root-current change at alternating azimuths in the first quadrant. Keep 54 distinct samples for the test. On T8 the leading pattern has 99.999989% of the squared norm of the fit data and is almost invariant under 90° turns. It leaves **0.0337%** relative root residual on the held samples. A complex constant times the square of the projection reproduces their complex return changes to **0.0134%** relative over the set. Replacing the square with squared magnitude, which removes phase, leaves **45.32%**. With T8c the complex-square residual is **20.34%**.

The [reciprocity argument](comparison.md) explains why a single dominant current response would produce this relationship. This test was motivated by the observed sensitivity. It needs both solves' currents and predicts the difference between two numerical solutions. It gives no justification for removing a mode or declaring a physical resonance.

## Independent integration of all self and shared-edge pairs

Starting from the higher rule, use [R2's direct integrals](../R2) and a separate [incidence assembly](correct.py). At the same 55°/−60° VV look T8 now gives −16.000 dBsm (+4.712 dB from F871). Across all 432 samples T8 returns to the original count of 256 misses with 20 gains and 20 losses. Of those misses 196 lie less than 10 dB down and 60 lie 10 to 20 dB down. Freezing the higher minus base spatial pattern and refitting only the scalar leaves 0.023% relative complex field residual on the held direct minus higher changes and 0.100% on direct minus base.

|Misses against F871 with direct blocks|3|6|8|10|12|8c|10c|
|---|---:|---:|---:|---:|---:|---:|---:|
|[T](direct/A_T_ladder.png)|212|204|256|228|176|200|192|
|[L](direct/A_L_ladder.png)|188|164|180|116|24|172|80|
|[G](direct/A_G_ladder.png)|200|200|216|144|36|176|128|

At 12 groups T gains 36 passes and loses four against the R1 calculation. L and G retain every verdict. Lower resolutions do show exceptions. L10 and G10c each have four movements over 3 dB from base to direct. The signs and 3 dB classifications of the L10 → L12 and G10 → G12 **refinement steps** agree across all three integration choices at every sample. Respectively 104 and 120 steps exceed 3 dB. In both comparisons the complex refinement effect exceeds the larger endpoint integration effect at all 432 samples, in both return and root-current norms. For T10 → T12 only 176 return changes and 112 root changes pass that test against base. The T step crosses the 3 dB boundary between integration choices 76 times.

**A false pass near the peak.** At 65°/−60° HH the three direct T results on the middle-first path at 8, 10 and 12 groups span just 0.476 dB. T12 is −15.457 dBsm, **+6.394 dB** from F871 at −21.851 dBsm. That reference lies 0.494 dB below the cut peak and its eight-control range is 0.227 dB. The larger of the two current steps is 212%. This one distinct failure repeats at quarter turns. Adding the 10% current test rejects every sample on all paths, including the accurate ones.

**Decision.** Keep the phase-sensitive current diagnostic and the 65° regression case. Independent integration makes a large difference for T at some resolutions. It leaves substantial current refinement effects even for L and G. Check the symmetric pattern with an independent frequency and interior-field test before interpreting its origin. No change to the tab follows from this trial.

## Cost and audit

The common higher build and export took 1,037.6 CPU seconds, 1,124.4 seconds elapsed and 4,955 MiB peak. The higher and direct sweeps took 307.6 and 310.9 CPU seconds, 365.4 and 322.2 elapsed. Direct projections peaked at 1,299 MiB with no increase to the build peak. Recomputing the saved R2 self and shared-edge blocks adds 54.2 CPU seconds. The independent assembly reproduced R2's three endpoint returns to better than 1.25 × 10⁻¹⁴ relative and their entire root vectors to better than 3.93 × 10⁻¹³.

[Higher levels](levels.csv.gz) · [Direct levels](direct/levels.csv.gz) · [Direct by depth](direct/level_depth.csv) · [Integration shifts](integration.csv.gz) · [Direct minus base](direct/base.csv.gz) · [Direct minus higher](direct/higher.csv.gz) · [Step sensitivity](interaction.csv) · [All step details](interaction.csv.gz) · [Three-level tests](direct/screen.csv.gz) · [Pattern statistics](pattern.csv) · [Gains and losses](direct/endpoints.csv) · [Timing](direct/timing.csv)
