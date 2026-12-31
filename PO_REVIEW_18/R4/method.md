# Coupled trial with soft interior equations

[Plan fixed before fitting](../protocol.md) · [Four-sector probe checks](../R1) · [Compact direct comparison](../R3) · [Projected solve](coupled.py) · [Residual solver](../R3/reduced.py) · [Measurements from saved arrays](metrics18.py)

## Vehicles and reference

The original aft taper has a flat closure of radius 2R/3 at z = 0 and reaches R = 101.6 mm at z = 254 mm. The 96 × 8 inch closed PEC ogive points toward +z. All four swept fins have roots 3.75° wide, axially from 50.8 to 203.2 mm. Centers are at 12°, 102°, 192° and 282°. The tip center radius follows the mid-root radius projected on the central ray, plus the nominal span. Tangential displacement is positive toward increasing azimuth.

|Drawing|Nominal span, mm|Tip z limits, mm|Tangential displacement, mm|Tip thickness, mm|
|---|---:|---:|---:|---:|
|A|76.200|16.933–93.133|0|5.0|
|C|84.667|25.400–127.000|−4.233|4.5|

Use 9.9999, 10 and 10.0001 GHz. The upper point tests stability one step above the requested band. Azimuth runs from +x toward +y, 0° through 355° by 5°. Elevation is −60°, 0° and +60° from the waterline. VV and HH give 432 samples per frequency including weak returns. The 108 distinct combinations are solved once and scalar results repeated at quarter turns. Depth is measured from the peak on the same elevation and polarization cut. A regional split uses 0° as broadside and ±60° as oblique.

Codex built these external two-way coupled trials and the separate whole-vehicle quadrilateral controls outside GRIM. The coupled trial permits fin currents to drive the two round ends and return. The tab's GHOST option replaces a bare-body contribution while keeping the PO fin increment. No tab outputs enter the fit.

The independent ordinary Q246 reference uses 96 circumferential cells, 871 meridian intervals and 32 chord, 16 span and one thickness cell on the fins, 87,840 quadrilaterals and 175,584 unknowns. See [the A reference](../../PO_REVIEW_17/R3) and the separate C data in R2. Its alternative fit applies the weight-one interior term to the complete set of physical surface equations. Compare to both. Their agreement cannot establish absolute accuracy. The five-prescription range uses the same mesh, with ordinary and four different fits. A 24-span-cell check at the center is separate.

## Surface and interior operators

The triangular band from z = 38.1 to 215.9 mm has 4,176 wall and 8,928 fin triangles. Each fin uses 18 chord, 12 span and three thickness cells with four triangles per patch. All 168 shared junction fluxes remain free. Use the [Round 17 higher rule](../../PO_REVIEW_17/R6/method.md) of 12, 36 and 256 integration points. Both round ends have 733 meridian intervals together and harmonics from −40 through +40. Eliminate their equations, including the seam constraints, **before** fitting. The hard equations retain the same finite approximation and end coupling for every fit.

Apply the [four unitary rotation sectors](../../PO_REVIEW_16/R1/method.md) to the 19,752 unrestricted band fluxes. T8 and T8c constrain different groups on the same fixed triangles. T8 splits near the root and tip first. T8c splits near the middle first. Each has 11,040 unknowns. T12 uses the full original diagonal basis. L12 frees one circulation per patch. Both have 13,056 unknowns. G12 uses two charge slopes and has 15,288. No reference values select the current basis.

Let Z and D be the band matrix and incident drives after eliminating the round ends in one sector, and Q the map from its free coordinates to its 4,938 fine entries. Set A = QᴴZQ and d = QᴴD. At a representative group of interior sites the physical total field is b + Cx, where b is the incident field plus the fixed end response, C = HQ and x is the free current. H includes the band, both end responses to the band and the seam contribution. The observation operator is checked at every signed harmonic against a separate forward substitution. For A the ordinary invariant result is also compared with the [earlier physical fields](../../PO_REVIEW_17/R4).

At each triangle the integrated RWG test for a unit signed flux through edge j is one half the signed vector from its opposite corner to the centroid. Form the integrated test vector on each triangle for each projected column, including all local cancellations. Sum its Euclidean magnitudes over supporting triangles and divide by two to remove the four copies at half amplitude. This gives a positive scale L in meters even for loop columns. Check equality among the sectors. This particular row scaling weights the triangular band only. No independent residual variable is assigned to a round-end equation.

## Least squares without normal equations

For physical weight w minimize

    ‖L⁻¹(Ax − d)‖² + 4w² ‖Cx + b‖².

