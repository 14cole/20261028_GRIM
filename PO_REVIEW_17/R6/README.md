# R6 · A frequency test of the invariant current on the original taper

**The original T8 calculation has an isolated sensitive direction at 10 GHz that accounts for almost the entire complex return change under a 100 kHz step.**

[Method and equations](method.md) · [Signed levels](levels.csv.gz) · [Changes from 10 GHz](changes.csv.gz) · [Reference changes](controls.csv.gz) · [Dense spectra](spectrum.csv)

Run `bash PO_REVIEW_17/R6/run.sh` from the review checkout. Check the saved data with `python -B PO_REVIEW_17/R6/check.py`. Codex built both the coupled trial and the independent whole-vehicle controls outside GRIM. The tab's bare-body replacement does not use this coupled trial.

## The same body and the same wave number on both sides

Return to the original 96 × 8 inch closed PEC ogive, drawing A, with four swept fins and aft radius 2R/3. Use 13,104 band triangles, 18 chord, 12 span and three thickness cells, 168 root fluxes, 733 meridian intervals on the two ends and harmonics through ±40. Solve the whole conductor independently using [R3](../R3)'s 87,840-quadrilateral grid at each frequency. Compare to the ordinary Q246 solution and to its weight-one interior fit. The point 100 kHz above 10 GHz is diagnostic. The reference has no measured absolute bound or independent span refinement at those offsets.

Use 0° through 355° by 5° from +x toward +y at −60°, 0° and +60° from the waterline, VV and HH. The 432 samples at each frequency include 108 distinct combinations and all weak returns. The [10 GHz replay](replay.csv) reproduces the earlier higher-order complex fields to within 3 × 10⁻¹⁰ relative and the oriented root currents to within 7 × 10⁻¹⁰ on every trial.

At **40°/−60° HH** T8 gives **+16.135 dBsm** at 10 GHz against **−22.817 dBsm**, a **+38.953 dB** error with the reference only 1.461 dB below the cut peak. The eight center controls span 0.395 dB. At 9.9999 GHz the levels are −31.554 and −22.843 dBsm (−8.711 dB, 1.543 dB down). The trial changes **−47.690 dB** from 2.468 dB below its own peak. The ordinary control moves −0.026 dB. The ordinary and fitted levels differ by 0.104 and 0.128 dB at those two frequencies.

At the earlier **55°/−60° VV** test, T8 gives −5.424 versus −20.713 dBsm at the center (+15.289 dB, 1.376 dB down, 0.254 dB eight-control range). At 9.9999 GHz it gives −20.527 versus −20.723 dBsm (+0.196 dB, 1.365 dB down, 0.062 dB between controls). T8c ties different currents on the same triangles and has the same 11,040 unknowns. At that lower point T8c gives −42.356 dBsm, a −21.633 dB error.

## The invariant-sector spectrum

A dense singular value decomposition of the 2,760 by 2,760 T8 block gives a smallest singular value of 1.176 × 10⁻⁸ at 10 GHz. The second smallest is 680.23 times larger. The two-norm condition number is 5.11 million. The corresponding gaps for T8c and T12 are 11.82 and 23.91. At 9.9999 GHz T8's smallest value rises to 1.836 × 10⁻⁶, and its condition number falls to 32,736. These values depend on the stated coordinate normalization.

The projected root trace of the 10 GHz singular vector has absolute normalized inner product **0.99999965** with the direction obtained earlier by changing the integration rule. The two calculations use different data. The singular vector uses the matrix alone. The earlier pattern used the solved current changes at 54 incident columns. Aligning the two uses no level fit.

[Residuals of the singular equations](singular.csv) · [Return and root changes from the singular triplet](modes.csv) · [Every complex contribution](triplet.csv.gz)

The upper point gives a smallest T8 value of 1.832 × 10⁻⁶, a gap of 4.80 and a condition number of 32,831. Across the five complete spectra, inverse iteration and dense decomposition agree on the smallest value within 2.68 × 10⁻¹² relative. Use the dense values for gaps. The iterative estimate of the T8 center gap was 680.33. Both equations for all nine singular triplets have relative residuals below 2 × 10⁻⁷.

## Frequency response

The following counts are misses over 3 dB against **ordinary Q246 at the same frequency**. Each cell gives the total out of 432, then the split by reference depth 0–10 / 10–20 dB below the peak for that cut. There are no deeper reference levels in these cuts. The last two columns count trial movements over 3 dB from the center at each offset, irrespective of the reference.

