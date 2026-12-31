# R1 · Can the fin currents be independent of the diagonal?

**On drawing A, refining from nine to twelve span cells cuts the misses from 100 to 24 of 432 with one circulation per patch, while the unrestricted space worsens from 132 to 204.**

[Levels and signed errors at 12 cells](S.png) · [At nine on T](T.png) · [At nine on F](F.png) · [Earlier bases on both grids](parents.png) · [Surface changes](surface.png) · [Span changes](span.png)

From the review checkout run `bash PO_REVIEW_15/R1/run.sh` for the three complete assemblies or `python -B PO_REVIEW_15/R1/check.py` to verify the saved results. [Nine-cell T fields](A_T.npz) · [Nine-cell F fields](A_F.npz) · [Twelve-cell fields](A_S.npz) · [Derivation and tests](methods.md)

## What the finer mesh buys

On full-size drawing A at 10 GHz, keep one flux per patch boundary edge and allow a circulating current inside each patch. This is space **L**. Its twelve-cell result **SL** stays within 3 dB of each of eight whole-vehicle calculations at every one of the 292 samples where those calculations span at most 0.5 dB. The largest such difference is 2.953 dB. Of those samples, 148 are oblique. Across all 432 samples, SL gains 80 passes and loses four compared with the same basis at nine cells. Against the original nine-cell parent basis it gains 80 and loses eight.

Here a miss means an absolute discrepancy strictly over 3 dB from the numerical reference F871. A letter on the left identifies the surface. T and F use opposite parent diagonals with nine span cells. S uses T's orientation with twelve. Each patch has four triangular children. The right letter gives the current basis. T and F on the right are the two old diagonal bases. The five other spaces choose no diagonal for the current. [See the flux patterns.](patterns.png)

|Basis|Misses at 9 on T|Misses at 12 on S|Level moved over 3 dB|Misses at 12 on the 292 screened|At 12, 0–10 dB down / 372|At 12, 10–20 down / 60|
|---|---:|---:|---:|---:|---:|---:|
|Q, boundary only|124|96|72|32|56|40|
|L, add circulation|100|24|88|0|0|24|
|G, add two charge slopes|108|36|80|8|16|20|
|D, add both|140|128|132|44|80|48|
|X, all interior fluxes|132|204|204|84|148|56|
|T, original basis|96|208|208|96|152|56|
|F, reversed basis|176|112|152|48|72|40|

The level movement column counts absolute changes from nine to twelve cells, independent of F871. The response to refinement depends strongly on which interior currents are allowed. On the same twelve-cell matrix, switching the parent basis ST → SF moves 196 levels over 3 dB, up from 180 for TT → TF on the nine-cell matrix. ST and SL use exactly 13,056 band unknowns. Changing ST to SL gains 184 passes and loses none. Adding charge slopes to SL to obtain SD gains eight and loses 112. The maximum retested relative equation residual across all runs is below 7.03 × 10⁻¹⁴. Solving each discrete system accurately does not establish convergence.

All 24 SL misses fall 10 to 20 dB below the F871 cut peak. No F871 level lies 20 dB or more down. Fourfold symmetry repeats the six distinct misses in the table. Twenty of the 24 miss every control. Taking the union across controls gives 36 misses, including some passes against F871.

|Azimuth|Elevation|Pol|F871 dBsm|SL dBsm|SL − F871 dB|Down dB|Control range dB|
|---:|---:|---|---:|---:|---:|---:|---:|
|15°|+60°|HH|−41.235|−36.284|+4.951|18.251|2.092|
|20°|−60°|HH|−34.441|−38.120|−3.679|13.085|0.789|
|30°|+60°|VV|−35.050|−38.387|−3.337|10.850|0.520|
|35°|+60°|VV|−39.097|−47.568|−8.471|14.897|1.684|
|80°|+60°|VV|−37.862|−41.453|−3.591|13.663|1.757|
|80°|+60°|HH|−33.252|−40.585|−7.334|10.268|0.859|

