# R2 · Interior equations on a connected vehicle

**The fins already limit the largest 28 kHz step to 0.398 dB on this drawing, and interior equations reduce it to 0.0157 dB without gaining a single 3 dB pass on that test.**

[Frequency step](step.png) · [10 GHz](center.png) · [10.000028 GHz](offset.png) · [F871](F871.png) · [S24](S24.png) · [H871](H871.png)

Run `bash PO_REVIEW_15/R2/run.sh` from the review checkout or verify the published results with `python -B PO_REVIEW_15/R2/check.py`. Codex built the whole-vehicle reference, direct QR control and interior tests outside GRIM. The numerical checks do not give a measured uncertainty bound. No application code changed.

## Test

Use drawing A, a closed 96 × 8 inch PEC vehicle with a tangent ogive, a 10 inch aft taper and four fins. Connect 264 physical root edges. Keep 871 meridian intervals, 96 angular cells and 32 chord by 16 span by one thickness cell on the fins. There are 87,840 physical quadrilaterals and 175,584 fluxes. Use Q346 integration at both frequencies. See [geometry, equation, independent observations and compact QR audit](method.md).

Azimuth runs from +x toward +y, 0° through 355° in 5° steps. Elevations are −60°, 0° and +60° above the waterline with the nose along +z. VV and HH give 432 samples, 108 distinct. Fit 192 points inside the body with a soft weight of 1. Test 124 different body points and 24 inside the fins. No fin interior point enters this fit. The weight is fixed before comparing either exterior field. Lighter and heavier weights and half the angular sampling test sensitivity.

## Is the bare instability present with the fins attached?

[Round 14 R5](../../PO_REVIEW_14/R5) found a 14.670 dB step on the **bare** ogive at 10 GHz plus 28 kHz. Adding interior equations took it to 0.0105 dB. The present test assembles and solves the **connected** vehicle afresh at both frequencies. The signed step subtracts the 10 GHz level with the same weight and sites. Physical returns can vary over this interval. This comparison measures sensitivity, with no assumption of a constant true return.

|Settings|Maximum absolute step dB|Median absolute step dB|Maximum absolute phase step|Over 3 dB|
|---|---:|---:|---:|---:|
|Plain|0.39772|0.01209|3.127°|0/432|
|Weight 0.1|0.01597|0.00035|0.077°|0/432|
|Weight 1|0.01571|0.00040|0.077°|0/432|
|Weight 10|0.01565|0.00031|0.077°|0/432|
|Weight 1, 96 points|0.01588|0.00044|0.077°|0/432|

The largest plain step is at 20°/+60° VV. The level goes from −38.997 to −39.394 dBsm (−0.398 dB), starting 14.832 dB below its cut peak. At weight 1 the same look moves from −38.56993 to −38.57035 dBsm (−0.00042 dB), 14.312 dB below peak at the first frequency. The largest remaining step is at 45°/−60° VV, from −28.992 to −28.976 dBsm (+0.0157 dB) at 9.786 dB depth. No variant crosses even 0.5 dB on this test. The numerical spread over eight prior 10 GHz controls at the first direction is 1.509 dB.

![Levels and differences at both frequencies](step.png)

## External comparisons at 10 GHz

Compare with the ordinary Codex whole-surface solutions [F871](../../PO_REVIEW_12/R2), [S24](../../PO_REVIEW_12/R7) and [H871](../../PO_REVIEW_12/R6). F871 and S24 use Q246 with 16 and 24 span cells respectively. H871 uses Q358 with 16 span cells. They share the same underlying electric equation and can share errors.

|Comparator|Plain misses over 3 dB|Weight 1 misses|Plain maximum dB|Weight 1 maximum dB|Plain over 0.5 dB|Weight 1 over 0.5 dB|
|---|---:|---:|---:|---:|---:|---:|
|F871|0|0|2.807|1.525|40|64|
|S24|4|0|3.516|2.197|44|68|
|H871|0|0|0.010|1.312|0|44|