|Basis|9.9999 GHz|10 GHz|10.0001 GHz|Moves down-step|Moves up-step|
|---|---:|---:|---:|---:|---:|
|[T8](T8_steps.png)|136 (100/36)|284 (224/60)|160 (108/52)|284|284|
|[T8c](T8c_steps.png)|180 (140/40)|200 (156/44)|172 (136/36)|156|104|
|[T12](T12_steps.png)|28 (8/20)|192 (136/56)|40 (16/24)|204|196|
|[L12](L12_steps.png)|16 (0/16)|24 (0/24)|76 (36/40)|4|56|
|[G12](G12_steps.png)|132 (84/48)|36 (16/20)|16 (0/16)|124|4|

At **85°/+60° HH**, the biggest step, T8 goes from +2.790 to −63.273 dBsm on the upper step (−66.063 dB, starting 7.245 dB below its own peak). Ordinary Q246 goes from −30.895 to −30.915 dBsm (−0.020 dB, 7.912 and 7.944 dB down). The trial errors are +33.685 and −32.358 dB. The ordinary and fitted controls differ by 0.014 and 0.030 dB.

![T8 levels and changes, with the reference changes dashed](T8_steps.png)

[Lower point](low_place.png) · [Center](center_place.png) · [Upper point](high_place.png) · Full-resolution [lower](low_fine.png), [center](center_fine.png), [upper](high_fine.png) · [Misses by cut](level_cuts.csv) · [By depth](level_depth.csv) · [Changes, gains and losses](step.csv)

## How much does one direction explain?

The first column measures the fraction of squared root change in the invariant sector. The next three give relative residuals on 54 held incident columns using the earlier frozen T8 root direction. A complex scalar is refit per step on the other 54 columns. The last column instead propagates just the weakest singular contribution at each frequency and takes the difference, with **no fit**. It tests all 108 distinct columns.

|T8 offset|Invariant root share|Held root residual|Held complex square field residual|Held magnitude-only residual|Single-triplet field residual|
|---|---:|---:|---:|---:|---:|
|[−100 kHz](low_pattern.png)|99.997%|0.713%|0.375%|45.35%|0.410%|
|[+100 kHz](high_pattern.png)|99.968%|1.848%|0.687%|45.26%|0.711%|

The singular test measures the norm of the entire complex change. It does not guarantee a small error on each look. Its field residual rises to 14.76% and 36.68% for T8c and is 5.35% and 1.53% for T12. The original root-pattern test still needs both solved currents. The whole-vehicle quadrilateral controls show a [different pattern](../R3). The evidence identifies sensitivity of the coupled trial. It does not locate a physical resonance.

[Pattern statistics](pattern.csv) · [Every complex field step on the distinct columns](complex.csv.gz)

## Would a frequency check flag a bad level?

Flag the center if the total range over the three trial levels exceeds 0.5 dB. Count a hit if the center misses ordinary Q246 by more than 3 dB. Test the same threshold on every space.

|Basis|Hits|False alarms|Missed detections|Correct quiet samples|Within 3 dB at all three frequencies|
|---|---:|---:|---:|---:|---:|
|T8|284|4|0|144|148|
|T8c|196|84|4|148|192|
|T12|192|96|0|144|240|
|L12|20|176|4|232|352|
|G12|36|200|0|196|296|

Even on the 292 center looks with eight controls within 0.5 dB, this flags all 148 T8 misses with no false alarms but flags 92 L12 passes and 104 G12 passes. Frequency spread alone cannot provide a general decision rule. These are different current spaces on the same drawing. Neither the threshold nor the choice between L and G is validated on a new hull at these offsets.

[Screen per look](screen.csv.gz) · [Counts by region and selection](screen_counts.csv)

## Cost and decision

The [three builds](timing.csv) took 1,028–1,033 CPU seconds each (1,277–1,500 elapsed), peaking below 4,142 MiB. Each five-space sweep added 66–70 CPU seconds. The inverse-iteration diagnostics took 3.52 CPU seconds in total within those sweeps. The separate dense spectra cost 66.39 CPU seconds together and peaked below 1,120 MiB. The largest relative solve or projected retest residual was below 4.70 × 10⁻¹³. Small algebraic residuals coexist with large physical discrepancies here.

Retain the singular-direction and interior tests for diagnosis. Even the full-resolution spaces exchange places in the accuracy ranking across 200 kHz. The next comparison needs a formulation that controls the interior field across frequency and a fresh geometry. The results concern an external trial and establish no new defect in GRIM.
