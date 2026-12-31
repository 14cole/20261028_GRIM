# Frequency and sector tests on tapered drawing A

## Which solution changes?

Use the original drawing A, with an aft radius of 2R/3. This is the [Round 16 geometry](../../PO_REVIEW_16/R1/method.md) with the large T8 integration change. The half-taper vehicle in R1 has an aft radius of 5R/6. Keep the 96 × 8 inch PEC body, its four 76.2 mm span fins, the 13,104 band triangles, all 168 root fluxes, the 733 meridian intervals and the ±40 round modes fixed. At 9.9999, 10 and 10.0001 GHz recompute the triangle interactions, drives, round operators and both coupling directions with the actual wave number. The upper point is a diagnostic one step above the requested band.

[The first stage](band.py) saves physical interactions in one set of fourfold orbits. It checks the geometry and 12, 36 and 256 point quadrature rules against [the earlier higher-order calculation](../../PO_REVIEW_16/R2). [The second stage](shell.py) verifies the stored signed permutation, triangles, edges and wave number before combining each sector with the two round ends. It uses smaller overlapping windows for Green function coefficients to control memory. A separate test compares all lookup orders with a full table. It also saves the interior observation operators used by R4. The probes do not modify the field equations. The [projected solutions](current17.py) use these spaces on identical physical triangles.

|Space|Span groups in cells|Interior current coordinates on a fin patch|
|---|---|---|
|T8|1 1 2 2 2 2 1 1|Original diagonal|
|T8c|2 2 1 1 1 1 2 2|Original diagonal|
|T12|12 separate cells|Original diagonal|
|L12|12 separate cells|Free circulation|
|G12|12 separate cells|Two charge slopes|

T8 and T8c have the same number of unknowns. They tie different neighboring currents together. All five solutions retain the same physical junction. Solve four sectors for each space. Check the reduced residual and retest it against the fine equations. Reconstruct all complex fields from the individual sector terms and the fixed round response. Compute the invariant root part by directly averaging the root fluxes at the four rotated midpoints, then compare to the saved sector-zero solution. Independently replay the center against [Round 16](../../PO_REVIEW_16/R6), including the phase and every junction flux.

## Independent frequency controls

Codex built both external solvers outside GRIM. [R3](../R3) solves the entire conductor on 87,840 quadrilaterals with 175,584 unknowns, including 264 root fluxes. Compare to ordinary Q246 on that grid and separately to its unit-weight body fit. The fit uses 192 interior sites. Their same-frequency difference and the [center controls](../R3/method.md) measure sensitivity. No absolute bound on the reference is available. Neither set of controls supplies any fitted currents to the coupled solver.

Use 0° through 355° by 5° from +x toward +y, with −60°, 0° and +60° elevations from the waterline, VV and HH. All 432 samples are kept, 108 distinct by fourfold symmetry. Levels are 10 log₁₀(4π |E|²) dBsm with E in meters. In `levels.csv.gz` subtract the ordinary control at the same frequency. In `changes.csv.gz` subtract the same trial at 10 GHz, then compare that change with the ordinary and fitted changes in R3. `controls.csv.gz` records both R3 changes separately. Depth uses the subtracted level's peak in the same cut. Ten-decibel bins include their lower endpoint. Misses are strictly over 3 dB. Gains and losses compare each endpoint's pass status with the center, using the ordinary control at each frequency.

## A pattern frozen before either new solve

The [earlier reciprocal test](../../PO_REVIEW_16/R6/comparison.md) supplies a spatial direction u from the T8 root-current change under a change of integration at 10 GHz. Use just the 54 training columns at azimuths 0°, 10°, …, 80°, across all three elevations and both polarizations. Freeze u. Keep the remaining 54 columns at 5°, 15°, …, 85° separate. Never use rotated training copies in the held set.

For each frequency offset let X be the 168 by 108 complex array of root changes and ΔE the corresponding return changes. Test the fraction of X in the invariant sector, then form q = uᴴX. Fit one complex multiplier c on the training set for ΔE ≈ c q². Compare with a separate fit to |q|². The square preserves phase as expected for a single reciprocal response. Also let a new leading left singular vector of the training portion of X replace u to check transfer. Report relative norms of the residual on the held columns. The held test needs the **observed root change** at each held angle. It tests an explanation for a change between two computed solutions. It cannot supply a reference-free correction.

## Identify the sensitive direction without using illumination

Let A be the projected invariant-sector matrix in the stated current coordinates, b its projected incident drives and y the solved coordinates. Use a block of six random orthonormal columns and alternate solves with A and Aᴴ. A thin SVD of the inverse action supplies an estimated small singular value σ and unit vectors l and r. Check both ‖Ar − σl‖/σ and ‖Aᴴl − σr‖/σ. The stopping threshold is 2 × 10⁻⁷, with a limit of 24 iterations. Record the achieved residual even if the limit is reached.

[A test with a known complex symmetric system](triplet_test.py) uses A = V diag(s) Vᵀ with unitary V, a prescribed smallest value 10⁻⁵ and the next value 0.1. It checks the singular value, root response and reciprocal field using the analytic first term of the inverse.

As a separate check, [spectrum.py](spectrum.py) applies the projection on the test side first and computes **all** singular values by dense SVD for T8 at the three frequencies and T8c and T12 at the center. This calculation uses neither the LU factors nor the plane-wave right-hand sides. The gap is the second smallest singular value divided by the smallest. The one-norm condition estimate from the LU factors and the two-norm ratio from the full spectrum are different quantities. The spectrum depends on the basis and its scaling.

Compare the actual coefficient rᴴy to lᴴb/σ. Pass the single coordinate contribution r(rᴴy) through the original root and monostatic field maps, with no fitted scalar. Compute these contributions separately at the center and at each offset. Compare their **difference** to the entire change in all four sectors and the fixed ends, and separately to the invariant-sector change. In `modes.csv` each residual divides by the norm of the change it approximates. A small residual quantifies sensitivity of these equations. Three frequencies and a singular direction cannot identify a physical resonance or justify subtracting an unknown from a solution.

## Cost

The three-frequency runner reuses scratch between frequencies. Allow about 1.56 GB for a raw band, another 1.56 GB for the four reduced sectors, and additional space for interior rows and currents. Timings use one thread on a shared Linux host. In `timing.csv`, sum the shared build and the five-space sweep once per frequency. The build includes the R4 probe assembly. Singular-vector time is inside the projection time. In `spectrum.csv` the separate full-spectrum cost is given once per frequency and repeated on each row of that frequency. Peak process memory includes mapped files. Compilation of the original kernels, plotting and R3 are separate.

## Could frequency spread flag a bad center level?

Use one preselected threshold for all spaces. Flag the 10 GHz level when the highest minus lowest of the three trial levels exceeds 0.5 dB. The screen uses only trial outputs. A hit flags a center error above 3 dB against ordinary Q246. A false alarm flags a center pass. A missed detection leaves a center error unflagged. Score all 432 samples and separately those where the eight earlier center levels span at most 0.5 dB. A third selection also requires stable total, bare and incremental components. These are evaluations on one drawing with repeated directions. They give no calibrated probability on a new body.