**Decision.** Keep L as a candidate for another test. Its nine-to-twelve change reaches 22.622 dB and the median relative root flux change is 80.9% on the oblique samples. Two span counts do not show a limiting solution. The [surface displacement bound](geometry.csv) is 4.252 µm, but span refinement also changes integration. Hold L fixed on another drawing and vary the triangle integration independently before using it to rank designs. These results concern the external method and identify no new GRIM defect.

## The nine-cell surfaces agree even in a false null

At **55° azimuth, +60° elevation, HH**, drawing A at 10 GHz has an F871 level of −22.984 dBsm, the peak of this cut. The range across eight whole-vehicle calculations is 0.362 dB. With two charge slopes, the coupled solver gives −49.315 dBsm on surface T and −49.476 on F. These are −26.331 and −26.493 dB from F871. The 0.161 dB change here is the **largest** surface change across the five spaces and 432 samples. No surface reversal changes a 3 dB verdict. At twelve cells the same G basis gives −23.547 dBsm (−0.564 dB), and L gives −21.313 (+1.670 dB).

In [Round 14](../../PO_REVIEW_14/R2), reversing the old basis on either fixed surface moved 180 levels over 3 dB. Here the symmetric current spaces remove the choice of diagonal from the current. Only the slight shift of the physical surface remains.

|Current space|Band unknowns at 9 / 12|Largest surface change, dB|Misses on T or F / 432|Eight controls / 292|Components / 168|Gained / lost vs TT on T|
|---|---:|---:|---:|---:|---:|---:|
|Q, boundary flux only|9,816 / 10,824|0.01383|124|40|8|48 / 76|
|L, add circulation to Q|11,544 / 13,056|0.08448|100|28|12|52 / 56|
|G, add two charge slopes to Q|13,272 / 15,288|0.16124|108|36|8|40 / 52|
|D, add both to Q|15,000 / 17,520|0.02047|140|64|16|12 / 56|
|X, all interior fluxes|16,728 / 19,752|0.05335|132|52|16|16 / 52|

Misses count absolute differences strictly over 3 dB from F871. The two old parent spaces TT and TF miss 96 and 176 on the same T matrix. The 11,544-unknown L space misses 100. It helps on the eight-control subset, dropping TT's 36 misses to 28, but on the stricter component subset it increases four to twelve. The counts include every weak return. Adding independent currents does not improve agreement consistently. On T the relative residual against all X rows drops from 0.306 in Q to 0.286 in L, 0.084 in D and 1.32 × 10⁻¹⁴ in X. The corresponding misses go 124, 100, 140, 132.

## What was held fixed

Codex built the coupled solver and independent whole-vehicle calculations outside GRIM. This is a numerical study of the coupled solver. The tab's GHOST option replaces the bare body field while keeping the PO fin increment. Here the round operators and triangular band exchange currents in one electric field integral equation. The new calculations use neither PO nor the tab option as a source for the currents. Nothing in GRIM changed.

Use full-size drawing A at 10 GHz. The 96 × 8 inch perfect conductor has a closed base, 10 inch aft taper, cylindrical middle and 24 inch tangent ogive. Four swept fins start at 12° and repeat every quarter turn. Their roots run from 50.8 to 203.2 mm from the base. Span is 76.2 mm and tip thickness is 5 mm. The nose points along +z. Azimuth runs from +x toward +y over 0° to 355° by 5°. Elevations −60°, 0° and +60° count up from the waterline. VV and HH give 432 samples, including 144 broadside and 288 oblique. Fourfold repetition leaves 108 distinct direction and polarization combinations.

