# R5 · Interior constraints on two fin designs and two span meshes

**The body fit reduces the median change in root currents across span grids from 8.43% to 3.85% on A and from 17.25% to 3.69% on B, with no 3 dB level gains on the span test.**

[Drawing A, 16](A_F871.png) · [A, 24](A_S24.png) · [Drawing B, 16](B_F871.png) · [B, 24](B_S24.png) · [A span step](A_span.png) · [B span step](B_span.png) · [A integration order](order.png) · [Design change](change.png)

Run `bash PO_REVIEW_15/R5/run.sh` on the review branch. This uses the saved R2 center case for one comparison. Check the archived data with `python -B PO_REVIEW_15/R5/check.py`. Codex built all whole-surface solvers, controls and trials outside GRIM. This tests numerical stability with no measurements or absolute uncertainty bound. Nothing in GRIM changed.

## Transfer test

Keep the body, excitation, weight and sampling rule from [R2](../R2). For the full [geometry, algebra and interior checks](../R2/method.md) see that report. Both 96 × 8 inch PEC vehicles have the same ogive and aft taper with four swept fins and 264 physical root fluxes. A uses a 76.2 mm span at 12°. B has 93.13 mm span, a different chord, tangential offset and a thinner tip at 19°. The angular **sampling sites in the body** remain in the same laboratory frame. The fin sites track each drawing. B tests transfer of the rule fixed on A. The drawings themselves appeared in earlier rounds.

Use Q246, the earlier comparison order, at 10 GHz on each drawing. Keep 871 meridian intervals and 96 angular sectors. Use 32 chord cells, one thickness cell and either 16 (F871, 87,840 panels, 175,584 fluxes) or 24 (S24, 89,952 panels, 179,808 fluxes) span cells. Azimuth runs from +x toward +y from 0° to 355° by 5°. The nose points along +z. Elevations are −60°, 0° and +60° measured from the waterline. Each field has 432 VV and HH samples, 108 distinct under quarter turns.

The primary prescription fits all three electric components at 192 sites in the body with weight 1. For each incident column, use 124 different body sites and 24 sites inside the fins to score the residual. Keep weights 0.1 and 10 and the 96-site fit as controls. Two further trials add 12 sites in the fins to the primary fit. The inner trial uses 3/8 span and leaves 3/4 span unused. The outer trial exchanges them. Both use 1/4, 1/2 and 3/4 chord, three components per point and the same unit weight. In those two trials only the unused group supplies a held fin check. The fin residual and count of increases use that same group on the plain mesh for comparison. The separate fin table includes both groups so fitted and unused values can be inspected side by side.

## External field

|Comparison, 432 samples each|Plain over 0.5 dB|Weight 1 over 0.5 dB|Plain maximum dB|Weight 1 maximum dB|
|---|---:|---:|---:|---:|
|A, 24 minus 16 span cells|16|4|0.709|0.534|
|B, 24 minus 16 span cells|36|24|1.110|1.008|
|A, Q346 minus Q246 on 16 cells|40|24|2.807|1.030|

Both grids in each row use the same fit. No sample moves over 3 dB in any of the rows, with or without fitting. At 80°/+60° HH on B the plain levels on 16 and 24 cells are −37.615 and −38.726 dBsm (−1.110 dB), starting 12.840 dB below the cut peak. The fitted levels are −38.838 and −39.847 dBsm (−1.008 dB), starting 14.600 dB down. All 24 remaining B span steps over 0.5 dB are at least 10 dB below peak, including eight over 20 dB down.

Changing the method also shifts the solution. Holding the 24-cell plain comparator fixed, the number of 16-cell discrepancies over 0.5 dB increases from 16 to 68 on A and 36 to 60 on B. The fitted result has better agreement with its own span refinement. Neither comparison establishes absolute accuracy.

## Residuals and junction

The 264 junction fluxes have the same endpoints and orientations on the two grids. Check the geometry in stored order because local edge numbers change. For each look divide the Euclidean norm of the change in the complex flux vector by the norm on the 16-cell mesh.

|Drawing|Median, plain → fitted|Worst, plain → fitted|Over 10%, plain → fitted|Over 10% despite ≤0.5 dB level step, plain → fitted|
|---|---:|---:|---:|---:|
|A|8.43% → 3.85%|14.03% → 6.08%|144 → 0|132 → 0|
|B|17.25% → 3.69%|55.51% → 7.05%|372 → 0|344 → 0|

The root difference decreases at every look on both drawings. The mean electric residual on unused body sites falls from 0.0589–0.0721 to 0.0072–0.0083 across the four runs. Inside the fins it falls from 0.0888–0.1390 to 0.0142–0.0349. No individual look worsens on either group. As in R2 this relaxes the physical surface equations. [Root vectors by look](junction.csv.gz) · [Full counts](junction.csv) · [By region](junction_region.csv)

