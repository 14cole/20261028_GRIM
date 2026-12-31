# How a fin change is scored

[Input levels and qualification](levels19.py) · [Differences and transitions](changes19.py) · [Agreement tests](screen19.py) · [Choice among four drawings](choices19.py) · [Plots](cuts19.py) · [Verification](check.py)

## Input and sign

Codex built the [quadrilateral controls](../R2), the [coupled calculation for D](../R4) and the [three additional coupled calculations](../R5) outside GRIM. The comparisons use only saved complex amplitudes at 5 GHz. No reference result enters a coupled fit.

D is the common 66 × 8 inch perfectly conducting hull with four fins. Let u = 101.6/24 mm. D has nominal span 19u. The two tip coordinates along the axis are 5u and 24u. The tangential displacement is 0.5u and the tip is 4.8 mm thick. Each variant changes just one dimension.

|X|Change from D|Increase, mm|
|---|---|---:|
|S|Nominal span to 19.5u|2.11667|
|O|Tangential displacement to 0.75u|1.05833|
|K|Forward tip position to 24.5u|2.11667|

Azimuth runs from 0° to 355° in 5° increments, from +x toward +y. Elevations are −60°, 0° and +60° from the waterline. Each of VV and HH has 72 entries per elevation. The 432 entries per comparison consist of 108 distinct samples and their quarter-turn copies. The replay checks this repetition and never removes weak levels.

For a complex return E in meters, the level is 10 log₁₀(4π |E|²) dBsm. Define Δ = X − D in dB. A positive change means the variant has the larger return. The signed error is Δtrial − Δreference. It must also equal the X level error minus the D level error. A correct order requires the product of the two signed changes to be positive, even for small changes. An exact zero does not establish an order. A change miss has absolute error strictly above 3 dB. Individual levels pass only when each level is within ±3 dB of its own control. Changing the sign can occur with or without a change miss.

The predeclared comparison is an individual look. The additional 10° and 30° tests average **linear power** separately on each drawing, followed by conversion to dBsm and subtraction. Each window is centered on the given azimuth at constant elevation and polarization. Use the periodic trapezoidal rule with half weights at the two endpoints. A 10° window uses three samples and a 30° window uses seven. The checks also build explicit sliding windows and compare the full-circle mean before and after averaging. These are overlapping numerical averages of the archived samples. There is no additional angular integration between samples.

## Numerical controls

* **b** is the ordinary finer quadrilateral solution, the main reference. **a** is the ordinary coarser control. **fit_b** and **fit_a** use the same two grids with their own interior fits at weight one. The pointwise minimum and maximum of the 16 differences obtained by choosing a control independently on each drawing give the full reference range. Matched pairs use the same grid and prescription on both drawings. A further comparison with the weight-ten calculation on grid b is included separately. It does not change any selection.
* The two grids share 96 circumferential cells and Q246 integration. Grid a has 305 meridian intervals, 20 × 8 × 1 fin cells, 30,624 panels and 61,152 unknowns. Grid b has 425 intervals, 24 × 16 × 1 fin cells, 44,000 panels and 87,904 unknowns. The control range describes sensitivity to discretization and fit. It provides no absolute uncertainty bound.
* A **gain** moves a change error inside ±3 dB when the trial goes from plain to a fit in the same current space against the same reference. A **loss** goes the other way. Sign gains and losses are separate. Comparisons are recorded at exactly the same direction, polarization, variant and window width.
* Each depth uses the maximum on the corresponding drawing, elevation, polarization and window width. The depth grouping uses the grid b ordinary control on X. Bins include their lower endpoints. The change-size grouping uses the magnitude of the ordinary grid b difference. Those bins include their upper endpoints.

## Selection by independent calculations

Each selection is recomputed separately for every dimension and window width. The direct replay of all single looks must match the [reference study](../R2/paired.csv.gz) for the four level pairs, changes and six binary masks. The [selection counts](coverage.csv) include empty selections. Detailed score tables only group nonempty samples. These masks use the reference and cannot be applied to predictions without those calculations.

|Selection|Tests|
|---|---|
|all|Every case, including small changes|
|eligible|Each drawing moves by at most 0.5 dB between ordinary grids, the two changes have the same sign, and both exceed 0.5 dB in magnitude|
|fit_eligible|The same test on the two weight-one controls|
|four_eligible|Both tests pass and ordinary and fitted controls agree in sign|
|four_stable|Also require the four levels of each drawing to span at most 0.5 dB|
|cross|Ordinary eligibility, all four crossed ordinary changes beyond ±0.5 dB in the same direction, and stable levels and complex fields|
|four_cross|Both cross and four_eligible, plus the same direction beyond ±0.5 dB for every one of the 16 pairings|

For the complex check use each of the connected field, the bare-hull field and their complex difference on **both** drawings. Each must agree between the two ordinary grids within 0.5 dB in level, with relative complex difference at most 1 − 10^(−0.5/20). For one look the relative difference is |b − a| / |a|. For the extra averaged tests the numerator and denominator use separate weighted RMS norms of b − a and a across the window.

## Agreement without using a reference

Test the two current spaces independently and in combinations using plain, W1 and weight ten (strong). In the [joint decisions](joint.csv.gz) a single setting is named by space and setting. A setting alone denotes both spaces. T12_fitted and G12_fitted use both fitted weights in one space. Fitted combines both spaces at both weights. Pooled adds both plain results. No predicted field is averaged across configurations.

|Rule|Required trial agreement|
|---|---|
|unfiltered|Keep every sample|
|same|Every matched Δ exceeds +0.5 dB or every matched Δ is below −0.5 dB|
|same_close|Also require that each drawing's trial levels span no more than 0.5 dB|
|cross_signal|Require the same sign beyond ±0.5 dB for every crossed combination of trial levels|

Each rule sees only trial levels. Score the accepted subset afterward. Count a failure once per sample if any member gives a wrong sign or change error above 3 dB. The [screen counts](joint_counts.csv) distinguish wrong signs, 3 dB misses and samples rejected even though every member would have met both tests. They retain the subset failing against all controls and the subset on which the controls themselves do not establish the sign. The angle and fourfold checks use a separate group-by calculation on scalar columns.

## Choosing the smallest level among four drawings

This supplementary question compares D, S, O and K directly on every look. It does not use the pairwise qualification to select a drawing. For each individual trial, choose its minimum level. Then, for that same drawing, subtract the lowest reference level available across the four drawings. This nonnegative difference is the penalty in dB for the choice under that control. An exact tie is broken in the order D, S, O, K. A tied alternative can incur zero penalty.

Repeat using every independent assignment of the four reference controls to the four drawings. A robust choice in this sensitivity test requires the same winner by more than 0.5 dB under all 256 combinations. A second check compares the highest reference level of that winning drawing with the lowest possible value on each of the other three. The [agreement decision](choice_agreement.csv) accepts when every trial chooses the same drawing with a runner-up gap over 0.5 dB in its own calculation. An agreement screen cannot certify untested designs.

## Cost

The [timing table](timing.csv) charges each coupled solve once. D is reused in all three pairings. Assembly includes the interior observation rows. Each current space has its own projection and factorization. W1 includes the response decomposition and both weight filters. Strong then charges only the incremental solve and checks. Direct QR tests are in the sweep times and outside the per-setting times. RSS is the peak resident memory for one process, not a sum across drawings. The pairing and window calculations require no further field solves.
