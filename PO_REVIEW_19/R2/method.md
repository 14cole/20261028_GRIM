# Independent reference procedure

[Reference generator](reference19.py) · [Dimension checks](geometry19.py) · [Compact QR](compact19.py) · [Archive checks](audit19.py) · [Levels](compare19.py) · [Design changes](pairs19.py) · [Figures](figures19.py)

Codex built the whole-conductor quadrilateral electric field calculation outside GRIM, using the [connected solution](../../PO_REVIEW_15/R2) and [Round 18 reference conventions](../../PO_REVIEW_18/R2). It does not read the coupled triangle solver’s fields, currents, matrices or numerical predictions. Both approaches assume a perfect electric conductor in free space. Independence of the discretizations does not remove shared model errors.

## Geometry

The aft disk is centered at the origin. Axial distance z increases toward the nose. Use a 66 inch long, 8 inch diameter closed body with a 10 inch linear aft taper, 40 inch cylinder and 16 inch tangent ogive. Let R = 101.6 mm. The radius is R(2 + z/254)/3 on 0–254 mm, R through 1,270 mm, then R − 863.6 + √(863.6² − (z − 1,270)²) through 1,676.4 mm. Four fin roots extend from z = 50.8 to 203.2 mm and occupy 3.75° centered at azimuth 12° and its quarter turns.

Each fin’s tip lies at the mid-root radius projected onto the fin’s central radial axis, plus the nominal span. Positive tangential displacement points toward increasing azimuth. The two tip faces are separated tangentially by 4.8 mm. Straight span lines join matching chord stations on the root and tip. The four drawings differ in one dimension at a time relative to D.

|Drawing|Span, mm|Tip aft z, mm|Tip forward z, mm|Tangential offset, mm|Change from D|
|---|---:|---:|---:|---:|---|
|D|80.4333|21.1667|101.6000|2.1167|Baseline|
|S|82.5500|21.1667|101.6000|2.1167|+2.1167 mm span|
|O|80.4333|21.1667|101.6000|3.1750|+1.0583 mm offset|
|K|80.4333|21.1667|103.7167|2.1167|+2.1167 mm tip chord at its forward end|

The code uses unrounded dimensions. The physical check rebuilds the meridian, all panel vertices of one representative fin and six fin sites in millimeters independently of the mesh generator. The other three fins are exact rotations. Verify every edge by matching its two physical endpoints, including the wall where the four root holes were cut. All noncollapsed edges have two incidences with opposite signs and every closed surface passes the Euler check. Check every site for odd ray crossings and positive distance to the closed mesh after allowing for warping of the bilinear panels. See [geometry](geometry.csv) and [site clearance](sites.csv).

## Two grids

|Grid|Circumferential × meridian|Fin chord × span × thickness|Physical quadrilaterals|Physical fluxes|Root edges|
|---|---:|---:|---:|---:|---:|
|a|96 × 305|20 × 8 × 1|30,624|61,152|168|
|b|96 × 425|24 × 16 × 1|44,000|87,904|200|

Both retain all 96 angular orders and the complete body, including both ends. They share angular and thickness resolution. Grid b is the primary comparison. Each fin-root edge carries the same flux on the fin and the adjoining body panel. The structured elimination uses a regular filled wall with auxiliary fluxes forced to zero inside each root footprint. Symmetry separates the arm equations into four rotation sectors. A common set of **40** signed root flux sums permits a comparison across chord counts. Each long root side contributes four equal axial intervals, with one additional sum at each short side, repeated on four fins. The bins preserve total signed flux. Cancellation inside a bin can hide changes on finer scales.

Use integration orders 2, 4 and 6 for separated, near and singular panel interactions. For the interior fin-site field on the nearby arm use order 28 and compare against the dyadic expression at order 36. The physical body check uses the two equivalent forms at orders 5 and 7 on seven sites. The full wall–arm coupling block is assembled before compression. Audit each compressed block with ten fresh random columns. Factor positive angular orders once and use ordinary transpose for the opposite sign. Check reciprocity before solving the reduced systems. Check it again after back substitution against a second expression for each complex return.

The implementation stores the wall and cross blocks in memory and discards a cross block after it has contributed to the reduced problem. Retain the required back-substitution data until the arm currents are known. This changes storage, and leaves the [equations](../../PO_REVIEW_15/R2/connected.py) unchanged. In the smaller mesh, back-substitution data can exceed the original cross-block size. The archive key `disk` denotes the nominal matrix byte count inherited from that routine. `matrix_RAM` is true on both grids. Peak RSS includes these buffers. Each case runs in a fresh single-threaded process. Assembly plus solve times exclude compilation, archive serialization, figures and postprocessing.