Adding fin sites has mixed effects. Fitting the inner span on A with 16 cells increases mean unused outer residual from 0.02858 to 0.03043 and worsens 260/432 looks. On B with 24 cells it decreases the same residual from 0.02088 to 0.01798, worsening eight looks. Exchanging the two groups on that B mesh reduces the unused mean from 0.01642 to 0.01422 but worsens 48 looks. Across all eight comparisons the largest additional exterior shift is 0.275 dB and there are no additional 3 dB passes. Keep the fin samples for independent checks. [Unused group by look](opposite.csv.gz) · [By grid](opposite.csv) · [By depth](opposite_depth.csv)

## Design ranking

Use the signed difference B minus A in dB. Repeat the [Round 13 selection](../../PO_REVIEW_13/R8) independently for each prescription. Both A and B must change by at most 0.5 dB across the span meshes. The paired changes must have the same sign and both magnitudes must exceed 0.5 dB. The earlier plain set has 188 oblique and 72 broadside samples. Keeping the plain set fixed checks lost decisions. Taking the intersection with a new selection tests whether both versions still give a clear answer.

Fitting the body retains 176 of the original 188 oblique samples and adds 44, for 220. All 188 original signs survive on both grids, including the 12 that drop out. The largest shift in B minus A on those 188 is 1.449 dB. Of all 288 oblique samples, eight signs reverse on 16 cells and eight on 24, with four reversals common to both. No broadside signs reverse. All 72 prior broadside samples still qualify.

Re-score the earlier predictions on the original 188 oblique samples, keeping the predictions fixed. Each cell in the middle columns counts errors in the size of B minus A over 3 dB. The last column counts samples where the 3 dB verdict depends on which of the four controls is chosen (two span counts, plain and fitted).

|Prediction|Correct sign, both versions|Plain 16|Fitted 16|Changed to pass / changed to miss|Sensitive across four|
|---|---:|---:|---:|---:|---:|
|PO|124|116|116|4 / 4|16|
|GHOST option|128|116|120|4 / 8|12|
|Coupled T|160|84|76|8 / 0|8|
|Coupled F|148|128|124|4 / 0|8|

For example, the unchanged PO count conceals four gains and four losses. Use the span and interior checks together before interpreting a close comparison. [Archived predictions and signed errors](classification.csv.gz) · [Scores](scores.csv) · [Depth](score_depth.csv)

## Cost and limitations

|Run|Earlier plain CPU s|Trial CPU s|Extra CPU s|Trial elapsed s|Plain → trial peak MiB|Scratch GB|
|---|---:|---:|---:|---:|---:|---:|
|A, 16|218.48|315.81|97.33|320.05|1,225 → 1,973|8.28|
|B, 16|204.42|305.91|101.48|308.49|1,267 → 1,953|8.28|
|A, 24|273.36|409.35|135.99|429.47|1,870 → 2,765|11.11|
|B, 24|292.52|413.58|121.06|420.44|1,899 → 2,802|11.11|

The earlier runs used the same quadrature and grids on a shared host. These CPU differences compare complete experiment costs including all seven prescriptions, probes and checks. Load and file cache differed. R2 has a same-assembly timing control. The plain fields here reproduce the four earlier complex returns within 1.32 × 10⁻¹⁴ m and their root currents within 1.05 × 10⁻¹³ relative. This is evidence of improved numerical consistency of the external electric equation, with no identified application bug.

## Files

[Levels and signed differences](levels.csv.gz) · [Summary](summary.csv) · [By cut](cuts.csv) · [By depth](depth.csv) · [Per-look residuals](tests.csv.gz) · [Means](residuals.csv) · [Separate fin groups](fins.csv) · [Design changes](changes.csv.gz) · [Decision counts](design.csv) · [Change depth](change_depth.csv) · [Resource and replay checks](timing.csv)

For each drawing the F871 and S24 rows subtract the plain field on that mesh. The span rows subtract 16 from 24 cells at matched settings. The fixed rows subtract the historical plain 24-cell control from the 16-cell trial. The order rows subtract Q246 from Q346 on A with matched body settings and 16 cells. Gains and losses use the corresponding plain comparison. Counts include weak looks. A miss is an absolute difference strictly over 3 dB before rounding. Depth is below the comparator peak for that elevation and polarization in 10 dB bins. Design counts by depth use plain B on 16 cells. The nominal historical control range uses [eight solutions on A](../../PO_REVIEW_13/R4) and [two on B](../../PO_REVIEW_13/R5). These numerical ranges do not include uncertainty from changing the integral equation.
