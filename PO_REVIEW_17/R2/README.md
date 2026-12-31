# R2 · Direct integration on both half-taper drawings

**Higher quadrature improved all 26,208 self blocks and all 336 wall–fin contacts, but cycling the starting corner of a single A fin triangle changed its junction discrepancy from 132.637 to 0.943 parts per million.**

[All 65,328 blocks](blocks.csv.gz) · [Summary by surface](summary.csv) · [Every junction](junctions.csv) · [Corner order](cyclic.csv.gz) · [Sector checks](sector.csv)

Run `bash PO_REVIEW_17/R2/run.sh` from the review checkout. To check the archived results without rebuilding, run `python -B PO_REVIEW_17/R2/check.py`. Codex built the trial kernel and the direct integration reference outside GRIM. This test applies before illumination. The same matrix serves every azimuth, elevation and polarization. Levels, peak depths and 3 dB counts require a field solve.

## Where the integration moves

Use the [two 96 × 8 inch PEC four-fin ogives](../../PO_REVIEW_16/R5) at 10 GHz. The wall rises from radius 5R/6 at the base to R = 101.6 mm at z = 254 mm. On both drawings each 3.75° wide root runs from z = 50.8 to 203.2 mm. Drawing A starts at 12° with 76.2 mm nominal span and 5 mm tip thickness. B starts at 19° and changes the sweep, span to 93.13 mm, tip thickness to 4 mm and tangential tip offset to 5.29 mm.

The band has 4,176 wall and 8,928 fin triangles on each drawing. Each fin has 18 chord, 12 span and three thickness cells, with four triangles per surface patch. Of 19,752 edge fluxes, 19,560 connect two triangles and 192 meet the band boundaries. Each of the four junctions has 18 edges on each long side and three across each end. Counts include all four physical copies.

The table gives the complex Frobenius norm of each unsigned 3 × 3 trial block minus the direct block, divided by the direct block norm, in parts per million (ppm). Each row covers every block in its class. Junctions are a subset of shared edges. The last column gives the zero-based triangle IDs and axial location of the largest higher-rule discrepancy. Locations use the centroid for a self block and shared-edge midpoint otherwise.

|Drawing|Class|Count|Median base → higher, ppm|Maximum base → higher, ppm|Worse|Worst higher, IDs and z in mm|
|---|---|---:|---:|---:|---:|---|
|A|Self|13,104|525.251 → 308.581|1,345.088 → 817.498|0|4319, fin face, 197.200|
|A|Shared edge|19,560|41.952 → 14.960|274.279 → 143.501|192|6545/6715, two fin faces, 189.971|
|A|Junction|168|44.758 → 22.010|257.277 → 132.637|0|1037/6547, 198.967|
|B|Self|13,104|622.727 → 367.108|1,307.991 → 784.843|0|701, wall, 200.378|
|B|Shared edge|19,560|42.627 → 15.043|197.164 → 101.581|336|2081/8779, junction, 198.967|
|B|Junction|168|49.596 → 24.178|197.164 → 101.581|0|2081/8779, 198.967|

The worst shared-edge pair lies on the fin face on A and at the root on B. All 192 A regressions and 328 B regressions join broad-face triangles. The other eight join B face and tip triangles. Every regression stays below 11.762 ppm at higher order. A triangle that touches a root can also share a different edge. The data distinguish those contacts with `incident_root` and `junction`.

![Maximum higher-order shared-edge discrepancy per broad-face triangle on the first fin](faces.png)

## Moving the starting corner

For every wall–fin pair, cycle the wall and fin corners independently through their three possible starts. Preserve winding and restore all rows and columns to the original order before comparing. This leaves the exact integral unchanged. The tensor integration rule can place different nodes near the shared edge. Raising the rule helped in all 3,024 like-for-like comparisons.

Over the nine orders, the median across junctions of each pair's largest divided by smallest higher-rule discrepancy was 23.55 on A and 19.15 on B. A pair 1037/6547 at 100.125° had the largest ratio, 140.69. B pair 1114/6526 had a range of 1.284 to 86.275 ppm, a factor of 67.19. Here azimuth locates a surface point from +x toward +y.

Use a single uniform change for a field sensitivity test. Keep the wall order and start the fin at its second corner, giving the order [1, 2, 0]. The two long sides have 72 contacts apiece per drawing.

|Drawing|Lower azimuth median, ppm|Higher azimuth median, ppm|Worst of 168, ppm|Worse after shift|
|---|---:|---:|---:|---:|
|A|94.580 → 6.333|19.240 → 11.318|132.637 → 22.147|20|
|B|77.018 → 10.567|22.130 → 6.441|101.581 → 16.959|12|

The largest block movement under this shift was 132.877 ppm on A and 95.740 ppm on B relative to each direct block. A large ratio between two small residuals alone says little about the scattered field. The shift worsened some pairs on both drawings. Use direct blocks as the local control when testing propagation.

