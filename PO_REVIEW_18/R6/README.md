# R6 · Fit strength, site placement and frequency stability

**Weight one suppresses every frequency-step discrepancy above 3 dB across the five current spaces on both drawings, yet a smooth response still conceals large errors at individual looks.**

[Definitions and files](method.md) · [Signed level comparisons](settings.csv.gz) · [Every signed frequency step](changes.csv.gz) · [Misses by depth](sensitivity_depth.csv) · [Center flags](screen.csv.gz) · [Weight and site changes](options.csv)

Run `bash PO_REVIEW_18/R6/run.sh` in a review checkout. Use `python -B PO_REVIEW_18/R6/check.py` for the saved data. Codex built the external coupled trial and independent whole-vehicle controls outside GRIM. The fit uses interior electric fields only. All choices were fixed before the vehicle fits. No setting is switched by direction, drawing or frequency.

The 96 × 8 inch PEC vehicles share the full taper and four roots. C changes fin span, tip chord, offset and thickness together. Use 13,104 triangles, 733 end intervals and orders −40 to +40 against 87,840 independent quadrilaterals. Azimuth runs from +x toward +y by 5° from 0° to 355°, elevations −60°/0°/+60°, VV and HH. Each frequency includes 432 samples with quarter turns, 108 distinct. Compare 9.9999, 10 and 10.0001 GHz. The last point is diagnostic. The signed error subtracts ordinary Q246 at the same frequency, with a second comparison against fitted Q246. Neither is measured truth.

## Which choices matter?

These are counts outside ±3 dB out of 1,296 for each row and setting. Weak, W1 and strong use weights 0.1, 1 and 10 on the same 192 body sites. Half uses 96 sites. Near adds three inboard locations on each fin. Both use weight one. The final column shows the two fitted-control counts. [Full counts](sensitivity.csv) · [Opposing gains and losses vs W1](options_freq.csv)

|Drawing and space|Plain|Weak|W1|Strong|Half|Near|W1 / strong vs fitted|
|---|---:|---:|---:|---:|---:|---:|---:|
|A T12|260|8|0|0|4|0|12 / 12|
|A G12|184|4|0|0|4|0|12 / 12|
|C T12|240|0|0|0|4|0|0 / 0|
|C G12|156|12|4|0|12|12|12 / 0|

* Strong gains four passes over W1 against the ordinary control and 12 against the fitted control on C G12, without losses. All occur 10–20 dB below peak. It changes no 3 dB count for these spaces on A. At 10 GHz both strong solutions on C also pass all four center controls. On A both still miss four against each fitted grid. The extra weight warrants an independent test.
* There is a cost to stronger weighting even when the pass counts improve. On C G12 the median scaled surface residual rises from 0.32% to 0.63%. Absolute error grows on 724 of 1,296 samples against the ordinary control. C T12 gets farther away on 728, A G12 on 636 and A T12 on 644. None crosses from pass to miss in these four comparisons.
* Halving sites costs four passes on A T12, A G12 and C T12 and eight on C G12 relative to W1. Adding fin sites decreases both held body and tipward RMS on 1,080 C G12 samples and **loses eight passes even among those improvements**. For A T8 it raises the miss count from 348 to 428. A T8c moves the other way, 444 to 384. The extra sites have no uniform benefit.

![How site choice and weight change the C G12 return](C_G12_center.png)

### A direction that distinguishes the settings

At 10 GHz and 85°/+60° VV on C, ordinary Q246 is −36.968 dBsm, 17.910 dB down. The fitted control gives −36.823. The five prescriptions on that grid span 0.514 dB and the two prescriptions on two span grids span 0.279 dB. These are different sensitivity tests. Absolute error remains unknown.

|G12 setting|Level, dBsm|Signed error, dB|Held body RMS|Held tipward RMS|
|---|---:|---:|---:|---:|
|Plain|−45.522|−8.554|0.35845|0.17425|
|Weak|−40.393|−3.425|0.02246|0.04655|
|W1|−39.935|−2.967|0.00615|0.03484|
|Strong|−38.707|−1.739|0.00399|0.03462|
|Half|−40.385|−3.417|0.00874|0.03824|
|Near|−40.143|−3.175|0.00605|0.03104|

The W1 low-to-high levels move from −39.926 to −39.944 dBsm, a step of −0.017 dB using unrounded values. Ordinary Q246 moves from −37.074 to −36.834 (+0.240 dB). The upper W1 error reaches −3.110 dB. The small frequency change hides this threshold crossing.

## What the frequency test detects

Compare each step with the same signed Q246 step, keeping center-to-low, center-to-high and low-to-high separate in [step.csv](step.csv). Out of 1,296 steps per space, W1 clears all 472 and 252 discrepant steps on A T12 and G12 and all 352 and 196 on C. It loses none. The largest discrepancies after fitting are 0.934, 0.939, 0.509 and 0.515 dB respectively. No W1 step differs by more than 3 dB from either control on any of the five spaces.

