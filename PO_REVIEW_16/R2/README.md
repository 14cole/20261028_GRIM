# R2 · How much does integration change the coupled answer?

**At 10 GHz on the same twelve-cell fin surface, changing the integration alone moves 100 of 432 levels by more than 3 dB for the original diagonal basis T, while L and G keep every pass and miss against F871.**

[Original diagonal T](T.png) · [Circulation L](L.png) · [Charge slopes G](G.png) · [Reversed diagonal F](F.png)

Run `bash PO_REVIEW_16/R2/run.sh` from the review checkout to build both operators, evaluate the direct integrals and solve the four spaces. This uses one CPU thread and about 3.3 GB of scratch for the two sets of sector matrices and drives. Run `python -B PO_REVIEW_16/R2/check.py` to verify the stored results without assembling the operators.

## Does integration change the 3 dB verdict?

Entries in the first five numeric columns count misses out of 432 versus F871. “Both” replaces each triangle's self term and every interaction across a shared edge. The remaining columns describe Higher with both replacements. Gains and losses compare to Base. The screened set requires all eight comparison levels to span at most 0.5 dB.

|Basis|Base|Higher|Higher + self|Base + both|Higher + both|Gained / lost|0–10 dB down / 372|10–20 dB down / 60|Screened / 292|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|T12|208|192|180|184|176|36 / 4|120|56|72|
|L12|24|24|24|24|24|0 / 0|0|24|0|
|G12|36|36|36|36|36|0 / 0|16|20|8|
|F12|112|108|108|108|108|4 / 0|68|40|44|

For L12, all five integration choices miss the same six distinct looks repeated by symmetry. All are 10 to 20 dB down. With Higher plus both replacements, 16 of these 24 miss every one of the eight controls. Taking the union across controls gives 32 misses. On the 292 screened samples every L12 calculation stays within 3 dB of each control. Changing integration improves the L12 count against S24 from 28 to 24 but worsens it against the F871 interior-field check from 16 to 20.

**Decision.** Keep the direct integrals as a numerical check for the external solver. The benefit depends on the basis. T12 gains 36 passes and loses four, still missing 176. L12 gains no passes against F871. The small sensitivity of L12 supports repeating the current-space test on another body. This one drawing cannot establish transfer or a general correction.

## Where the difference enters

[Independent integrals](integration.md) cover all 13,104 self pairs and all 19,560 pairs sharing an edge. They use different coordinates and the full outgoing kernel. The finer of two successive direct orders changes each complex 3 × 3 block by less than 10⁻⁹ in relative Frobenius norm. That is a local repeatability check.

|Pair|Count|Median Base error|Median Higher error|Worst Base error|Worst Higher error|Closer with Higher|
|---|---:|---:|---:|---:|---:|---:|
|Self|13,104|0.05385%|0.03169%|0.13211%|0.08040%|13,104|
|Shared edge|19,560|0.0043%|0.0015%|0.0267%|0.0141%|19,076|
|Of those, across a fin root|168|0.0047%|0.0023%|0.0259%|0.0134%|168|

Higher is closer on all 38 geometry-selected samples, including both sides of both distance cutoffs. The exhaustive pass finds 484 shared-edge blocks where the error increases. Small local improvements need not produce a better whole-vehicle return.

Each cell below gives the count moving over 3 dB and the largest absolute movement in dB. These compare two solutions directly, independently of F871.

|Integration change|T12|L12|G12|F12|
|---|---:|---:|---:|---:|
|Base → Higher|24 / 7.2495|0 / 0.3071|0 / 0.2027|0 / 0.5621|
|Higher → Higher + self|36 / 6.2746|0 / 0.2077|0 / 0.2166|0 / 0.4781|
|Higher + self → Higher + both|0 / 0.4429|0 / 0.0200|0 / 0.0129|0 / 0.0169|
|Base → Base + both|128 / 14.5107|0 / 0.4177|0 / 0.4668|0 / 1.1303|
|Base → Higher + both|100 / 10.0241|0 / 0.5348|0 / 0.3779|0 / 1.0571|
|Base + both → Higher + both|8 / 4.4866|0 / 0.1635|0 / 0.2912|0 / 0.1778|

