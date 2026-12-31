# R5 · Propagate every direct self and shared-edge integral

**Direct local integration bought no new 3 dB passes for T12 or G12 on either half-taper drawing, and the four L12 gains came from one direction with a 4.916 dB control range.**

[Common method](../R1/method.md) · [Independent local integrals](../R2) · [All levels](levels.csv.gz) · [Every integration change](changes.csv.gz) · [Design changes](paired.csv.gz)

Run `bash PO_REVIEW_17/R5/run.sh`. This uses [R2](../R2)'s saved integrals. Its runner regenerates those if needed. Audit the stored outputs with `python -B PO_REVIEW_17/R5/check.py`. Codex built the trial, local integrators and whole-vehicle controls outside GRIM.

## Which interactions were replaced?

Use the 96 × 8 inch four-fin PEC drawings A and B at 10 GHz. The aft radius is 5R/6. Each band has 13,104 triangles with 18 chord, 12 span and three thickness cells on the fins. There are 168 wall–fin junctions. Use 733 round intervals through ±40. The [signed incidence assembly](../../PO_REVIEW_16/R6/correct.py) adds the direct minus higher blocks for all self terms and 19,560 distinct shared-edge pairs per drawing, including the reverse interactions. The last direct-order change in each block was below 10⁻⁹ relative. Vertex-only and separated pairs retain the higher rule. Keep the two ends, incident fields, seam equations and current coordinates fixed.

Sample 0° to 355° by 5° from +x toward +y, elevations −60°/0°/+60° from the waterline, VV and HH. Count all 432 looks per drawing, including weak returns and the four symmetry copies. The independent F871 reference uses 87,840 quadrilaterals. Compare with the finer S24 span grid and separate weight-one interior fits on both grids. The four-control range indicates sensitivity without giving an absolute error bound.

|Trial|Largest step from higher, dB|Median root step|Misses against F871 by depth, 0–10 / 10–20 / 20–30 dB|Total|Gains / losses|
|---|---:|---:|---:|---:|---:|
|[A T12](A_T12.png)|0.095|1.520%|0 / 12 / 4|16|0 / 0|
|[B T12](B_T12.png)|0.025|0.902%|4 / 8 / 0|12|0 / 0|
|[A G12](A_G12.png)|0.326|0.575%|4 / 8 / 8|20|0 / 0|
|[B G12](B_G12.png)|0.129|0.545%|0 / 4 / 0|4|0 / 0|
|[A L12](A_L12.png)|1.502|0.462%|24 / 24 / 12|60|4 / 0|
|[B L12](B_L12.png)|0.095|1.607%|0 / 16 / 4|20|0 / 0|

At **15°/+60° HH** on A, L12 goes from −39.490 to −39.667 dBsm (−0.177 dB). F871 gives −42.585 dBsm, 17.253 dB below the cut peak. Error falls from +3.096 to +2.919 dB. The control range is 4.916 dB. Against the other three controls the final errors are +1.246, −1.997 and −1.750 dB. All four gains are rotations of this one sample. The S24 total stays unchanged at 96 L12 misses over both drawings.

Five degrees farther around at **20°/+60° HH**, direct L12 moves from −60.307 to −61.809 dBsm (−1.502 dB, starting 33.247 dB below its cut peak). F871 gives −37.129 dBsm, 11.797 dB down with a 2.531 dB four-control range. The error grows to −24.679 dB. These are the only four integration shifts above 0.5 dB. None exceed 3 dB. Across the 552 individual samples with a four-control range within 0.5 dB, L12 still misses eight, T12 and G12 zero.

![A direct minus higher field and current changes](A_direct_minus_higher.png)

[Same comparison on B](B_direct_minus_higher.png) · [Level by depth](level_depth.csv) · [Steps by cut](step_cuts.csv) · [Gains against the tab](gains.csv) · [Root comparison A](A_roots.png) · [B](B_roots.png)

## Ranking and reference sensitivity

Hold the [296 qualifying comparisons](../R1/method.md) fixed. T12 and G12 each recover all 296 signs against both ordinary grids. Their change miss counts remain zero and four respectively. Taking any of the three integrations on A with any on B gives the same counts against F871. T12 passes all nine combinations versus **all 16** control pairings on 288 samples, G12 on 276. With both spaces pooled, requiring a common change beyond ±0.5 dB and both levels stable within 0.5 dB retains 176 eligible comparisons. All 176 pass against every control pairing. Without qualifying the reference the screen accepts 184/432 and four miss F871.

The choice of control matters more at **20°/+60° VV**. F871 gives −45.906 and −26.578 dBsm, 21.255 and 5.158 dB below the peaks, for +19.328 dB. Direct T12 gives −47.789 and −26.023 dBsm for +21.766 dB, an error of +2.438 dB. Against the fitted 24-cell control at +24.855 dB the error is −3.089 dB. The higher result had a −2.993 dB error against that fit. The four-control ranges are 5.657 dB on A and 0.279 dB on B. This one change takes T12 from four to eight misses against that fit.

[T12 over azimuth](paired_T12.png) · [G12](paired_G12.png) · [L12](paired_L12.png) · [By cut](rank_cuts.csv) · [Control sensitivity](sensitivity.csv) · [Joint screen](joint_counts.csv) · [Crossed settings](robustness.csv)

## Cost and decision

Reusing the [R1](../R1) matrices and R2 data, [direct sweeps](timing.csv) took 48.56 and 49.66 CPU seconds (52.19 and 51.42 elapsed) including 0.262 and 0.249 CPU seconds assembling the corrections. The separate direct integrations took 51.08 and 57.46 CPU seconds. Projection peaks rose from about 1,288 to 1,297 MiB, below the common build peaks of 4,937 and 6,396 MiB. Replacing the original sweep requires only one sweep. The experiment paid for both to isolate the change.

Keep the direct integrals as a control. The evidence gives no reason to adopt this expense as a general remedy. A locally better approximation can move the total the wrong way. No GRIM defect was found in this experiment.
