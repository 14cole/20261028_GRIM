# R5 · A third fin drawing at 3 and 5 GHz

**Both coupled meshes were within 3 dB of every whole-surface control on drawing C, including the four samples excluded by the reference screen.**

[Each level and signed error](levels.csv) · [Geometry audit](drawing.csv) · [Depth groups](bands.csv) · [Cuts](cuts.csv) · [All and screened](by_run.csv) · [Resources](timing.csv) · [Response ranks](ranks.csv) · [Check against direct products](compression.csv)

Run `bash PO_REVIEW_10/R5/run.sh` in the review checkout. It rebuilds the tab fields, both compressed coupled meshes, a direct-product control at 5 GHz and the independent references. Codex built both numerical solvers outside GRIM. The coupled solver uses GHOST end operators. The quadrilateral solver includes the whole conductor and uses no GHOST. These share the PEC idealization and the electric field integral equation. This is an independent numerical comparison without measurements.

## Drawing C

I fixed the [third geometry](drawing.py) before computing its fields. It retains the 96 × 8 inch hull of [A and B](../R1), including the aft taper and 24 inch tangent ogive. Keep the four roots between stations 50.8 and 203.2 mm with 3.75° width. Put the first fin at 7.25° and the others at quarter turns. The new fins have 67.73 mm span with 6 mm thick tips at stations 76.20–194.73 mm and a −7.41 mm tangential offset. This changes several features together. The [audit](audit.py) checks a closed triangular surface, the 32 root and tip corners, and the matching quadrilateral corners in the first sector.

Azimuth 0° through 355° by 5° increases from +x toward +y. The nose points along +z. Elevations are −60°, 0° and +60° from the waterline, VV and HH. The 432 samples at each frequency have 108 distinct combinations for this fourfold drawing. Signed error subtracts the whole-surface D level. Depth is below D's peak on the same elevation and polarization cut. Counts use unrounded absolute differences strictly greater than 3 dB. There is no level floor.

## Methods and resolution

The tab at [153e3a44](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) uses 14,752 triangles with automatic bounces. **Solve the round body with GHOST** is the tab's complex bare-body substitution. Neither coupled solver applies any bare correction. Both use [R1 compression](../R1/solver.py). The reduced band has 2,912 triangles, 4,432 unknowns, 112 root edges and 367 end intervals through ±16. The denser band has 4,624 triangles, 7,016 unknowns, 136 root edges and 550 end intervals through ±24.

The [R9 whole-surface solver](../../PO_REVIEW_9/R1/AUDIT.md) uses four grids at each frequency. All use grading for narrow panels near the poles. C in the grid column denotes the lower meridian count, separate from the drawing name. Use the full level range of these four controls for the 0.5 dB screen. This numerical spread is not an absolute error bound.

|Grid|Meridian × angular|Root × span|Panels|Flux unknowns|Base integration orders|
|---|---:|---:|---:|---:|---|
|D, nominal|395 × 96|24 × 11|40,120|80,144|2/4/6|
|C|330 × 96|20 × 9|33,192|66,288|2/4/6|
|Order|330 × 96|20 × 9|33,192|66,288|3/5/8|
|Angle|330 × 192|20 × 9|64,944|129,696|2/4/6|

[3 GHz controls](controls_C_3.png) · [5 GHz controls](controls_C_5.png) · [3 GHz tab](tab_C_3.png) · [5 GHz tab](tab_C_5.png) · [3 GHz coupled](coupled_C_3.png) · [5 GHz coupled](coupled_C_5.png) · [3 GHz modes](cap_C_3.png) · [5 GHz modes](cap_C_5.png)

## Results

The independent grids span up to 0.0675 dB at 3 GHz. At 5 GHz the largest span is 0.696 dB at 0°/+60° HH and its three quarter turns. These four samples stay in the files and out of the screened counts. Across all controls and all samples, the largest absolute discrepancies are 1.664 dB for the reduced solver and 1.483 dB for the denser one.

|GHz|Screened|Over 3 dB, PO / option / reduced / denser|Median absolute dB, reduced / denser|Max absolute dB, reduced / denser|Over 0.5 dB, reduced / denser|
|---|---:|---:|---:|---:|---:|
|3|432|152 / 132 / 0 / 0|0.040 / 0.022|0.320 / 0.152|0 / 0|
|5|428|152 / 132 / 0 / 0|0.069 / 0.051|1.406 / 1.225|24 / 16|

Of 804 screened samples under 10 dB down, PO missed 284 and the option 236. At 10 to under 20 dB down, PO missed 16/52 and the option 24/52. At 20 to under 30 dB down, both missed 4/4. The option gained 96 and lost 56 passes relative to PO. Each coupled mesh gained 304 and lost zero. Moving from reduced to denser increased absolute error on 160 of 860 samples. The lower mode caps in the files test truncation at the same mesh. Raising the denser cap from 16 to 24 changed levels by at most 0.008 dB. The corresponding reduced-grid change from 8 to 16 reached 1.077 dB.

|GHz, az / el, pol|D dBsm|Depth / range dB|PO dBsm (Δ dB)|Option dBsm (Δ dB)|Reduced dBsm (Δ dB)|Denser dBsm (Δ dB)|
|---|---:|---:|---:|---:|---:|---:|
|3, 30° / +60° VV|−26.271|10.535 / 0.039|−25.077 (+1.194)|−27.621 (−1.350)|−25.977 (+0.294)|−26.119 (+0.152)|
|5, 10° / −60° VV|−18.750|5.278 / 0.050|−47.802 (−29.052)|−24.351 (−5.601)|−18.593 (+0.157)|−18.673 (+0.076)|
|5, 15° / −60° HH|−37.198|20.492 / 0.471|−33.640 (+3.558)|−31.959 (+5.238)|−38.604 (−1.406)|−38.423 (−1.225)|
|5, 0° / +60° HH, excluded|−35.717|16.305 / 0.696|−27.787 (+7.931)|−28.124 (+7.593)|−37.041 (−1.323)|−36.789 (−1.072)|

## Cost and decision

Total CPU seconds over both frequencies and maximum individual peak MiB are 6.25 / 199 for PO, 53.16 / 1,805 for the option, 33.08 / 494 for reduced, 86.25 / 1,278 for denser and 177.52 / 3,149 for nominal D. These are individual runs on the review host. The tab batches two frequencies. They exclude compilation. The coupled runs exploit symmetry and the prescribed geometry.

A separate 5 GHz run on C using direct products took 69.01 CPU seconds and 1,279 MiB against 43.03 and 1,278 compressed. Maximum level change was 7.41 × 10⁻¹⁰ dB and relative root-current change was below 1.30 × 10⁻¹¹. This supports keeping compression. The reduced and denser grids can still err together, especially in weak returns. Results here test a new set of fins on one hull. They do not establish accuracy on a different hull or with asymmetric appendages.