![Axial traces for both long sides and all nine starting-corner combinations](cyclic.png)

[Corner statistics by side](cyclic_summary.csv) · [All cyclic trials](cyclic.csv.gz)

## Reference and checks

* [The trial rules](rules.csv) use 7 and 12 points at centroid separations at least 2.6 times the sum of the two enclosing radii about the centroids. Below that ratio they use 5 × 5 and 6 × 6 points per triangle. Below 1.15 they also subtract the static term and use analytic inner moments with 12 × 12 and 16 × 16 outer integration. Monomial tests passed through degrees 5 and 6, 8 and 10, and 22 and 30 respectively.
* [The direct integrators](../../PO_REVIEW_16/R2/integration.md) integrate the full outgoing kernel. On a triangle paired with itself they integrate the common translation analytically in barycentric difference coordinates. For a shared edge they transform the singularity to a boundary and evaluate the radial moments separately. Every consecutive-order discrepancy at termination was below 1.0 × 10⁻⁹ relative. Self orders reached 144. Edge orders reached 81 angular and 18 radial on A, 122 and 20 on B.
* [The 76 probes](samples.csv) include wall, wall–fin and fin pairs, a shared vertex, disjoint neighbors and controls straddling both cutoffs. Higher order helped all 76. The largest final direct order change was below 1.651 × 10⁻⁹. Coverage for vertex-only and disjoint pairs is sampled.
* [The stress test](stress.csv) repeats 20 distinct pairs per drawing including the worst higher-rule discrepancies by surface, slow convergence and the worst junction order change. Reverse the panel order and shared-edge direction, translate and rotate the pair, then evaluate at order 240 for self blocks and 144 for shared edges with explicit radial evaluation. The largest discrepancy from the archived direct result was 1.60 × 10⁻¹³ relative. These checks estimate numerical repeatability on fixed triangles. They give no absolute bound on the field or mesh error.

[The sector audit](orientation.py) recovered every signed edge from triangle winding. It matched a 90° rotation of both endpoints in either direction to recover 4,938 four-edge orbits. The largest endpoint pair mismatch was 4.88 × 10⁻¹⁴ m. All signs, sector weights and columns matched the original generator.

For each drawing and rule, assemble the direct correction with both edge signs and insert the transpose for a reversed pair. Its action on three complex test vectors agreed with a direct local sum within 1.87 × 10⁻¹⁶ relative. Independently fold one row per orbit against the four phases. Across [16 sector comparisons](sector.csv) this agreed with explicit projection within 3.91 × 10⁻¹². Recombining those folded operators reproduced the full action within 6.06 × 10⁻¹² and the 168 junction rows within 2.20 × 10⁻¹². Those rows account for 1.064% on A and 0.991% on B of the **squared** Frobenius norm of the higher-rule correction. This measures matrix changes before the solve. The checks found no defect in the sign or sector mapping.

## Reuse and cost

The [A](A) and [B](B) directories contain the mesh, quadrature tables, sector transforms and local matrices. The complex arrays store unsigned entries in original opposite-corner order. Triangle and pair indices are zero-based.

* `self_blocks.npz` stores `terms` in the order base, higher, penultimate direct and final direct. `edge_blocks.npz` stores higher, penultimate direct and final direct with `pairs`. `base_edges.npz` holds the corresponding base blocks.
* In [A/cyclic.npz](A/cyclic.npz) and [B/cyclic.npz](B/cyclic.npz), `pairs` gives 168 (wall, fin) triangle IDs and `index` gives each pair's row in `edge_blocks.npz`. The axes of `blocks` are rule (0 base, 1 higher), pair, wall shift, fin shift, wall corner and fin corner. `blocks[1,:,0,0]` matches `edge_blocks.npz` at `terms[0,index]` within 10⁻¹⁵ in absolute block norm. The isolated change is `blocks[1,:,0,1] - blocks[1,:,0,0]`. Apply both edge signs and use the ordinary transpose in reverse order.
* [Measured on one thread](timing.csv), computing the self and shared-edge archives took 51.08 CPU seconds and 51.49 elapsed on A, 57.46 CPU seconds and 69.41 elapsed on B. Peak process memory for those stages was 74.37 MiB. The separate base edge pass added 5.60 and 6.25 CPU seconds. All nine junction orders for both rules added 1.76 CPU seconds per drawing. These stage timers exclude compilation, geometry generation, auxiliary tests, dense assembly and field solutions.

The rebuild uses Bash, Git, g++ with C++17, Python, NumPy, SciPy, pandas and Matplotlib on Linux. [The geometry driver](extract.py) stops the [Round 16 generator](../../PO_REVIEW_16/R1/assemble.py) before dense assembly, checks the edge map and compares the regenerated coordinates and rules with the stored mesh. [The build](build.sh) reuses the [pinned external kernels](../../PO_REVIEW_3/R1/prepare.sh) and [Round 16 direct code](../../PO_REVIEW_16/R2) in scratch. It needs no Round 17 field results.
