# R3 · Checking the weak 5 GHz returns with matched meshes and integration

**At 65°/−60° VV on drawing A, the reduced solver is 3.508–4.088 dB low against all six fine references, and 0.466 dB of their 0.580 dB range comes from changing integration on one unchanged mesh.**

[Critical looks](focus.png) · [All levels and signed differences](levels.csv) · [Resolution changes](controls.csv.gz) · [Sensitivity](sensitivity.csv) · [Paired changes](pairs.csv) · [Scores](scores.csv) · [Depth](depth.csv) · [Cuts](cuts.csv) · [Cost and conditioning](timing.csv)

Run `bash PO_REVIEW_10/R3/run.sh` in this checkout. To verify the archived fields alone run `python -B PO_REVIEW_10/R3/check.py`. Codex built the independent whole-conductor reference and the coupled trials outside GRIM. The reference is a quadrilateral Galerkin electric field integral equation over the joined exterior, including every angular index. It uses no GHOST, triangular solver kernels or axial interfaces. See the [assembly and analytic sphere checks](../../PO_REVIEW_9/R1/AUDIT.md). The candidate and reference both assume a perfect conductor and share the electric field formulation. The reported ranges measure numerical sensitivity. No measured error bound is available.

## Drawings and conventions

The two vehicles have a 96 × 8 inch PEC hull with its nose along +z. Four fins span stations 50.8 to 203.2 mm at their roots on the aft taper. [Drawing A](../../PO_REVIEW_9/R1/README.md) has 76.2 mm span, 5 mm thick tips and the first fin at 12°. [Drawing B](../../PO_REVIEW_9/R4/README.md) has 93.13 mm span, 4 mm thick tips, a tangential offset of 5.29 mm and the first fin at 19°. Azimuth goes from +x toward +y at 0° through 355° by 5°. Elevations are −60°, 0° and +60° from the waterline, VV and HH. Only 108 of 432 samples per design are distinct under quarter turns. All samples, including deep nulls and repeated sectors, enter the full tables.

Signed level differences subtract D, the same nominal whole-body solution as in Round 9. A depth is the distance below D's peak on that elevation and polarization cut. A miss is an absolute difference strictly above 3 dB before rounding. The GHOST option is the tab's **Solve the round body with GHOST**. The external coupled candidates solve for the junction current together with the body response. They use the [saved 5 GHz fields](../../PO_REVIEW_9/assess.py) from the preceding reviews. The present work changes the reference tests only.

|Drawing|PO and tab option triangles|Reduced band triangles|Denser band triangles|Reduced / denser end intervals|Mode limits|
|---|---:|---:|---:|---:|---:|
|A|14,752|3,136|4,896|367 / 550|±16 / ±24|
|B|15,072|3,360|5,168|367 / 550|±16 / ±24|

## Separating integration from spacing

The preceding [A](../../PO_REVIEW_9/R1/refined/README.md) and [B](../../PO_REVIEW_9/R4/refined/README.md) fine checks varied several settings together. New runs G20 and H24 complete a two-by-two comparison at 96 angular cells and with the same near-axis grading. Base Gauss orders for far, near and singular terms are 2, 4 and 6. High orders are 3, 5 and 8. Incident and receiving integrations retain order 4. The meridian and fin resolutions change together in the spacing comparisons.

|Grid|Root intervals|Meridian × angular|Integration|A panels|B panels|
|---|---:|---:|---|---:|---:|
|C|20|330 × 96|Base, ungraded|33,360|33,696|
|G20, new|20|330 × 96|Base, graded|33,360|33,696|
|Q20|20|330 × 96|High, graded|33,360|33,696|
|Z20|20|330 × 192|Base, graded|65,120|65,472|
|D, nominal|24|395 × 96|Base, graded|40,320|40,920|
|H24, new|24|395 × 96|High, graded|40,320|40,920|