With Higher fixed, replacing the self blocks moves 36 T12 levels by over 3 dB. Then replacing every shared-edge block changes no level by even 0.45 dB, though four T12 samples cross into the F871 tolerance. After the same self and shared-edge blocks enter both matrices, eight T12 samples still change by more than 3 dB. They are 40° and 50° azimuth at +60° HH and their quarter turns. Both eight-control ranges are below 0.42 dB. The remaining integration differences involve pairs sharing one vertex or none. Blaming the root edge terms alone would miss this sensitivity.

## Examples at 10 GHz

The final column uses Higher with both direct substitutions. All levels, signed differences and numerical ranges appear in [the full table](levels.csv.gz).

|Look|Basis|F871 dBsm|Down dB|Eight-control range dB|Base dBsm|Higher dBsm|Higher + self dBsm|Base + both dBsm|Higher + both dBsm|Final − F871 dB|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|50° / +60° HH|T12|-29.062|6.078|0.120|-33.533|-37.521|-43.795|-48.044|-43.557|-14.496|
|45° / -60° HH|T12|-23.308|1.952|0.066|-19.181|-20.303|-24.837|-27.589|-25.280|-1.972|
|80° / +60° HH|L12|-33.252|10.268|0.859|-40.585|-40.278|-40.071|-40.168|-40.051|-6.799|
|20° / -60° HH|L12|-34.441|13.085|0.789|-38.120|-38.050|-38.165|-38.341|-38.178|-3.737|
|55° / +60° HH|G12|-22.984|0.000|0.362|-23.547|-23.584|-23.617|-23.611|-23.620|-0.636|
|50° / +60° HH|F12|-29.062|6.078|0.120|-30.429|-30.497|-30.558|-30.573|-30.557|-1.495|

At 50° and +60° HH the independently integrated self and edge terms in Base deepen an already false T12 null by 14.511 dB. On the same look, changing the other interactions to Higher recovers 4.487 dB. The reference differs by only 0.120 dB across the eight controls. F12 on exactly the same surface and final matrix is 1.495 dB below F871.

## Root currents

Shifts compare all 168 complex fluxes between Base and Higher with both substitutions. The comparison with F871 uses the common 18-bin map on each long side. The last column counts level passes where the root difference exceeds half the reference norm.

|Basis|Median root shift|Largest shift|Median F871 root gap, Base → Higher + both|Within 3 dB but over 50% root gap|
|---|---:|---:|---:|---:|
|T12|45.82%|54.53%|367.82% → 277.69%|220 / 256|
|L12|1.41%|4.00%|39.91% → 39.64%|120 / 408|
|G12|4.04%|10.72%|44.62% → 43.23%|156 / 396|
|F12|8.52%|27.71%|92.50% → 88.08%|252 / 324|

The local quadrature changes shift L12 roots relatively little. The final L12 median discrepancy from the whole-vehicle root currents is still 39.64%. Matching levels alone cannot settle the current distribution.

## What changed

Codex built the coupled calculation, independent local integrators and whole-vehicle controls outside GRIM. This test concerns numerical integration in the coupled solver. It identifies no GRIM defect. The tab's GHOST option retains the PO fin increment. Here the triangular band and round ends exchange currents.

Use the closed 96 × 8 inch perfectly conducting [drawing A](../R1/method.md) at **10 GHz**. The body has a 10 inch aft taper, cylindrical section and 24 inch tangent ogive toward +z. Four swept fins start at 12° and repeat every 90°. Each root runs from 50.8 to 203.2 mm from the aft plane. Nominal span is 76.2 mm and tip thickness is 5 mm. The band extends from 38.1 to 215.9 mm. GHOST supplies the two round ends with 733 meridian intervals and orders through ±40.

The [mesh](mesh.npz) has 4,176 wall triangles and 2,232 fin patches divided into four triangles each, giving 13,104 triangles and 19,752 unrestricted band unknowns. Keep 18 chord, 12 span and three thickness cells with 168 connected root fluxes. The same four [current spaces](../../PO_REVIEW_15/R1/methods.md) apply to every matrix. T and F impose opposite parent diagonal bases. L adds one circulation per patch to the boundary interpolation and G adds two slopes in integrated charge. T, F and L have 13,056 unknowns each, G has 15,288.

|Field archive|Band integration|
|---|---|
|[Base](../../PO_REVIEW_15/R1/A_S.npz)|The original orders on the twelve-cell surface|
|[Higher](A_S.npz)|Raise all three triangle integration orders on that exact surface|
|[Higher + self](self.npz)|On Higher replace every self block by a separate direct integral|
|[Base + self and edges](base_touching.npz)|On Base replace all self and shared-edge blocks|
|[Higher + self and edges](touching.npz)|On Higher make the identical replacements|

