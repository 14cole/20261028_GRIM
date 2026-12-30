# R8 · Desktop cost of the coupled 10 GHz reference

**Band 7 needed 3.652 GB and 6.65 CPU minutes on the 96 × 8 inch vehicle, yet 60 of 432 levels still changed by over 3 dB from band 6, so available memory alone cannot settle the reference.**

[Measured and projected costs](projection.csv) · [Dimensions](geometry.csv) · [32 and 64 GB crossings](budgets.csv) · [Every level and signed change](levels.csv) · [Depth by cut](depth.csv) · [R2 reference study](../R2)

## Decision

For this drawing at 10 GHz I would plan around **g12 on 32 GB and g15 on 64 GB**. First measure g8 (projected 5.38 GB and 11.75 CPU minutes) to check scaling before committing to a larger run. These are the last meshes with meaningful room for an extra square matrix under a budget of 80% of installed RAM. The 20% allowance for the OS and other applications is a planning choice. RAM is in decimal GB. Using all installed RAM gives the comparison in the second and fourth rows.

|Installed|Budget|Last g in central estimate|Band triangles|Peak GB|Next g, GB|CPU minutes, central / stress|Last g with extra matrix|
|---:|---:|---:|---:|---:|---:|---:|---:|
|32|25.6|13|31,456|23.325|30.554|79.9 / 358.1|13|
|32|32.0|14|36,176|30.554|38.731|108.2 / 539.6|13|
|64|51.2|16|47,104|51.150|65.403|194.8 / 1,173.9|15|
|64|64.0|16|47,104|51.150|65.403|194.8 / 1,173.9|16|

At g13 one extra matrix raises the estimate to 25.571 GB, leaving 29 MB in a 25.6 GB budget. At g16 the central estimate itself leaves just 50 MB below 51.2 GB. At g12 and g15 the respective central estimates are 17.044 GB and 38.731 GB, with 56.3 and 141.6 CPU minutes. Even one whole extra matrix on top of the stress case keeps these two below 18.7 and 42.6 GB. These are extrapolations from one smaller mesh family. There is no measured desktop ceiling or certified maximum frequency here.

![Measured runs and extrapolated memory and CPU](capacity.png)

## What ran

Codex built the [external mixed solver](../../PO_REVIEW_7/R4/direct_sector.py) using GHOST round-surface operators. The solver is outside GRIM. A triangular PEC band around four swept fins exchanges current with two modal body sections. The round-body option in PO does not run this solver. The body points along +z. Band parameter g gives 16g circumferential intervals and 3g rows along each root. [R2](../R2/solve.py) supplied the three actual high quadrature solves on the same geometry, fixed seams at 38.1 and 215.9 mm, 733 meridian intervals (p16), modes −40 through +40, with an intermediate solution through ±32. Azimuth 0° through 355° in 5° steps runs from +x toward +y. Elevations are −60°, 0° and +60° from the waterline, VV and HH. The four 90° sectors repeat 108 distinct samples.

|Band g|Triangles|Total currents / sector|Unique source points|Peak GB|CPU s|Elapsed s|Predicted GB / CPU s|
|---:|---:|---:|---:|---:|---:|---:|---:|
|5|4,896|7,424 / 1,856|3,096|2.219|173.63|307.48|2.219 / 172.66|
|6|6,864|10,392 / 2,598|4,434|2.923|274.11|591.81|2.973 / 276.01|
|7|8,992|13,600 / 3,400|5,454|3.652|399.23|929.23|3.790 / 424.11|

One worker per solve on a shared Linux AMD EPYC 9V74 host. Timings start before meshing and stop after solving at order 40. Memory uses the process high-water mark. CPU minutes estimate work at this machine's speed. The elapsed seconds include contention. The runs were not desktop benchmarks.

I calibrated with g5 and g6 only. I had seen an intermediate log for g7 through table construction when choosing the model. I fixed the g7 predictions before the final time and peak were available. They were 3.77% high on memory and 6.23% high on CPU. This single check covers a modest increase in size and does not validate the large extrapolations. At g16 each sector already has 5.2 times as many currents as g7.

