# R2 · The complete four-fin reference with fixed roots at 10 GHz

**The three finer grids agree within 0.5 dB on 260 of 288 oblique totals, falling to 168 when the bare hull and the change from fitting the fins must also agree.**

[All levels, phase and complex components](levels.csv.gz) · [By cut](cuts.csv) · [By depth](depth.csv) · [Counts](summary.csv) · [Screen by look](screen.csv) · [Coverage](coverage.csv) · [Cost and solver tests](timing.csv)

Run `bash PO_REVIEW_12/R2/run.sh` in the review checkout. Use `python -B PO_REVIEW_12/R2/check.py` with the saved archives. The runner regenerates the three new surfaces, using [R1's](../R1) verified replay of Round 9 Dense as the first. Codex built this whole-conductor electric-field integral equation solver outside GRIM. The [external smooth controls](../../PO_REVIEW_11) are for the **bare** hull only. No measurement or independent absolute reference for the complete vehicle enters this test.

## What changed

The 96 × 8 inch PEC drawing A has four swept fins on the aft taper, starting at 12° and repeating every quarter turn. Keep 96 angular cells, 32 axial cells along each 152.4 mm root, 16 across the 76.2 mm span, one across the thickness, all 264 physical root edges, 4,352 fin faces and the wall halves of every junction current fixed. The 68 meridian intervals from the disk center through z = 254 mm stay fixed on the whole circumference. That freezes 6,528 wall cells including the 128 under the fins. Those hidden cells are excluded from the final physical surface. The [geometry check](../R1/geometry.py) compares coordinates and signs and recovers physical fluxes by matching every edge.

Only change the number of meridian intervals on the cylinder and tangent ogive. Divide each segment length by a target spacing of 152.4 mm divided by 32, 40, 48 or 56 and round to the nearest integer. Each mesh uses graded integration with baseline orders 2/4/6 for far, near and singular interactions, incident order 4 and every angular order. The wavelength at 10 GHz is 29.979 mm.

The nose points along +z. Azimuth is 0° through 355° by 5° from +x toward +y. Elevations are −60°, 0° and +60° up from the waterline. VV and HH use the aft plane as phase origin. Each grid has 432 samples representing 108 distinct directions and polarizations after symmetry. Depth is below the relevant field's cut peak. Count absolute differences strictly over 3 dB without rounding or a level floor.

## What is being compared

Write the backscattered complex amplitude with all fins as F and with the opening under each fin closed by the original skin as B. Compute both with the same discretized wall operator. The increment I = F − B includes induced currents on the body. The complete field, the bare field and this increment each have a level 10 log₁₀(4π |amplitude|²). In particular the increment in dBsm comes from **complex subtraction**. In the tables `amp` means F and `increment` means I.

[Total](amp.png) · [Bare](bare.png) · [Increment](increment.png) · [Last three totals](amp_last.png) · [Last three bare](bare_last.png) · [Last three increments](increment_last.png) · [Bare vs smooth GHOST](smooth.csv.gz)

Signed level and phase differences in those plots subtract F871 for the corresponding field. F871 is a numerical comparison point, with no assumption that the finest grid is exact. Ranges are maximum minus minimum over the four levels or the last three (F641, F756, F871). Qualification uses ≤0.5 dB. I also check the three fields separately. A stricter diagnostic asks whether each of the last three complex amplitudes is within 1 − 10⁻⁰·⁰²⁵ (about 5.59%) of its own F871 amplitude. This bounds the level difference to F871 by 0.5 dB and tests phase sensitivity as well. It does not bound shared bias.

[Every paired change](changes.csv.gz) · [Steps](steps.csv) · [Steps by cut](step_cuts.csv) · [Steps by depth](step_depth.csv) · [Last complex change](change.png) · [Angular contributions](harmonics.csv.gz) · [Largest contributors](leaders.csv)

For the step tables subtract the earlier grid and measure depth from its peak. The signed change in F equals the sum of the complex changes in B and I. Count opposition if the real part of ΔB times the conjugate of ΔI is negative. The arm term includes radiation from the four fins and the wall half of each new root current. The wall response is the remaining change in radiation from the shell, including removal of the footprint. These two algebraic terms sum to I. Their individual levels depend on that division. The root statistic compares the complex coefficient vectors at the same 264 physical edges, normalized by the earlier vector norm. Fourier transformation across the four arms preserves this ratio. Combine positive and negative wall orders before taking magnitudes.

## Resolution and costs

|Grid|Physical panels|Unknowns|CPU seconds|Peak MiB|Temporary GB|Largest absolute total difference to F871|
|---|---:|---:|---:|---:|---:|---:|
|F527|54,816|109,536|99.88|1,096|4.44|2.069 dB|
|F641|65,760|131,424|125.28|1,155|5.63|0.907 dB|
|F756|76,800|153,504|156.69|1,181|6.92|0.653 dB|
|F871|87,840|175,584|218.48|1,225|8.28|Comparison point|

F871 took 118.60 more CPU seconds and 129 more MiB of process memory than F527. Peak process memory excludes the disk cache. No grid differed from F871 by over 3 dB in total level, including all 372 samples under 10 dB down and 60 from 10 to under 20 dB. The F527 increment missed four of 32 in its 20–30 dB group, one look repeated in four sectors, and none of the 260 under 10 or 140 at 10–20 dB. F641 and F756 gained those four passes with no losses. F756 increased absolute total discrepancy on 108 samples relative to F527. The count above 0.5 dB fell from 104 to four. These are numerical comparisons to F871. No physical gain follows from using a finer comparison point.

|Last three grids|Total within 0.5 dB|All three fields within 0.5 dB|All three pass complex check|
|---|---:|---:|---:|
|Broadside VV and HH|144 / 144|144|144|
|Oblique VV|124 / 144|120|64|
|Oblique HH|136 / 144|48|40|

Of the 404 samples passing the total range test, 92 fail at least one component. With all four grids, 300 totals pass. The narrower three-grid test estimates sensitivity to refining the forward surface only. In particular, the +60° HH bare level on F871 remains 0.854 dB below the finer smooth GHOST control. The +60° VV bare level is only 0.206 dB low with a +10.484° phase difference. Those discrepancies are common enough across grids to escape some of the step checks.

## Where the change comes from

|Oblique step|RMS bare / increment / total change, mm|Increment larger than bare|Opposing changes|Median relative root-current change|
|---|---:|---:|---:|---:|
|F527 → F641|0.899 / 0.385 / 0.707|0 / 288|256 / 288|13.1%|
|F641 → F756|0.202 / 0.187 / 0.252|56 / 288|220 / 288|7.0%|
|F756 → F871|0.151 / 0.172 / 0.199|112 / 288|180 / 288|4.8%|

The first step moves all 72 repeats of bare +60° HH by 3.807 dB, yet zero total levels move over 3 dB. On the last step the arm term and the remaining wall response change by 0.754 and 0.811 mm RMS. Their sum changes by only 0.172 mm. The median root-current shift is still 4.8% and its maximum is 10.5%. The bare wall change is led by order 6 for VV and 9 for HH on both oblique cuts. For the wall with fins the leaders are 8 and 0 at −60° (VV and HH), 6 and 2 at +60°. A single angular order cannot account for the full change.

## Individual levels

Signed differences in parentheses subtract the corresponding F871 level, all at 10 GHz. Range is the last three grids. Depth uses F871's cut peak for the indicated field.

|Azimuth / elevation, polarization, field|F871 dBsm|Depth / range dB|F527 dBsm (Δ dB)|F641 dBsm (Δ dB)|F756 dBsm (Δ dB)|
|---|---:|---:|---:|---:|---:|
|10° / +60° HH total|−38.710|15.726 / 0.302|−40.778 (−2.069)|−39.010 (−0.300)|−38.708 (+0.001)|
|15° / +60° VV total|−38.418|14.218 / 0.864|−38.509 (−0.091)|−39.282 (−0.864)|−39.071 (−0.653)|
|70° / −60° VV total|−26.740|7.403 / 0.036|−27.120 (−0.380)|−26.756 (−0.017)|−26.721 (+0.019)|
|70° / −60° VV bare|−26.081|0 / 0.223|−26.917 (−0.836)|−26.304 (−0.223)|−26.156 (−0.075)|
|70° / −60° VV increment|−45.481|23.656 / 1.286|−51.136 (−5.655)|−46.767 (−1.286)|−45.984 (−0.503)|

The last three rows illustrate why a stable total can hide uncertainty in the fin return. The smaller contribution moves over 5 dB from first to last while the total moves just 0.380 dB. The 0.5 dB level screen alone cannot certify that a change in fin design is resolved.
