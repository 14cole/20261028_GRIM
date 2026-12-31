# R1 · A finer 10 GHz whole-vehicle reference for A and C

**Verdict.** Refinement moves every individual ordinary or W1 level by less than 3 dB, yet it reverses the C minus A sign at 5°/+60° VV and changes the ordinary comparison by +3.255 dB at 15°/+60° VV.

[Mesh and equations](method.md) · [All levels and complex changes](levels.csv.gz) · [Counts](counts.csv) · [By elevation and polarization](counts_cuts.csv) · [By depth](counts_depth.csv) · [Timing and residuals](timing.csv)

Run `bash PO_REVIEW_19/R1/run.sh` from a disposable review checkout with Bash, a C++17 compiler (g++), Python, NumPy, SciPy, pandas and Matplotlib. Allow 12 GB of scratch space. To check the archives and tables without solving again, use `python -B PO_REVIEW_19/R1/check.py`. Codex built these independent quadrilateral electric field integral equation references outside GRIM. They contain no PO, GHOST or triangular coupled-solver fields.

## What changed

Keep the 96 × 8 inch perfectly conducting rocket and its four swept fins from [Round 18](../../PO_REVIEW_18/R2/README.md). A and C have identical hulls and roots. C changes the span, tip chord, tip thickness and tangential offset. For each drawing retain all 432 looks at 10 GHz, 0° through 355° by 5° from +x toward +y, elevations −60°, 0° and +60° from the waterline, VV and HH. Fourfold symmetry gives 108 distinct samples. Use Q246 integration on all three meshes.

|Grid|Hull circumference × meridian|Fin chord × span × thickness|Physical quadrilaterals|Fluxes|Root connections|
|---|---:|---:|---:|---:|---:|
|F871|96 × 871|32 × 16 × 1|87,840|175,584|264|
|S24|96 × 871|32 × 24 × 1|89,952|179,808|264|
|Q192|192 × 887|40 × 16 × 2|175,680|351,168|336|

**F871 to Q192** changes the circumference, aft meridian, chord and thickness together. The forward meridian stations and 16 span cells stay fixed. Each short edge of the root now has two matched cells. Every physical edge, including each shared junction, is checked by matching vertices independently. The earlier F871 to S24 step changes span alone. S24 to Q192 includes a decrease in span resolution.

![Aft corner of the opening in the hull and the matching fin end on drawing C](root.png)

The ordinary solve imposes the surface equations. W1 also fits the zero electric field at 192 interior body sites with weight one. Both use all 192 signed orders on Q192 and all 96 on each older grid. At each look, use the spread of the six controls from these three grids and two prescriptions as a sensitivity measure. The [five choices on A](A_fit.png) and [on C](C_fit.png) vary interior weight and site count separately. No comparison gives an absolute error bound or a measurement.

## What moved

All steps subtract the first level from the second. Depth below peak uses the same drawing, grid, elevation and polarization. A gain brings a step inside the specified tolerance when both ordinary endpoints switch to W1. A loss moves it outside.

|Step|Ordinary median / max, dB|W1 median / max, dB|Over 0.5 dB, ordinary → W1|Gains / losses at 0.5 dB|Over 3 dB, ordinary → W1|
|---|---:|---:|---:|---:|---:|
|[A · F871 to Q192](A_F871_to_Q192_total.png)|0.107 / 1.140|0.087 / 1.085|72 → 24|56 / 8|0 → 0|
|[C · F871 to Q192](C_F871_to_Q192_total.png)|0.119 / 2.115|0.099 / 0.797|36 → 20|28 / 12|0 → 0|
|[A · F871 to S24](A_F871_to_S24_total.png)|0.070 / 0.709|0.045 / 0.534|16 → 4|12 / 0|0 → 0|
|[C · F871 to S24](C_F871_to_S24_total.png)|0.025 / 0.624|0.029 / 0.546|4 → 4|4 / 4|0 → 0|
|[A · S24 to Q192](A_S24_to_Q192_total.png)|0.112 / 1.593|0.087 / 1.004|68 → 32|40 / 4|0 → 0|
|[C · S24 to Q192](C_S24_to_Q192_total.png)|0.129 / 2.538|0.107 / 0.892|48 → 24|36 / 12|0 → 0|