Use the six-grid range of at most 0.5 dB as the main screen. In the CSV files `r9_fine` keeps the previous C, D, Q20 and Z20 set, `fixed96` uses only G20, Q20, D and H24, `graded` adds Z20 to that group, and `extended` takes all six levels. The graded subset is a secondary diagnostic selected after finding the contribution of C to one spread. The stricter `all_ten` also includes all four earlier 15-interval grids, the base mesh, higher angular resolution, higher integration order and polar grading. Pass counts in each group use its own controls. No candidate enters a screen. Because the six-grid test keeps the previous four controls, it cannot reduce their spread or turn a previously excluded sample into a pass.

[Graded grids A](resolution_full_5.png) · [Angular and grading checks A](angle_full_5.png) · [Graded grids B](resolution_swept_5.png) · [Angular and grading checks B](angle_swept_5.png)

### What drove A’s 0.580 dB spread

At 65°/−60° VV, the two extrema in the earlier comparison were C at −38.844 dBsm and Z20 at −39.424. They differ in both integration and angular spacing. G20 at −39.310 separates those effects on one path.

- C → G20 holds every panel fixed. Grading changes the return by −0.466 dB.
- G20 → Z20 holds integration settings and meridian stations fixed. Doubling angular resolution, including the fin thickness mesh, changes it by another −0.115 dB.

The unrounded changes add to −0.580 dB. The [local integration audit](../../PO_REVIEW_9/R1/AUDIT.md) found a strong improvement on slender near-axis panels with grading. It does not establish a vehicle-wide error bound. Keeping all six controls leaves this look outside the 0.5 dB screen. The five graded controls span 0.427 dB and give a 3.508–3.935 dB miss on the reduced mesh. Those five include Z20. Among all six, the denser coupled grid is never more than 2.574 dB off at this look.

The four graded 96-cell solutions qualify every A sample. That narrower test can miss angular sensitivity. At 5°/+60° HH, doubling angular resolution changes the level by −0.902 dB. The four 96-cell solutions span only 0.479 dB there. Including all ten whole-surface controls gives A a maximum 2.936 dB spread.

## What the field comparison measures

Let F be the field of the complete vehicle, S the field of the same filled hull before adding fins, and N = F − S. The net change N includes the interaction between hull and fins. It cannot be interpreted as a scattering calculation of isolated fins. The diagnostic ratio (|S| + |N|) / |F| is one for fully aligned fields and grows when they cancel. The recorded phase is the argument of S / N. The effective rank in `levels.csv` counts each group of four symmetry copies once.

Each row of [controls.csv.gz](controls.csv.gz) changes a single numerical setting. The phase is the principal argument of the second field divided by the first. Complex field movements are given in millimeters. To show how the two parts contribute to a level change, I replaced the complex S and N first in one order and then in the other. The mean dB change due to each part is reported separately, along with the difference between the two orders for S. The two mean changes sum to the original dB shift. This diagnostic leaves the reference and candidate levels unchanged.

### Why the weak VV levels deserve separate checks

At 5 GHz the two weak VV samples flagged in Round 9 have the highest D cancellation ratio among all 108 distinct looks on their respective drawings. The effect repeats every 90°. The 30° HH comparison has much smaller ratios of 1.85 on A and 1.49 on B.

|Azimuth / elevation VV|D bare S, dBsm|D net N, dBsm|Phase, degrees|Ratio|Bare effect / net effect for D → H24, dB|
|---|---:|---:|---:|---:|---:|
|A, 65° / −60°|−25.555|−24.849|169.42|9.933|−0.098 / +0.216|
|B, 60° / −60°|−25.555|−24.104|169.75|8.199|−0.049 / +0.105|

In both cases the bare and net changes oppose each other. Changing integration on the bare contribution alone would predict the wrong sign for the total level shift. The two replacement orders differ by less than 0.002 dB here. These are diagnostics selected after observing the weak levels. They do not validate a prediction rule.

![Weak VV levels and the HH ordering in the first symmetry sector](focus.png)

## Individual 5 GHz results

|Drawing, azimuth / elevation, pol|D dBsm|Depth dB|H24 dBsm (Δ to D)|Reduced dBsm (Δ to D)|Denser dBsm (Δ to D)|
|---|---:|---:|---:|---:|---:|
|A, 65° / −60° VV|−39.115|21.456|−38.997 (+0.119)|−42.932 (−3.817)|−41.418 (−2.302)|
|B, 60° / −60° VV|−37.053|21.755|−36.998 (+0.055)|−39.890 (−2.837)|−38.871 (−1.818)|
|A, 30° / −60° HH|−28.414|3.292|−28.403 (+0.012)|−28.211 (+0.203)|−28.266 (+0.148)|
|B, 30° / −60° HH|−28.157|11.083|−28.129 (+0.028)|−28.368 (−0.211)|−28.495 (−0.338)|

