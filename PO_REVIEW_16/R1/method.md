# Holding the vehicle and equations fixed

[Assembly](assemble.py) · [Current maps and tests](spaces.py) · [Solve](solve.py) · [Root comparison](traces.py) · [Scoring](results.py)

## What changes

Codex built this coupled trial and its separate quadrilateral controls outside GRIM. The trial lets a change in fin current drive the round ends and return to any fin, including the original fin. The tab's GHOST option replaces the bare-body contribution while retaining the PO fin increment. These are different calculations.

All tests use a 96 × 8 inch closed perfect conductor at 10 GHz. The aft plane is the phase origin. The +z axis runs toward a 24 inch tangent ogive. The body reaches full radius R = 101.6 mm at z = 254 mm. The aft disk has radius 2R/3 here and 5R/6 in the half-taper test. The roots follow the taper from z = 50.8 to 203.2 mm, one 96th of a turn wide. Four fins repeat every 90°. Drawing A starts at 12° with 76.2 mm nominal span and a 5 mm thick tip between z = 16.93 and 93.13 mm. B starts at 19° with 93.13 mm nominal span and a 4 mm tip between 12.7 and 114.3 mm, offset tangentially by 5.29 mm. The tip follows the mid-root radius. The physical taper change moves the fin as well as the wall.

Azimuth starts at +x and runs toward +y from 0° through 355° by 5°. Elevation from the waterline is −60°, 0° or +60°. VV and HH yield 432 samples including weak returns, with 108 distinct combinations under quarter turns. We solve for the 108 and repeat scalar results. Complex root vectors are kept for the first quadrant only. The convention for a complex amplitude E in meters is 10 log₁₀(4π |E|²) dBsm.

## Same surface, seven choices of span resolution

Use 18 cells along the chord, 12 along the span and three through the thickness. Each fin has 42 strips of 12 patches plus 54 patches covering the tip. The 2,232 patches have four triangles each. The whole band from z = 38.1 to 215.9 mm has 13,104 triangles and 19,752 unrestricted edge coordinates. Keep every wall, seam and tip coordinate of a given basis and all 168 root fluxes independent at every resolution. GHOST supplies both ends with 733 meridian intervals and orders through ±40. All runs for a drawing and integration rule use the same four reduced sector matrices and the same incident and radiation operators.

The [local flux derivation](../../PO_REVIEW_15/R1/methods.md) defines three choices used here. T spans the original diagonal basis. The free interior coordinate is the excess integrated divergence of the first parent triangle above its projected area share. L adds a circulation to the boundary interpolation. G adds two slopes in integrated charge. For G, project the same two opposite-edge contrasts into the slope plane of each patch and take the orthogonal polar factor. This keeps neighboring coordinates consistent when singular vectors or a QR factorization would flip signs. At full resolution all three spaces must reproduce the prior solutions, including the oriented root currents.

Each entry in the following table is a group width in units of the 12 fixed patches. Both paths pass through 3 and 6 and finish at 12.

|Groups|Split near the root and tip first|Split near the middle first|
|---|---|---|
|3|4 4 4|same|
|6|2 2 2 2 2 2|same|
|8|1 1 2 2 2 2 1 1|2 2 1 1 1 1 2 2|
|10|1 1 1 1 2 2 1 1 1 1|2 1 1 1 1 1 1 1 1 2|
|12|twelve singles|same|

Within a group of width w, tie corresponding longitudinal integrated fluxes and interior amplitudes in signed local coordinates. With outward integrated fluxes a and b at the two ends, put −(1−i/w)a + (i/w)b at internal station i in the increasing span direction. Each constituent patch receives the same total divergence integral. This constrains integrated charges, with no claim that the physical current density is constant on the warped surface. These are subspaces of a finite discretization. Refinement to 12 releases all group constraints. It supplies no extrapolation beyond the 12-patch surface.

## Solving and testing

Let M be the padded projector that applies the ties and E the interpolation from patch coordinates to triangle edges. Check M² = M and M_fine M_coarse = M_coarse on both paths. Independently reconstruct the physical drawing, triangle centers, signs and root edge set. Check flux balance and the constraints on random complex coordinates. Check that mapping currents commutes with the four-sector transform. Each sector has a sparse map Q from free coordinates to its fine triangle currents.

For each sector use its original matrix Z and drive D after eliminating the ends. Solve (QᴴZQ)y = QᴴD and set I = Qy. Evaluate the original complex return from all four sectors. Store the residual of the reduced solve, the separate retest ‖Qᴴ(ZI − D)‖ / ‖QᴴD‖, and a one-norm condition estimate from each LU factorization. The per-look unrestricted residual in the levels table divides the combined norm of ZI − D by that of D. It includes equations excluded from the trial space. A small retest indicates a consistent discrete solve.

Build costs include saving four dense matrices, about 1.56 GB in scratch. Per-space times include projection into the sectors, factorization, solutions and retests. The full sweep includes shared setup. Memory is process peak resident MiB, including mapped data. The per-space memory column is cumulative in execution order. Use the larger peak across the build and sweep for the run. Concurrent jobs can affect elapsed time. All linear algebra runs use one thread.

## Independent controls and common root coordinates

The external whole-vehicle electric field integral equation uses 96 circumferential cells, 871 meridian intervals, 32 chord cells and one through the tip thickness. F871 has 16 span cells, 87,840 quadrilaterals and 175,584 unknowns. S24 uses 24 span cells. The two additional controls fit 192 body interior sites at weight one. The original taper uses [Round 15 data](../../PO_REVIEW_15/R5). That drawing also has the [eight earlier controls](../../PO_REVIEW_13/R4) varying wall, quadrature and fin grids. Record the four-level and eight-level ranges separately. The component screen requires the earlier eight-level range to stay within 0.5 dB in total, bare and fin-induced levels. These controls share discretization choices. Their ranges measure sensitivity, with no measured absolute error bound.

Use the integrated current through the junction oriented from each fin to the wall in a common complex convention. No amplitude or phase is fitted to the root currents. The coupled solver has 168 junction edges and the quadrilateral solver has 264. Verify the radii, azimuths, axial positions and direction of the corresponding boundaries. Compare the vectors two ways.

* **r2** sums whole edges into each half of each long side plus each short end separately, 24 complex numbers in all. Opposing flows can cancel within a half.
* **r18** uses 18 equal axial intervals on each long side plus the two short ends per fin, 152 complex numbers. Divide an intersected reference edge in proportion to overlap, assuming constant flux per unit edge length. This retains more spatial detail and adds a projection assumption.

The relative difference is ‖trial − control‖₂ / ‖control‖₂. The in-phase statistic is the real part of the normalized complex inner product. For adjacent coupled results use all 168 edges directly, with the first result in the denominator. A 10% current threshold is a diagnostic choice, with no proven link to 3 dB.

## Reading the tables

* In the level files, difference is trial minus F871. Depth is measured from the F871 peak of the same elevation and polarization. The four-control columns count passes or misses against all four levels. A miss is strictly over 3 dB in magnitude. Depth bins include the lower endpoint.
* In the step files, difference is second minus first and depth uses the first level's cut peak. Gains and losses still refer to crossing the 3 dB threshold against F871. The 8 to 8c and 10 to 10c comparisons change placement at fixed dimension.
* The screen files test whether the last three levels fit in a 0.5 dB interval and whether both final current changes are at most 10%. A false pass means the 12-group level still misses F871. A shrinking sequence requires every successive absolute step to decrease strictly. The two paths share the same last solution.
