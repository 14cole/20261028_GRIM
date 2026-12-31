# Testing agreement between two current spaces

Codex built the [two-way trial](../R4/method.md) and the [independent whole-conductor calculations](../R2/method.md) outside GRIM. Follow the [original plan](../protocol.md) for all settings, drawings and weights. Take D at 3, 5 and 7 GHz, then S, O and K at 5 GHz. The three threshold tests below explore the value of basis agreement. No reference information enters the flags. The thresholds and the additional complex comparison are exploratory. The same geometry, integration and round-end discretization can make errors common to both spaces.

## Calculations

On the 66 × 8 inch perfectly conducting hull each drawing has four identical fins, one at 12° plus each quarter turn. Roots, hull, 4.8 mm tip thickness and all other dimensions are fixed. From D change span by +2.117 mm for S, tangential tip displacement by +1.058 mm for O, or the forward tip coordinate by +2.117 mm for K. Each calculation starts from its own geometry. Use the same 13,104 triangles, 168 free root fluxes, 493 meridian intervals and orders through ±40 as in R4. T12 has 13,056 belt unknowns and G12 has 15,288. Compare plain, W1 and weight ten. The two fits use the total field at the same 192 interior body points with the same distance scaling as on D. Check the 124 other body and 24 fin sites separately. The change in rank between drawings is tested separately from the individual level tests.

Sample azimuth from +x toward +y, 0°–355° by 5°, elevations −60°, 0° and +60° from the waterline, VV and HH. Use all 432 entries for each drawing and frequency, including the three repetitions of each of 108 distinct combinations. The 2,592 entries for the six cases include 648 distinct combinations. Positive signed differences mean a larger trial level. Depth uses the reference peak in each elevation and polarization cut, with bins including the lower endpoint.

Use the grid b ordinary level as the main control. All absolute changes beyond 3 dB count as misses. Grid b uses 44,000 quadrilaterals on the connected surface with 24 × 16 × 1 fin cells. Grid a uses 30,624 with 20 × 8 × 1 fin cells. Both have 96 circumferential cells. Take each ordinary solution and the independent W1 fit on each grid. Compare the fitted b level separately. All four controls use the same physical problem. Their spread is a numerical sensitivity check. Neither measurement uncertainty nor absolute reference error is available.

## Flags and outcomes

Use the two T12 and G12 predictions at a given weight, then the four fitted predictions together. For each group compute the largest minus the smallest level, Δ. Also compute r = max |Eᵢ − Eⱼ| / max |Eᵢ| over all pairs, where E is the complex outgoing amplitude in meters. This is phase sensitive. Test three ways of accepting a group of predictions.

|Screen|Accept when|
|---|---|
|two_dB|Δ ≤ 2 dB|
|half_dB|Δ ≤ 0.5 dB|
|complex|Δ ≤ 0.5 dB and r ≤ 1 − 10^(−0.5/20) ≈ 0.05594|

A flag is a rejection. A real failure in this scoring means **at least one** member of the group misses the ordinary b reference. A hit flags such a failure. A false alarm flags a group in which every trial passes. A missed failure accepts a group with a failure. A quiet pass accepts a group in which every trial passes. These outcomes partition every sample. The independent scoring columns also test whether any member misses fitted b, whether any member misses any control, and whether at least one member misses all four. Separate these group tests from the individual misses in [the level tables](tables.md).

Use all samples for the main test. Repeat the scoring on the subset where the two ordinary controls are within 0.5 dB and again where the four controls span at most 0.5 dB. Those diagnostic selections require numerical references. Keep a separate count per drawing, frequency, depth, elevation and polarization.

[Flag decisions](screen.csv.gz) · [Counts](agreement.csv) · [By cut](agreement_cuts.csv) · [By depth](agreement_depth.csv) · [Implementation](check.py)

## Resource measurements

The [shared sweep](timing.csv) uses the same counters as R4. A separate [isolated run](profile19.py) on O saves the projected fine operators after the main timers stop. Each of six fresh processes reads the symmetry transformations, projects the system, factors the four sectors and solves the same 108 incident columns. A fitted run also reads and projects the observation map, forms one set of residuals and solves for that weight. These runs do not compute the held-site diagnostics or run the independent QR comparisons. Check each output against the complex amplitude of its in-memory trial. Reverse the order of settings for the second basis. Report single-process CPU seconds, elapsed seconds and peak RSS, which includes mapped arrays. The common build, temporary matrix export, comparisons and plotting are separate. One thread is used for BLAS on shared hardware.

Several vehicle processes shared the host. To stay within its memory limit, S was paused for about 204 seconds total and K for 48 seconds during assembly. The elapsed times include those pauses. CPU times exclude them. The supplied rebuild runs serially with no scheduling pauses.