The four S24 gains are quarter turns of **one** direction. At 10°/+60° VV, S24 gives −39.607 dBsm, 15.474 dB below its cut peak. Plain Q346 gives −36.091 dBsm (+3.516 dB) and the fit gives −37.410 dBsm (+2.197 dB). The [eight earlier controls](../../PO_REVIEW_13/R4) span 3.509 dB there. This is the widest spread on the entire drawing. Counting it as proof of an accuracy gain would depend on the choice of comparator.

On the 292 samples with an eight-control range at most 0.5 dB, the largest weight 1 shift from plain is 0.377 dB. Both versions stay within 0.5 dB of each of the three comparators on these samples. Over all 432 samples the largest phase difference from H871 grows from 0.084° to 12.655°.

## What the interior check detects

|Frequency and setting|Mean fitted RMS|Mean unused body RMS|Mean unused fin RMS|Mean scaled surface RMS|
|---|---:|---:|---:|---:|
|10 GHz plain|0.16298|0.12084|0.19752|0 by construction|
|10 GHz weight 1|0.00381|0.00648|0.02539|0.000340|
|10.000028 GHz plain|0.18862|0.14057|0.21544|0 by construction|
|10.000028 GHz weight 1|0.00381|0.00648|0.02539|0.000339|

The independent body and fin residuals decrease on every look at weight 1. The scaled surface residual increases. At 10 GHz increasing the weight to 10 brings the fitted RMS to 0.000088 but worsens unused body RMS to 0.00660 and surface RMS to 0.000512.

At 10 GHz the mean relative change in the 264 complex root fluxes is 26.0%. At 25°/+60° VV it reaches 71.6% while the return moves from −32.705 to −32.179 dBsm (+0.526 dB at 8.541 dB depth). The median relative change **between frequencies** drops from 4.63% to 0.0064%. Thus a large current change can coexist with a small level change. The interior check is useful for detecting unwanted currents, but the exterior controls do not justify adopting the fitted level as physical truth.

## Cost and verification

The offset uses a common assembly and two separately timed processes. The original solve takes 92.25 CPU seconds after assembly. The interior experiment, including the five settings, all held probes, root observations and diagnostic checks, takes 210.63 CPU seconds after assembly. Counting the same assembly once for each method gives 507.83 versus 626.21 CPU seconds and 531.17 versus 652.35 elapsed seconds, an extra 118.38 CPU seconds or 121.18 elapsed seconds. Peak RSS rises from 1,239 to 1,957 MiB (+718 MiB). The same 8.284 GB of matrix files serve both solves. The center experiment takes 662.17 CPU seconds and 703.38 elapsed seconds at 1,957 MiB. Timings exclude compilation, plots and the final archive write. One worker ran on a shared Linux machine. These figures price the complete experiment, including checks beyond those needed for one weight.

The original offset solver and the unweighted column of the new implementation agree within 1.11 × 10⁻¹³ m on the complex return and 3.27 × 10⁻¹² relative on the root vectors. The largest estimated condition number of the surface blocks grows from 2.45 million to 16.24 million. The maximum solve residual stays below 1.62 × 10⁻¹¹. The dyadic integration checks differ by less than 1.55 × 10⁻¹¹ on the body and 4.69 × 10⁻¹³ on the fin in relative norm.

The compact direct solve checks the reduction at all five weights. Both unconstrained bare blocks replay the separate saved wall results. The offset also repeats the original full connected solve from the same assembled blocks, including all root observations. [Timing and diagnostic table](timing.csv) includes condition estimates, linear residuals, cross compression, independent integration tests, reciprocal replay, and leakage at the closed footprints.

## Data

[Every signed comparison](levels.csv.gz) · [Summary](summary.csv) · [Cuts](cuts.csv) · [Depth](depth.csv) · [Every interior check](tests.csv.gz) · [Means](residuals.csv) · [Root changes across frequency](roots.csv.gz)

The step rows compare matched settings. Center and offset rows subtract the plain return at the same frequency. F871, S24 and H871 rows use their named 10 GHz references. Gains and losses compare with the corresponding plain difference. An absolute difference strictly over 3 dB counts at all levels. Depth uses the same cut and polarization as the comparator, in 10 dB bins starting at the listed lower edge. The control range is the historical 10 GHz range at the same look in every table. There is no eight-control set at the shifted frequency.