At the two weak VV looks, using H24 instead of D leaves the reduced estimates 3.935 and 2.892 dB low, the denser ones 2.421 and 1.873 dB low. Higher integration on the same mesh cannot explain the full gap. At 30°/−60° HH, H24 gives B minus A of +0.273 dB and D gives +0.257 dB. The two coupled grids give −0.157 and −0.229 dB, respectively. Both rank B lower while predicting the individual levels to within 0.37 dB of H24.

[PO and tab option A](tab_full_5.png) · [PO and tab option B](tab_swept_5.png) · [Coupled A](coupling_full_5.png) · [Coupled B](coupling_swept_5.png)

## Coverage, ranking and cost

For B, the 60°/−60° VV return spans 0.2385 dB across all six controls. Reduced is 2.837–3.075 dB below them, so the 3 dB verdict depends on which control is chosen. The denser solution is within 2.057 dB of all six there. At 30°/−60° HH, A and B span 0.083 and 0.117 dB. All 36 cross-design combinations of these six levels give increases, +0.245 to +0.445 dB. Where both levels pass the six-grid screen and all six matched changes have one sign, PO, the option and either coupled solver rank 296, 304 and 404 of 408 single looks correctly. These counts include symmetry copies. One repeated HH error explains all four coupled reversals.

|Reference settings|Qualified A / 432|Qualified B / 432|Reduced misses against D, both designs|Denser misses against D|
|---|---:|---:|---:|---:|
|Round 9 fine controls|420|420|0|0|
|Four matched 96-cell grids|432|424|4|0|
|Five graded grids|424|424|4|0|
|All six fine grids|420|420|0|0|
|All ten grids including coarse controls|240|284|0|0|

The six fine grids retain the original 840 eligible samples and exclude 24. The denser grid is within 3 dB of every fine control even on all 24 excluded samples. Its maximum over all six controls and 864 samples is 2.880 dB on B at 25°/−60° HH. The reduced result on A exceeds 3 dB on all six controls for one excluded direction, counted four times. At 0.5 dB against D among the 840 eligible samples, reduced missed 128 and denser missed 80.

|Depth below peak|Eligible|PO over 3 dB|Option over 3 dB|Reduced|Denser|
|---|---:|---:|---:|---:|---:|
|0 to under 10 dB|676|288|172|0|0|
|10 to under 20 dB|144|84|92|0|0|
|20 to under 30 dB|20|20|20|0|0|

PO missed 212 of 424 VV and 180 of 416 HH. The option missed 140 VV and 144 HH. Against D, each coupled grid gained 392 passes and lost none relative to PO on the six-grid screen, while the absolute difference grew on 36 reduced and 28 denser samples. No additional 3 dB pass came from modifying a candidate here. These runs test numerical sensitivity.

|New solve|Panels / current unknowns|CPU s|Elapsed s|Peak MiB|
|---|---:|---:|---:|---:|
|A G20|33,360 / 66,624|47.15|48.31|2,139|
|A H24|40,320 / 80,544|173.22|200.02|3,290|
|B G20|33,696 / 67,296|54.82|55.97|2,338|
|B H24|40,920 / 81,744|204.57|227.72|3,724|

The four checks took 479.76 CPU seconds total with one worker per solve under shared load. The largest reported relative residual was below 4.5 × 10⁻¹⁴. Candidate timings are in the original [A](../../PO_REVIEW_9/R1/timing.csv) and [B](../../PO_REVIEW_9/R4/timing.csv) records. Raising order on D moved levels by at most 0.1545 dB on A and 0.1615 dB on B. On B at 60°/+60° HH the matched spacing change alone reached 0.621 dB at base order and 0.722 dB at higher order. This is a remaining mesh sensitivity even with the same integration scheme.
