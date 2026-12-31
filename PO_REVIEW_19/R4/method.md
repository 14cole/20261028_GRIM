# A shorter hull and a fixed interior fit

[Plan](../protocol.md) · [Drawings](drawing19.py) · [Assembly and solves](solve19.py) · [Independent controls](../R2) · [Archive tests](evaluate19.py) · [Matched comparisons](../shared19.py)

## Geometry

A closed PEC body of revolution runs along +z from a flat disk of radius 67.7333 mm to a tip at 1,676.4 mm. Its radius increases linearly to 101.6 mm at z = 254 mm. A cylinder runs to z = 1,270 mm. A tangent ogive of length 406.4 mm closes the nose. The earlier drawings had a 2,438.4 mm hull with a 609.6 mm nose. The taper, joint line and root locations are unchanged.

Four fins attach at azimuths 12°, 102°, 192° and 282°. At each root the z limits are 50.8 and 203.2 mm, width 3.75°. Positive tangential displacement follows increasing azimuth. The tip lies at the projected mid-root radius plus nominal span. Interpolate along straight span lines to the two tip edges, separated by 4.8 mm in the tangential direction. Use u = 101.6/24 mm.

|Drawing|Span|Aft tip z|Forward tip z|Tip offset|Frequencies, GHz|
|---|---:|---:|---:|---:|---|
|D|19u|5u|24u|0.5u|3, 5, 7|
|S|19.5u|5u|24u|0.5u|5|
|O|19u|5u|24u|0.75u|5|
|K|19u|5u|24.5u|0.5u|5|

Azimuth increases from +x toward +y, 0° through 355° by 5°. Elevations are −60°, 0° and +60° from the waterline. VV and HH give 432 samples per run. The fourfold solver uses 108 distinct incident columns and reports all quarter turns, including the weakest returns. The 432 entries are dependent.

## External coupled trial

Codex built the calculations outside GRIM. The [Round 18 equations](../../PO_REVIEW_18/R4/method.md) still apply. Use the original triangular belt bounded by z = 38.1 and 215.9 mm. Keep 4,176 wall and 8,928 fin triangles. Each fin uses 18 chord, 12 span and three thickness cells with four triangles per patch. Independently verify every corner and all 168 free junction fluxes. The congruent carrier has 19,752 signed flux coordinates. T12 has 13,056 free coordinates with the original diagonal basis. G12 has 15,288 and two charge slopes. Integrate the band with the same 12, 36 and 256 point rules. Evaluate every signed harmonic from −40 to +40 on the two round ends. There are 493 meridian intervals in the ends together.

Each process builds the full-frequency band and both end responses together, then uses the same fine matrix and transformed drives for both spaces. The [pinned preparation script](../../PO_REVIEW_3/R1/prepare.sh) extracts the review kernels. The [adapter](solve19.py) specializes earlier review functions in the running Python process, keeping the sector blocks in memory and skipping unused trial settings. The 10 GHz argument to the earlier driver requests its 40-order cap. The inner assembler takes the physical GHz value from the tag. Assert the correct wave number for the triangles and both ends. The new geometry, fields and wave numbers are rebuilt independently on every run.

The ordinary calculation solves the projected band equations after eliminating both round ends. Keep the end equations exact in their finite basis. Denote the projected band system by A x = d, the row lengths by L, and the interior field by C x + b. L is the diagonal of integrated test lengths in meters after combining each projected basis on every supporting triangle. For each rotation sector solve

    min ‖L⁻¹(A x − d)‖² + 4 w² ‖C x + b‖²

using the original LU factors and a thin SVD of C A⁻¹ L. The factor four is for the rotation copies. Reuse the SVD for w = 1 and 10, denoted W1 and strong. No exterior value enters the weighting. Recompute the objective on every incident column, test stationarity across the incident matrix, reconstruct the complex contributions in both fine and projected coordinates and independently recompute each end response using forward substitution. At 5 GHz on D also solve the stacked, scaled system directly by column-pivoted QR on T12 sector zero at weight one and G12 sector one at weight ten. The tests measure numerical implementation error only.

## Independent interior checks

Scale the axial stations of the previous 79 body points per quarter turn by 66/96. Preserve their fractional local radii and azimuths. The first 48 give 192 body sites over all four turns. The 31 held points give 124 other body sites. Six independent fin sites per quarter turn lie halfway between opposite faces at 3/8 and 6/8 span, at quarter, half and three-quarter chord. No fin sample enters any fit. Verify radii, ray crossings and distances to the actual band triangles. Compare against the independently constructed quadrilateral locations. Sum energy over the four rotation sectors before computing RMS over components, sites and incident columns. Incident electric amplitude is one.

For the current comparison, group each root into six equal intervals on each long side and both short ends. Each group is the union of whole signed edges on both the triangular trial and the finer quadrilateral reference. Check the arm ordering, direction, support and root IDs before integrating. Compare the 56 physical complex entries in the same global frame. Normalize the norm of the difference by the control norm. No phase fitting is used.

## Reference and reporting

The independent quadrilateral calculations solve the complete conductor on [two grids](../R2). The coarser grid has 96 × 305 body cells and 20 × 8 × 1 fin cells, 30,624 panels. The finer grid has 96 × 425 body cells and 24 × 16 × 1 fin cells, 44,000 panels. The four main controls are the ordinary and weight-one fitted solutions on each. Keep the fine grid weight-ten check separate. The four-way range is the largest minus smallest level in the four main controls. The five-prescription range uses the finer grid only. Neither is an absolute error bound.

* Convert complex return E in meters to 10 log₁₀(4π |E|²) dBsm. A signed error subtracts the fine ordinary level unless the table names another control. A miss exceeds 3 dB in absolute magnitude. A gain moves from a miss to a pass at the same sample, compared with the plain trial. A loss goes in the other direction. Columns with `vs_W1` compare to weight one.
* Use depth below the peak for each elevation and polarization on the fine ordinary reference. Bins include the lower endpoint. The `two_mesh` subset restricts the two ordinary levels to a 0.5 dB difference. The `stable` subset restricts the full four-control range to 0.5 dB. Keep the full counts regardless of agreement.
* Compute complex relative error before taking magnitudes. For either weight compare the two held RMS groups separately with the ordinary solution and count simultaneous improvements and 3 dB crossings. The scaled surface residual is a norm relative to the row-scaled incident drive.
* CPU and elapsed seconds are measured on shared hardware, one BLAS thread per process. The shared assembly includes the interior observation rows. Each space then needs setup and LU. The W1 increment includes the shared SVD and both scalar filters. The strong increment counts the extra solve and tests with those factors already available. QR checks are separate inside sweep totals. Process peak RSS is cumulative. These measurements do not isolate a plain-only assembly. No reference or plotting cost enters the coupled timings.

The 7 GHz process was paused for about 227 elapsed seconds during assembly to keep combined memory use below the host limit. The recorded elapsed time includes this interval. The CPU timer counts only work in the process. Each frequency can run independently. The supplied rebuild script runs the cases serially.