At **15°/+60° VV** the largest ordinary steps occur on the same look with opposite signs. A moves **−1.140 dB** and C moves **+2.115 dB**. On C, W1 reduces this step to −0.077 dB. The five-prescription range on C contracts from 2.588 to 0.474 dB. The largest W1 step on C moves to **30°/−60° HH**, −33.229 to −34.026 dBsm, −0.797 dB, 15.004 and 15.650 dB down. The corresponding prescription ranges are 1.165 and 0.223 dB. On A the largest W1 step is **15°/+60° HH**, −39.477 to −40.562 dBsm, −1.085 dB, 16.464 and 17.601 dB down. The ranges are 1.816 and 0.891 dB.

|Depth below first peak, dB|A ordinary over 0.5 / total|A W1|C ordinary|C W1|
|---|---:|---:|---:|---:|
|0 to 10|36 / 372|4 / 376|8 / 356|0 / 352|
|10 to 20|36 / 60|20 / 56|24 / 72|20 / 76|
|20 to 30|0 / 0|0 / 0|4 / 4|0 / 4|

All these bins have zero individual F871 to Q192 steps over 3 dB. Fitting only Q192 while keeping F871 ordinary leaves 68 steps above 0.5 dB on A and 52 on C. With both grids fitted, C's maximum phase step increases from 4.96° to 16.73° even as its maximum level step falls.

![All ordinary and fitted levels on drawing C and signed steps on the new mesh](C_F871_to_Q192_total.png)

## The disputed looks

All four looks are at **+60° elevation**. Parentheses give depth below each cut peak in dB. Positive C minus A means C returns more. The last column subtracts the ordinary F871 change even in the W1 rows.

|Look|Grid and prescription|A, dBsm (depth)|C, dBsm (depth)|C minus A, dB|Shift, dB|
|---|---|---:|---:|---:|---:|
|5° VV|F871 ordinary|−33.039 (8.839)|−33.973 (14.915)|−0.933|0|
||Q192 ordinary|−33.762 (9.764)|−33.615 (14.448)|+0.147|+1.080|
||Q192 W1|−33.723 (9.692)|−33.610 (14.415)|+0.113|+1.046|
|15° VV|F871 ordinary|−38.418 (14.218)|−42.824 (23.766)|−4.406|0|
||Q192 ordinary|−39.558 (15.560)|−40.708 (21.541)|−1.150|+3.255|
||Q192 W1|−39.560 (15.528)|−40.809 (21.615)|−1.250|+3.156|
|85° VV|F871 ordinary|−37.761 (13.562)|−36.968 (17.910)|+0.793|0|
||Q192 ordinary|−38.723 (14.725)|−37.260 (18.093)|+1.463|+0.670|
||Q192 W1|−38.644 (14.613)|−37.285 (18.091)|+1.359|+0.566|
|15° HH|F871 ordinary|−41.235 (18.251)|−37.852 (12.340)|+3.382|0|
||Q192 ordinary|−41.175 (18.233)|−38.001 (12.368)|+3.175|−0.208|
||Q192 W1|−40.562 (17.601)|−37.683 (12.203)|+2.880|−0.503|

|Look|Six-control ranges A / C, dB|Old 16 combinations, dB|Four Q192 combinations, dB|All 36 combinations, dB|
|---|---:|---:|---:|---:|
|5° VV|0.806 / 0.579|−1.233 to −0.230|+0.107 to +0.153|−1.233 to +0.153|
|15° VV|1.184 / 2.538|−4.828 to −1.130|−1.251 to −1.149|−4.828 to −1.106|
|85° VV|1.285 / 0.596|+0.470 to +1.262|+1.359 to +1.463|+0.153 to +2.034|
|15° HH|1.757 / 1.147|+1.379 to +4.283|+2.562 to +3.493|+1.379 to +4.283|

At **5° VV** every old pairing favors C and every new pairing favors A. The new difference is less than 0.16 dB and the sign remains unresolved. At **15° VV** the sign holds, while the magnitude moves across 3 dB. At **85° VV** every control has C higher, but mixed choices can put the margin below 0.5 dB. At **15° HH** C stays higher by more than 1 dB, and even the matched Q192 controls straddle a 3 dB change.