## Ordinary and fitted solutions

The ordinary solution tests the electric field on the entire surface. The W1 solution minimizes the sum of squared scaled surface residuals and squared total electric field at 192 body locations. Divide each surface residual by its positive physical edge-test length in meters. No taper, seam or end equation is held exact in W1. The fit uses observations and their adjoint responses, reusing the surface factors. Keep the ordinary solution, full weights 0.1, 1 and 10 and half-site weight 1, in that order. W1 is the full-density weight-one comparison. These are separate numerical controls on each grid.

Scale the [earlier interior body stations](../../PO_REVIEW_15/R2/interior.py) by the length ratio 66/96 along z, then use the same radial fractions on the new hull. Each quarter turn includes 24 sites with partners rotated by 15° and 31 additional body sites. All fits exclude those 31 sites and six fin sites at 3/8 and 6/8 span, each sampled at one quarter, one half and three quarters of the local chord. The held groups thus cover 124 physical body and 24 fin sites. RMS values average the squared complex Cartesian component magnitudes over each group and its rotations before taking the square root. Incident field amplitude is one.

The compact test shortens the body to its 254 mm aft section and closes both ends. It keeps the D fin geometry at two cells each in chord and span, using 624 quadrilaterals and 1,152 physical fluxes at 5 GHz. Match its vertices separately, assemble the physical surface equations and compare the tall fits with direct QR for all five settings. This tests the structured elimination and observation algebra without validating full-size physical accuracy. [Compact results](compact.csv)

## Levels and grids

Compute 108 incident columns for 0°–85° by 5°, three elevations −60°, 0° and +60° from the waterline and VV and HH. Azimuth increases from +x toward +y. Quarter turns give 432 samples at 0°–355°. For complex amplitude E in meters the level is 10 log₁₀(4π |E|²) dBsm. Keep all weak levels. In [levels.csv.gz](levels.csv.gz) the signed difference subtracts the first level from the second. Depth uses the first peak on that elevation and polarization cut. Bins include their lower endpoint. Count absolute changes strictly over 0.5 and 3 dB.

* `grid` compares the same prescription on grids a and b, computing b minus a. A gain means an ordinary grid step exceeding a threshold is brought inside it by fitting both meshes. A loss is the reverse. The counts describe repeatability across grids.
* `fit_a` and `fit_b` subtract ordinary from fitted at a single grid. Their baseline step is zero. `ordinary_to_fit` subtracts ordinary a from W1 b to show the effect of changing both.
* `bare` uses the filled hull alone. `increment` is connected minus bare as a **complex** field before conversion to dBsm. Interior and root columns refer to the corresponding whole connected solution even for these component comparisons.
* [range.csv.gz](range.csv.gz) includes levels under every prescription on both grids. The four-control range spans ordinary and W1 on both grids. The ten-control range also includes all other fits. Depth here uses ordinary b.

Each archive contains complex co-polar returns in `amp` with axes prescription, azimuth, elevation and polarization. `roots` retains every signed junction flux. `left_E` contains the ordinary and W1 interior fields at all sites, with four physical copies, 255 Cartesian components and 108 independent illuminations per prescription. Recompute whole-group and subset RMS values directly from those fields and verify the zero-current constraints, dimensions, sector ranks, objective inequalities and residuals on replay.

## Design eligibility

In [paired.csv.gz](paired.csv.gz), X is S, O or K as specified by `case`. The signed change is X minus D at 5 GHz. Depth is below the X peak on ordinary grid b. Each matched control discrepancy subtracts the ordinary b change. A real change larger than 3 dB is distinct from a discrepancy larger than 3 dB. Counts use the [Round 18 rules](../../PO_REVIEW_18/R2/method.md) and no coupled trial values.

* `eligible` requires the two ordinary grid levels to differ by at most 0.5 dB on each drawing. Both ordinary design changes must exceed 0.5 dB in magnitude with the same sign. `fit_eligible` repeats this for W1.
* `four_eligible` requires both tests and the same physical direction of change across all four matched controls. `four_stable` also requires each drawing’s four levels to span at most 0.5 dB.
* `cross` requires ordinary eligibility and the same sign beyond ±0.5 dB for every crossed ordinary pairing. On both drawings it also requires the ordinary total, bare and incremental amplitudes to agree between grids within 0.5 dB in level and 1 − 10^(−0.5/20) in relative complex magnitude of the difference, using the coarse field as denominator.
* `four_cross` requires cross and four_eligible plus consistent signs beyond ±0.5 dB for all 16 independent control pairings. All 16 changes are evaluated directly and checked against the extrema computed independently on each drawing. The 16 pairings share numerical inputs and measure sensitivity to the selected approximation.