L denotes the diagonal of lengths. The factor four follows from Parseval over four copies when the observation rows represent just the first copy and the surface transform is unitary. The 48 body sites per quarter turn consist of 24 primary sites and their partners rotated 15°. The primary fit uses all 192 and w = 1. The sensitivity tests use w = 0.1, w = 10, or the first 24 sites only at w = 1. A separate **near** trial at w = 1 adds three points on each fin at 3/8 of the span. All points reserved for testing have zero weight.

For the ordinary solution u = A⁻¹d, write e = Cu + b and F = CA⁻¹L. Compute F with a transpose solve. For its thin SVD F = UΣVᴴ the optimal scaled surface residual is

    r = −V diag(4w² σ / (1 + 4w² σ²)) Uᴴe.

Use the original LU factors to solve Ax = d + Lr. Re-solving avoids subtracting large currents directly. Recompute both residuals and the first-order stationarity error in Frobenius norm across the 108 incident columns. Check the objective separately for each column. Require the fit objective to stay no larger than the value at the ordinary solution to numerical tolerance. At the center, directly solve the tall system [L⁻¹A, 2wC] stacked vertically with right hand side [L⁻¹d, −2wb], using column-pivoted QR. Compare currents, root vectors and the outgoing field on T8 in sector zero and G12 in sector one.

Recover the monostatic return as the fixed round contribution minus the sum of D from the **opposite** sector contracted by ordinary transpose with Qx, divided by 4π. Check the contraction using fine and projected drives. Levels are 10 log₁₀(4π |E|²) dBsm, E in meters. No fit targets a measured or computed exterior field.

## Evaluation and cost

* Use one quarter of the sites for storing the mode contributions and include all four copies in the RMS by summing the four sector energies. The archived energies average the three Cartesian component squares per site. The component RMS is relative to incident amplitude one. The 31 held body and six held fin sites per quarter turn give 124 and 24 physical checks. For **near**, count only the independent three tipward sites per quarter turn (12 total), at 6/8 of the span. Do not treat its inboard or combined fin RMS as an independent check.
* Error is coupled minus ordinary Q246. Also give differences to the independent fitted control. A miss means magnitude strictly above 3 dB. Gains and losses count changes from the same basis without the fit, using the same control. Ten-decibel depth bins include their lower endpoint. Trial shifts use the ordinary trial as the subtracted level. Keep the depth from the ordinary reference in the level and gain tables.
* A joint improvement requires smaller absolute level error and lower held component RMS in both the body and the fins on the same look. A joint gain further specifies a 3 dB crossing. For the extra fin-site experiment use tipward comparisons in R6. Common root comparisons use 18 bins along each long side plus both short ends per fin, [152 oriented complex values](../../PO_REVIEW_16/R1/method.md). The relative norm divides by the comparator norm. No phase or amplitude fitting is used.
* One-thread CPU and elapsed seconds exclude plotting and compilation of the original kernels. Assembly includes the probes. Count each build and sweep once per drawing and frequency. The per-space setup includes matrix projection and factorization. W1 includes the shared residual SVD and all three scalar weight filters. The weak and strong times then cover their additional solves and checks. The half and near runs each rebuild the response SVD. The independent QR timings sit inside the sweep totals and outside per-variant increments. Peak process memory is cumulative and includes mappings. No matched assembly without probes was timed in this round.

### Reference sensitivity at the center

The extra center comparison uses the [A span refinement](../../PO_REVIEW_15/R5) or the C span refinement in R2, 89,952 panels and 179,808 unknowns. Each row of `center_refinement.csv.gz` compares the same solution with the ordinary and fitted references at 16 and 24 span cells. Each control gets its own depth. The bin uses ordinary Q16. A split means at least one pass and one miss across those four references. The four-way range tests span and formulation together. The separate five-way range in `levels.csv.gz` tests only formulation at 16 cells. Neither range is a confidence interval.

### Additional checks on the complex changes

[sector18.py](sector18.py) checks that the 79 body locations per quarter turn have positive radial margins on the nominal meridian. All six fin sites per quarter turn have radii greater than the full hull radius. From each site, two rays of strictly increasing radius must cross an odd number of actual band triangles, away from their edges. Check the minimum distance to any band triangle using both orthogonal projection and edge distances. These tests complement the independent quadrilateral checks in R2.

To identify which sector contributes to the exterior change from the ordinary solution to W1, let d be the complex change vector over all 108 incident columns and dⱼ its jth sector contribution. The signed projection in [sectors.csv](sectors.csv) is Re(dᴴ dⱼ) / ‖d‖². The sum is one. An opposing component can have a negative projection. The other columns report ‖dⱼ‖ / ‖d‖ and ‖d − dⱼ‖ / ‖d‖. This diagnostic decomposes the existing fields without changing any currents. For interior RMS values the sector energies add directly by Parseval.