## How the estimates were made

I rebuilt the R2 meshes from g5 through g19. For g8 and higher I stopped after counting the signed current orbits, finding distinct source points and [testing the compressed row basis](../../PO_REVIEW_7/R4/compress.py). The sampled kernel audit stayed below 9 × 10⁻¹⁴. The starting angle of the first sector moved from −33° to −33.137° on g7, g12 and g18 to avoid ties without rotating the model. No dense solves or accuracy claims for g8 and higher.

**Memory.** Let S be currents in one sector, T the band triangle count, Q the number of distinct source points, and H = 1,470 the combined end dimension before pole constraints. One complex square matrix needs D = 16 S² bytes. A coupling matrix needs P = 16 H S. Each of R table rows needs 16 × 42 × Q bytes. The central model uses R = 408 as on both calibration runs. The actual counted rows across all grids range from 407 through 409. A stress case takes the largest available interpolation rank, or R = 480.

* During projection, four incoming blocks and four output blocks can overlap. A temporary product adds one more. The [original stage logs](stages.csv) show 542, 996 and 1,658 MiB after projection, within 0.075 GB of 9D. I budget 10D for this stage.
* In the coupled solve I budget six squares, four coupling arrays and the stored kernel table. The central estimate takes the larger of this sum and 10D, then adds 0.865 GB, the largest positive residual from g5 and g6. The extra-copy test adds another D to the stress case. Beyond g11 the early projection dominates both estimates. Increasing table rank alone no longer changes the forecast.
* For context the live arrays column counts only the larger of 8D and five squares plus the table at the observed rank. It omits working space. An allocation estimate cannot guarantee that a process fits physical RAM.

**CPU.** The assembly estimate scales with T² at the mean observed rate for g5 and g6. The remaining seconds fit a constant plus a multiple of `41 (H² S + H S²) + 8 S³ / 3`. This approximates 41 paired modal eliminations and four sector factorizations at each of two checkpoints. The constant absorbs fixed-end work. As a stress case I use the larger of the central estimate and the slower assembly rate plus the entire g6 postassembly time scaled as S³. This deliberately overstates growth of fixed work. Neither estimate is a confidence limit. Paging, storage for streamed operators, thermal throttling and different BLAS libraries can change the result.

## Why I would keep checking the field

[Band levels and signed differences](band.png) compare g5 and g7 to g6 with the two end meshes unchanged. At 10 GHz, 65° azimuth, 0° elevation, HH, g6 gives +17.003 dBsm and g7 gives +17.025 (+0.022 dB), 2.505 dB below the g6 peak. The three-mesh range is 0.022 dB. At 45°, +60°, HH, g6 gives −38.668 dBsm and g7 gives −27.077 (+11.591 dB), 15.872 dB down. The range is 11.591 dB. Depth is relative to the g6 peak for the same elevation and polarization. These ranges measure sensitivity to band density alone. Common bias and absolute uncertainty remain unknown. See [R2](../R2) for the wider reference checks and the tab comparison.

|Depth in dB|Samples|g5 vs g6 over 3 dB|g7 vs g6 over 3 dB|
|---|---:|---:|---:|
|0 to <10|376|96|32|
|10 to <20|52|32|24|
|20 to <30|4|0|4|

All 60 g7 differences over 3 dB are oblique. The longest band edge shrinks from 14.048 mm at g7 to only 12.991 mm at g19. The fixed 12.7 mm axial spacing from a root end to its seam persists. Increasing g alone cannot refine that interval.

## Repeat

Run `bash PO_REVIEW_8/R8/run.sh` from the review checkout on Linux. It rebuilds the counted meshes and compression checks, uses the three stored R2 runs and regenerates costs and plots. To repeat the dense solves first use `bash PO_REVIEW_8/R2/run.sh`. The original rounded stage logs are retained separately. Offline verification of saved arrays and thresholds uses `python -B PO_REVIEW_8/R8/check.py` with NumPy and pandas.