The [derivation and checks](integration.md) explain the direct integrals and their substitution. Neither the drive nor the treatment of the round ends changes. After identical substitutions on Base and Higher only interactions sharing one vertex or none differ. Every calculation solves for complex fields and root currents again.

## Comparisons and uncertainty

Azimuth runs from +x toward +y, 0° to 355° by 5°. Elevations −60°, 0° and +60° count up from the waterline. The 432 VV and HH samples include all weak levels. Fourfold repetition leaves 108 distinct samples. For amplitude E in meters the level is 10 log₁₀(4π |E|²) dBsm. The phase origin is at the aft plane.

[F871](../../PO_REVIEW_12/R2) uses 87,840 quadrilaterals, 175,584 unknowns, 264 root fluxes, 96 angular cells, 871 meridian intervals, 32 chord cells, 16 span cells and one cell through the thickness. [S24](../../PO_REVIEW_12/R7) uses 24 span cells. The [eight controls](../../PO_REVIEW_13/R4) vary the meridian, integration, span, chord and thickness. The numerical range is the largest minus smallest level on those eight. F871 and S24 agree within 0.5 dB on 416 samples. All eight fit within 0.5 dB on 292. Requiring that also for the bare and fin-induced levels leaves 168. The files separately include two [interior-field checks](../../PO_REVIEW_15/R5) on F871 and S24. These controls share the electric field formulation and can share errors. There is no measurement or bound on absolute accuracy.

The [levels](levels.csv.gz) give trial minus reference and depth below the F871 peak for each elevation and polarization. A miss requires an absolute difference strictly above 3 dB before rounding. Gains and losses use the same basis on Base. The [paired changes](changes.csv.gz) subtract the first trial from the second and include depth below the first trial's peak. The complex root change divides the norm of the change in the 168 fluxes by their starting norm. Comparisons to the quadrilateral currents use the [common root bins](../R1/method.md). The 18-bin version combines 18 segments on each long side with a single segment on each short end, 152 integrated fluxes across the four fins. No amplitude or phase is fitted.

[Scores](scores.csv) · [By cut](score_cuts.csv) · [By depth](score_depth.csv) · [Integration changes](summary.csv) · [Changes by cut](cuts.csv) · [Changes by depth](depth.csv) · [Local samples](samples.csv) · [Local statistics](local.csv) · [All blocks](blocks.csv.gz) · [Sector check](entries.csv) · [Costs](costs.csv) · [Solve checks](solve.csv)

## Cost and verification

|Run|CPU s|Wall s|Peak MiB|
|---|---:|---:|---:|
|Base, seven spaces|853.9|861.7|4,955.5|
|Repeat base operator only|710.1|739.0|4,956.6|
|Higher, four spaces and export|1102.5|1190.3|4,954.8|
|Self blocks|11.7|11.8|69.2|
|Shared-edge blocks|42.5|48.7|74.1|
|Base edge terms|5.8|7.2|57.2|
|Higher + self, solve|74.5|95.9|1,750.1|
|Base + both, solve|70.4|103.3|1,764.2|
|Higher + both, solve|76.1|100.8|1,764.5|

With all four spaces and no export cost, Base takes an estimated 780.8 CPU seconds, Higher 1,099.6. Raising integration adds 318.8 seconds. Band assembly alone rises from 201.4 to 528.8 seconds. The whole-run peaks differ by less than 1 MiB. With the Higher operator on disk, computing the direct self and shared-edge blocks and solving all four spaces again adds 130.3 CPU seconds and peaks at 1,764.5 MiB in a separate process. The timings include all selected projections in each run and exclude compilation, plot generation and diagnostic replay. Concurrent work affects elapsed time.

Reconstructing the change in 828 entries from the four reduced matrices matches full-mesh local assembly within 9.4 × 10⁻¹³ relative to the norm of that change. The recomputed incident and fixed terms differ by at most 2.21 × 10⁻¹⁴ in relative norm. The largest retested projected equation residual is below 6.0 × 10⁻¹⁴. These checks support attributing the observed changes to integration on this discrete surface. They leave the accuracy of the shared round ends, mixed terms and current discretization open.
