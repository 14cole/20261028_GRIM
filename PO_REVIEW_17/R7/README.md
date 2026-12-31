# R7 · Separate the 168 wall–fin interactions

**Cycling one starting corner brought 2,584 of 2,592 complex returns closer to direct root integration, but even direct substitution moved the total by under 0.010 dB and gained zero 3 dB passes.**

[Method](../R1/method.md) · [Local coefficients](../R2) · [Complex agreement](agreement.csv.gz) · [Summary](agreement.csv) · [Levels](levels.csv.gz) · [Numerical steps](changes.csv.gz)

Run `bash PO_REVIEW_17/R7/run.sh`. This uses the local integrals from [R2](../R2). Run `python -B PO_REVIEW_17/R7/check.py` to audit the stored results. Codex built both the coupled trials and the separate quadrilateral controls outside GRIM.

## Leave every other matrix term alone

Use two 96 × 8 inch PEC four-fin ogives with half tapers at 10 GHz. On each drawing keep 13,104 triangles, 18 chord, 12 span and three thickness cells, 733 meridian intervals and orders through ±40. Measure 0° through 355° by 5° from +x to +y at −60°, 0° and +60° from the waterline, VV and HH. Each of the six drawing and basis combinations has 432 samples, including weak levels and all four symmetry copies.

Start from the R1 higher rule. At the 168 wall–fin edges only, do one of two things.

* **cycle** starts the fin triangle at its second corner, keeping the winding. Restore the original row and column order afterward. This change was chosen after the [R2 local block study](../R2), before the full-vehicle comparison. On A it worsened 20/168 local blocks and on B it worsened 12/168.
* **local** inserts the independently integrated wall–fin blocks with final order steps below 10⁻⁹ relative. No other shared-edge, self, vertex or separated pair is changed.

[The assembly](edge17.py) checks opposite edge signs, the exact 168 flux IDs, the full complex bilinear contraction and the four sector projections. The largest relative contraction discrepancy over four tests was below 3.77 × 10⁻¹² and the sector mapping discrepancy below 1.73 × 10⁻¹¹. The solve for every right-hand side includes two-way coupling to the ends.

## Is cycling closer to the direct root calculation?

Use **local** as the integration comparator here. The amplitude columns give the RMS distance from its complex return in micrometers. The last three columns count how often cycling beats the original order, independently for dB level, complex amplitude and the complex vector of 168 junction fluxes. Each count is out of 432.

|Trial|Max higher to local, dB|Max cycle to local, dB|Higher → cycle RMS, µm|Level|Complex|Root|
|---|---:|---:|---:|---:|---:|---:|
|[A T12](A_T12.png)|0.000258|0.000026|0.0824 → 0.0108|392|428|432|
|[A L12](A_L12.png)|0.009709|0.000753|0.2646 → 0.0132|412|428|432|
|[A G12](A_G12.png)|0.003375|0.000154|0.1239 → 0.0105|404|432|432|
|[B T12](B_T12.png)|0.000195|0.000018|0.1414 → 0.0165|424|432|432|
|[B L12](B_L12.png)|0.000363|0.000025|0.2740 → 0.0281|424|432|432|
|[B G12](B_G12.png)|0.001504|0.000053|0.2032 → 0.0168|420|432|432|

Cycling gets 2,476 levels closer, leaving 116 farther away. The largest absolute amplitude change from higher to local is below 0.920 µm. The largest junction current change is below 0.018%. The improved agreement with local establishes an integration effect on this fixed system.

![Direct root substitution relative to higher on A](A_local_minus_higher.png)

[Drawing B](B_local_minus_higher.png) · [Cycle on A](A_cycle_minus_higher.png) · [Cycle on B](B_cycle_minus_higher.png) · [Direct minus cycle on A](A_local_minus_cycle.png) · [B](B_local_minus_cycle.png)

## Does it help against a separate whole-vehicle solver?

Against **F871**, cycle brings 1,256 levels closer and local brings 1,228 closer out of 2,592. Neither gains nor loses a single 3 dB pass. With either choice the misses across A and B are as follows. Depth uses the F871 peak on the same elevation and polarization cut.

|Basis|0–10 dB down|10–20|20–30|Total / 864|Right design signs / 296|Change misses / 296|
|---|---:|---:|---:|---:|---:|---:|
|[T12](paired_T12.png)|4|20|4|28|296|0|
|[G12](paired_G12.png)|4|12|8|24|296|4|
|[L12](paired_L12.png)|24|44|16|84|288|44|

At **20°/+60° HH** on A, L12 gives −60.306517 dBsm at higher order, −60.297561 after cycling and −60.296808 with direct junctions. The two changes are +0.008956 and +0.009709 dB from a level 33.247 dB down. F871 gives −37.129 dBsm, 11.797 dB down, leaving a −23.168 dB error even with direct junctions. At the same sample [replacing all self and shared-edge blocks](../R5) moved the answer by −1.502 dB. The isolated junction change has the opposite sign.

F871 uses 87,840 quadrilaterals with 16 span cells. The span increase to 24 and the interior fits at both resolutions give a four-level range of 2.531 dB here. This measures numerical sensitivity and gives no absolute bound. The paired comparison uses the original 296 samples qualified on the two ordinary grids, 74 distinct after symmetry.

[Misses by depth](level_depth.csv) · [Levels by cut](level_cuts.csv) · [Changes by cut](rank_cuts.csv) · [Controls](sensitivity.csv) · [Paired changes](paired.csv.gz)

## Cost and decision

With the saved R2 inputs, inserting the cycle correction cost 0.042 and 0.048 CPU seconds on A and B. Direct junction insertion cost 0.070 and 0.087 seconds. The complete additional three-space sweeps including insertion took 47.94 and 48.23 CPU seconds for cycle, 48.37 and 48.09 for local. Elapsed times ranged from 48.21 to 50.00 seconds. The peaks stayed below 1,288 MiB for these sweeps and below the [shared band build](timing.csv) peaks. Computing all nine corner orders for both rules in R2 took 1.76 CPU seconds per drawing. The direct blocks already existed for R5.

Do not pursue corner cycling as a remedy for the missing return on these drawings. This isolates integration of touching triangles at the junction. The experiment leaves the physical coupling and the junction current space in place, so it cannot establish that the junction itself is unimportant.