Flag a center error when the three trial levels span more than 0.5 dB. Before fitting, the flag catches all 192 T12 and 36 G12 center misses on A with 96 and 200 false alarms. On C it catches all 152 and 36 with 116 and 168 false alarms. **After fitting, it raises no flags in any space.** On A it misses all 116 T8, 148 T8c and 12 L12 center failures. On C it misses all 84, 44 and eight respectively. No T12 or G12 center miss exists against ordinary Q16, so their detection rate at the center cannot be established. [Flags by depth](alarms_depth.csv) · [Flags by cut](alarms_cuts.csv)

![Frequency changes before and after fitting](A_T8_steps.png)

### Does agreement within the trial find reference-sensitive cases?

This additional check at 10 GHz treats a sample as sensitive when **either** W1 result, T12 or G12, misses **any** of the four center controls. There are four such samples on A and eight on C. No W1 space misses all four at one direction. Flag a spread above 0.5 dB among the listed trial levels. The reference values are used only to score the flag. [Every decision](center_agreement.csv.gz) · [Totals](agreement.csv)

|Levels used for the flag|A hits / false alarms / missed|C hits / false alarms / missed|
|---|---:|---:|
|Both W1 bases|0 / 36 / 4|8 / 16 / 0|
|Both bases at all three weights|4 / 124 / 0|8 / 120 / 0|
|Both bases at all five fits|4 / 136 / 0|8 / 124 / 0|

At 15°/+60° HH on A the W1 bases differ by only 0.298 dB, but their largest discrepancy across the controls is 4.292 dB. The three-weight test catches the split. It also flags 124 passes. This diagnostic measures reference sensitivity and gives no general accuracy guarantee.

## Cost on drawing C at 10 GHz

The [single-setting timing](../R5/isolated_settings.csv) starts at the already built matrices and includes projection, factorization and all four sectors. The [plain and W1 runs](../R5/isolated.csv) use the same approach. The 44.7 CPU seconds for the observation rows are shared inside the 1,100.6-second build, peak 5,396 MiB. RSS below is the solve process peak. These are single runs, so small timing differences carry little weight.

|Setting|T12 CPU seconds / MiB|G12 CPU seconds / MiB|
|---|---:|---:|
|Plain|10.19 / 1,145|15.13 / 1,294|
|Weak|12.73 / 1,203|18.20 / 1,348|
|W1|12.63 / 1,203|18.43 / 1,348|
|Strong|12.69 / 1,205|18.50 / 1,346|
|Half|11.96 / 1,178|17.65 / 1,327|
|Near|12.99 / 1,207|18.64 / 1,351|

Keep W1 as the primary comparison. Repeat W1 and strong on a new geometry and frequency before preferring either. The results identify limitations of the coupled approximation and of diagnostics based on stability. They establish no GRIM code error.

## Every azimuth cut

|Drawing and space|Low, GHz|Center, GHz|High, GHz|Changes|
|---|---|---|---|---|
|A T8|[9.9999](A_T8_low.png)|[10](A_T8_center.png)|[10.0001](A_T8_high.png)|[Steps](A_T8_steps.png)|
|A T8c|[9.9999](A_T8c_low.png)|[10](A_T8c_center.png)|[10.0001](A_T8c_high.png)|[Steps](A_T8c_steps.png)|
|A T12|[9.9999](A_T12_low.png)|[10](A_T12_center.png)|[10.0001](A_T12_high.png)|[Steps](A_T12_steps.png)|
|A L12|[9.9999](A_L12_low.png)|[10](A_L12_center.png)|[10.0001](A_L12_high.png)|[Steps](A_L12_steps.png)|
|A G12|[9.9999](A_G12_low.png)|[10](A_G12_center.png)|[10.0001](A_G12_high.png)|[Steps](A_G12_steps.png)|
|C T8|[9.9999](C_T8_low.png)|[10](C_T8_center.png)|[10.0001](C_T8_high.png)|[Steps](C_T8_steps.png)|
|C T8c|[9.9999](C_T8c_low.png)|[10](C_T8c_center.png)|[10.0001](C_T8c_high.png)|[Steps](C_T8c_steps.png)|
|C T12|[9.9999](C_T12_low.png)|[10](C_T12_center.png)|[10.0001](C_T12_high.png)|[Steps](C_T12_steps.png)|
|C L12|[9.9999](C_L12_low.png)|[10](C_L12_center.png)|[10.0001](C_L12_high.png)|[Steps](C_L12_steps.png)|
|C G12|[9.9999](C_G12_low.png)|[10](C_G12_center.png)|[10.0001](C_G12_high.png)|[Steps](C_G12_steps.png)|