[Signed design changes and complex fields](changes.csv.gz) · [All prescriptions](changes.csv) · [By cut](changes_cuts.csv) · [By depth](changes_depth.csv) · [Complex steps](complex_steps.csv.gz) · [Summary](complex_steps.csv) · [Complex field plot](complex.png) · [Change in the dB comparison](change_step.png)

The choice of baseline matters. Comparing ordinary to ordinary, the F871 to Q192 change in **C minus A** exceeds 0.5 dB at 76 looks and 3 dB at four. Comparing W1 to W1, those counts fall to 16 and zero, with 68 gains and eight losses at 0.5 dB and four gains and zero losses at 3 dB. F871 W1 already gives −1.480 dB at 15° VV. Comparing Q192 W1 with ordinary F871 retains the four discrepancies above 3 dB and raises the count above 0.5 dB to 88. The largest change in the **complex** C minus A vector grows from 2.678 mm ordinary to 2.811 mm with W1.

![Drawing levels and C minus A with the range of reference choices](paired_plain.png)

## Which design conclusions survive?

Keep the [Round 18 selections](../../PO_REVIEW_18/R2/method.md) fixed before examining Q192. Count each sample once if **any** of the 36 independent choices reverses the ordinary F871 sign or shifts the change by more than 3 dB. The last column requires every comparison to agree in direction and have magnitude above 0.5 dB.

|Selection|Samples|Sign reversals|Over 3 dB|Largest shift, dB|Clear beyond ±0.5 dB|
|---|---:|---:|---:|---:|---:|
|All|432|32|4|3.300|292|
|Old ordinary pair qualifies|296|4|4|3.300|272|
|Old ordinary and W1 pairs qualify and agree|288|0|4|3.300|268|
|Old ordinary pair passes complex checks|216|0|0|2.117|200|
|Old four controls agree and each drawing spans at most 0.5 dB|204|0|0|0.987|188|

When both drawings use **the same control**, only eight of 432 signs reverse. Four are the 5°/+60° VV sample and rotations. The other four are 80°/0° HH and rotations, where the ordinary difference goes from +0.000305 to −0.001207 dB. All four changes above 3 dB are 15°/+60° VV and rotations, more than 20 dB down on C. Among the stricter 204, the new six-control ranges remain within 0.5 dB on both drawings at 168 samples. Of these, 152 also have a signed margin beyond ±0.5 dB across all 36 combinations. Those final counts use Q192 to select the samples. Only four of the 204 were 10 dB or more below the F871 C peak. All 152 in the final subset are less than 10 dB down on C. This test gives little evidence for weak looks.

[W1 levels and change](paired_W1.png) · [All six controls per look](paired.csv.gz) · [Every pairing](pairings.csv.gz) · [All selections](paired.csv) · [By cut](paired_cuts.csv) · [By depth](paired_depth.csv)

## Why a small level change can mislead

At **15°/+60° HH on A**, the ordinary level changes by only **+0.059 dB**, from −41.235 to −41.175 dBsm, 18.251 and 18.233 dB below the respective peaks. Updating the complex bare field alone gives +0.552 dB. Updating only the connected minus bare field gives −0.527 dB. The two complex changes point 160.1° apart. Their vector sum determines the new level. These substitutions diagnose cancellation and cannot establish which term is right.

[Component checks on A](A_components.png) · [On C](C_components.png) · [All substitutions](components.csv.gz) · [Totals](components.csv) · [A bare](A_F871_to_Q192_bare.png) · [A increment](A_F871_to_Q192_increment.png) · [C bare](C_F871_to_Q192_bare.png) · [C increment](C_F871_to_Q192_increment.png)

The mesh step also reveals changes of current hidden by steady exterior levels. Sum each long side of the root into eight fixed axial intervals and each short end into one, keeping 72 signed complex fluxes on the four fins. Relative change divides the norm of the difference by the F871 norm. A quiet change exceeds 10% in that norm while the level remains within 0.5 dB.