The triangular band runs from 38.1 to 215.9 mm with 168 connected root edges. GHOST supplies both round ends using 733 meridian intervals and angular orders through ±40. The wall, seams, 18 chord cells and three cells through the thickness stay fixed. Use the [same integration control](../../PO_REVIEW_14/R2/freeze.py) on T and F. This fixes four near-pair decisions to T and evaluates each integral on the actual surface. The refined grid recomputes all decisions. Thus the nine-to-twelve comparison includes changes to quadrature and local facets. Each basis comparison on a given surface uses a single assembled matrix and drive.

## Reference and uncertainty

The comparison level is 10 log₁₀(4π |E|²) dBsm for complex amplitude E in meters, phase origin at the aft plane. [F871](../../PO_REVIEW_12/R2) uses 87,840 quadrilaterals, 175,584 unknowns and 264 connected root edges. [S24](../../PO_REVIEW_12/R7) refines its 16 span cells to 24. The [eight controls](../../PO_REVIEW_13/R4) vary the meridian sampling, integration, span, chord and thickness. Their maximum minus minimum gives the reported numerical range. The two-grid screen retains 416 totals within 0.5 dB. The eight-control screen retains 292, including 148 oblique. Also require that range in the bare and fin-induced levels to retain 168, including just 24 oblique. Selections use the external controls alone. Shared error can survive every screen. No measurement or absolute uncertainty bound is available.

[All levels and differences](levels.csv.gz) · [Scores and gains](scores.csv) · [Scores by cut](score_cuts.csv) · [Scores by depth](score_depth.csv) · [Paired changes](changes.csv.gz) · [Change summary](summary.csv) · [Oblique and broadside](regions.csv) · [Changes by cut](cuts.csv) · [Changes by depth](depth.csv)

Each row of the levels file gives the trial minus each of the eight controls. Reference depth is below the F871 peak at the same elevation and polarization. The earlier PO, option and two-triangle baseline levels come from [Round 14](../../PO_REVIEW_14/R2). A paired change subtracts the first calculation from the second and bins by depth below the first calculation's cut peak. The paired flux statistic is the Euclidean norm of the change in the 168 complex root fluxes divided by their starting norm. All 3 dB thresholds are strict and use unrounded values without a floor.

## Cost and checks

[Timestamps, memory and residuals](timing.csv) · [Patch checks](audit.csv) · [Surface bounds](geometry.csv) · [Flux directions](patterns.png)

|Assembly|Band triangles|Spaces solved|CPU seconds|Elapsed seconds|Peak MiB|
|---|---:|---:|---:|---:|---:|
|T|11,088|5|603.73|628.18|4,654.3|
|F|11,088|5|606.43|625.09|4,662.6|
|S|13,104|7|853.86|861.65|4,955.5|

Each single-thread Linux run shares one assembly and end elimination across all listed spaces. Solver times exclude setup, kernel compilation, file writing and plotting. The [earlier two-triangle T](../../PO_REVIEW_13/R8/timing.csv) took 313.14 CPU seconds and 3,004.5 MiB, including two mode cutoffs. The five-space T test at one cutoff adds 290.59 seconds and 1,649.7 MiB. The common part costs 531.30 seconds and L adds 9.42 seconds, giving an estimated 540.72 seconds for L alone. Peak memory is measured for the full job. The finer run stores the mixed Green coefficients in two overlapping windows to limit memory.

For every patch on both grids and [drawing B](../../PO_REVIEW_14/R2/B_geometry.npz), changing the starting corner and winding preserves the interpolation and enrichment spaces to within 1.37 × 10⁻¹⁴. On T and F the unrestricted X fields reproduce Round 14 within 8.07 × 10⁻¹⁴ relative to the largest field magnitude. B tests the algebra only. The new field solves use drawing A alone.

For S the common work costs 714.67 CPU seconds. L adds 13.84 seconds, giving an estimated 728.51 seconds for SL alone. Relative to TL this is 187.79 seconds extra and the full job peaks 301.2 MiB higher. The two additional solves on S are the original and reversed parent spaces from [Round 14](../../PO_REVIEW_14/R2/restrict.py).