|F871 to Q192|Median / max root change|Over 10%|Quiet|Q192 held body / fin RMS|
|---|---:|---:|---:|---:|
|A ordinary|20.82% / 61.43%|332|260|0.03977 / 0.08556|
|A W1|3.19% / 5.94%|0|0|0.00454 / 0.02674|
|C ordinary|24.53% / 74.38%|400|364|0.04590 / 0.18223|
|C W1|3.19% / 5.54%|0|0|0.00369 / 0.02610|

With incident amplitude one, the RMS values cover all components and looks at 124 held body and 24 held fin sites. W1 raises the scaled surface residual from the solve floor to 0.000167 on A and 0.000133 on C. W1 held fin RMS is lower on S24 at 0.01575 and 0.02110, respectively. Finer chord, thickness and hull resolution do not compensate here for the difference in span resolution.

**The old span check misses 100 of 108 ordinary changes over 0.5 dB.** It flags eight of 72 on A and zero of 36 on C, with 12 false alarms across the two drawings. It misses all 44 W1 changes over 0.5 dB, with eight false alarms. Flagging an old four-control range above 0.5 dB catches 68 ordinary changes with 64 false alarms, and 28 W1 changes with 104 false alarms. With zero individual steps over 3 dB, sensitivity at that threshold is untested.

[Root fluxes by look](roots.csv.gz) · [Root and held-field statistics](currents.csv) · [Old screens by look](screen.csv.gz) · [Hits and false alarms](screen.csv) · [By cut](screen_cuts.csv) · [By depth](screen_depth.csv)

## Independent checks and cost

Independent vertex matching recovers all 351,168 fluxes and all 336 junction connections on each mesh. Local-frame fin coordinates match within 8.4 × 10⁻¹⁷ m. The minimum interior clearance is at least 2.314 mm. A direct dense physical QR solution on a compact 2,240-flux control agrees with the 192-order reduction within 6.7 × 10⁻¹¹ dB over all five prescriptions. On the full meshes the largest relative solve residual is 1.24 × 10⁻¹² or less. The largest estimated condition numbers are 5.02 × 10⁵ for the ordinary blocks and 5.20 × 10⁶ for the fit systems.

A single pass over the fin and wall interactions accumulates two compressed matrix products. On ten held random vectors per order, relative discrepancies stay below 5.8 × 10⁻¹⁴. Direct reintegration of 12 full-size C supports at ten orders gives an aggregate relative difference of 3.06 × 10⁻¹⁴. These tests check algebra and compression. They cannot establish convergence of the integral equation on the physical drawing.

[Archive A](A.npz) · [Archive C](C.npz) · [Topology](geometry.csv) · [Site clearances](sites.csv) · [Compression by mode](rank.csv) · [Direct support checks](sample.csv) · [Compact full QR](compact.csv) · [Verification](check.py)

|Grid and drawing|CPU seconds|Elapsed seconds|Peak RSS, MiB|Peak matrices, GB|
|---|---:|---:|---:|---:|
|F871 A|315.8|320.1|1,973.3|8.284|
|Q192 A|809.0|858.5|3,291.4|11.193|
|F871 C|266.4|299.7|1,960.4|8.284|
|Q192 C|814.7|983.5|3,323.4|11.193|

Each row counts one wall build. The actual single-thread Q192 pair shares that build, taking **1,535.3 CPU seconds and 1,753.0 elapsed seconds** for assembly and solve. Timings exclude compilation, archive writes, separate verification and plotting. The old rows are archived runs, so differences include machine load. Relative to those rows Q192 adds about 493 CPU seconds and 1,318 MiB on A and 548 CPU seconds and 1,363 MiB on C. After the response products are available, the four interior fits together take 0.107 and 0.118 CPU seconds without increasing peak RSS. The solves include the observation drives, so these final fit times omit the earlier work needed to support them.

**Interpretation.** The previous grid check tested span alone. This calculation finds sensitivity to changes that check left out, with no evidence of a coding error in GRIM. Keep the 5°/+60° VV ranking open and the sign at 15°/+60° VV separate from its size. A further test should vary span on the new hull while keeping the two cells across the thickness, then vary the hull independently.
