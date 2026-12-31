# R4 · Does the fin comparison transfer to a conical nose at 10 GHz?

**On the cone the two coupled meshes agree in direction on 144 eligible oblique changes and are wrong together on 12, including a case where their predicted changes differ by only 0.036 dB.**

[PO and GHOST on A](A_tab.png) · [B](B_tab.png) · [Change](change_tab.png) · [Coupled trials on A](A_coupled.png) · [B](B_coupled.png) · [Change](change_coupled.png)

Run `bash PO_REVIEW_14/R4/run.sh` from the review checkout to repeat all eight trials against the saved R3 controls. Use `python -B PO_REVIEW_14/R4/check.py` to verify the saved levels, timing tables and comparisons offline.

## Fixed test

Replace only the 24 inch tangent ogive by a straight cone. Keep the 96 × 8 inch PEC hull, 10 inch taper, four fins and [Round 13 A and B drawings](../../PO_REVIEW_13/R5). A begins at 12° with a 76.2 mm span and 5 mm tip thickness. B begins at 19° with a 93.13 mm span, 4 mm tip thickness and 5.29 mm tangential tip offset. Both have roots between 50.8 and 203.2 mm. B also changes the sweep. The cone tests transfer to another forebody. The two fin designs and their common junction region were already studied on the ogive.

The nose points along +z. At 10 GHz sample 0° to 355° in 5° increments from +x toward +y, elevations −60°, 0° and +60° from the waterline, VV and HH. Keep all 432 results for each drawing. Fourfold symmetry gives 108 distinct combinations, including 72 oblique. The tab runs all 432. Its small asymmetries remain in the data. The numerical solvers repeat by symmetry. Each level is 10 log₁₀(4π |F|²) dBsm with F in meters. Differences subtract F871. Depth is below the F871 peak over azimuth at that elevation and polarization for the same drawing and field. Design-change depth uses B. A miss requires an absolute error strictly over 3 dB before rounding.

- [R3](../R3) provides the whole-surface controls. F871 uses 871 meridian intervals × 96 angular cells, 32 chord cells, 16 span cells and one through the thickness. S24 increases only the span to 24. The grids have 87,840 and 89,952 panels respectively. Both share 264 connected root edges, wall discretization and integration rules. Their absolute error is unknown.
- The [unchanged tab](https://github.com/14cole/20261028_GRIM/tree/153e3a44f76f37cbc9c5ed317077da4fc6289f6e) uses automatic bounces on 14,752 triangles for A and 15,072 for B. The [observer](tabs.py) checks that **Solve the round body with GHOST** gives the same complex PO fin increment, within 2 × 10⁻¹² m. It subtracts PO of the extracted bare body from PO of the whole vehicle and adds GHOST of the extracted body.
- The [coupled trials](candidate.py) retain [Round 13's settings](../../PO_REVIEW_13/R8). T and F divide the fins along opposite diagonals while leaving wall diagonals alone. The band from 38.1 to 215.9 mm has 18 chord cells, three through the thickness and 168 root edges. A uses nine span cells and B eleven. The two round ends use the GHOST operators from the review checkout with 733 meridian intervals. The reported fields use orders through ±40. Each run also saves the ±32 cutoff.

Codex built the whole-surface and coupled calculations outside GRIM. Both use the electric field integral equation. Their agreement can miss a shared error. These are comparisons of calculations, with no measured uncertainty.

[Every level and signed difference](levels.csv.gz) · [Counts](methods.csv) · [By elevation and polarization](cuts.csv) · [Depth](depth.csv) · [Design changes](change.csv) · [Ranking](design.csv) · [Ranking by cut](design_cuts.csv) · [Ranking by depth](design_depth.csv)

[Bare A](A_bare.png) · [Bare B](B_bare.png) · [Fin contribution on A](A_increment.png) · [B](B_increment.png) · [Component levels](parts.csv.gz) · [Counts](part_counts.csv) · [Depth](part_depth.csv)

## Selecting comparisons

Keep the [previous selection](../../PO_REVIEW_13/R8). Require the F871 and S24 total levels to agree within 0.5 dB for each design. Subtract the A level from B in dB, separately for F871 and S24. The pair is **eligible** when both changes exceed +0.5 dB or both are below −0.5 dB. No prediction enters that selection. The points on the design plots mark eligible samples. The size error subtracts the F871 change from the predicted change.

The additional `joint` test checks the 0.5 dB span criterion on the bare response and complex total minus bare, as well as the total. The bare calculation is shared by the two spans. The `both` test also requires the complex changes in each field to be no more than 1 − 10⁻⁰·⁰²⁵ of the corresponding F871 magnitude, about 5.59%. For design comparisons, `cross` requires both designs to pass these tests and all four combinations of A and B spans to retain the change direction and the 0.5 dB floor. The cone lacks the extra mesh and integration controls available for A on the ogive. Compare the two noses on matched span tests only.

## Does agreement predict a ranking?

The previous [ogive check](../../PO_REVIEW_13/R8) had no jointly wrong directions among 120 agreements on 188 eligible oblique samples. On the cone, the 184 eligible samples represent 46 distinct cases. In the table the four method columns give correct directions / size errors over 3 dB. The last column gives T and F direction agreements / jointly wrong directions.

|Cone sample|Count|PO|GHOST option|T|F|Agree / wrong|
|---|---:|---:|---:|---:|---:|---:|
|Broadside, eligible|76|68 / 0|68 / 0|76 / 0|76 / 0|76 / 0|
|Oblique, all|288|204 / 172|208 / 182|244 / 76|204 / 188|208 / 24|
|Oblique, eligible|184|132 / 112|136 / 120|168 / 52|136 / 124|144 / 12|
|Oblique, adding joint test|144|112 / 88|116 / 92|132 / 44|108 / 96|112 / 8|
|Oblique, adding complex and cross tests|96|76 / 52|76 / 56|84 / 36|68 / 68|72 / 8|

Both coupled meshes get all 96 eligible oblique VV signs right. For HH, eight joint errors occur at −60° and four at +60°. Requiring both predictions to exceed 0.5 dB in magnitude retains 140 agreements, eight jointly wrong. Even without any reference selection, of 180 oblique samples meeting this prediction rule, 12 have the wrong sign against F871. With the original eligible set, 40 of 144 agreements miss the size by over 3 dB for T and 92 for F.

The 148 oblique samples eligible on both hulls have identical reference directions of change on the two hulls. All 12 joint errors on the cone occur among them. This test exposes three distinct prediction failures. It gives no evidence of tracking a reliable reversal between hulls.

|10 GHz HH, azimuth / elevation|F871 A → B dBsm|Depth A / B dB|F871 / S24 change dB|T change (error) dB|F change (error) dB|
|---|---:|---:|---:|---:|---:|
|35° / +60°|−30.402 → −34.593|7.568 / 10.236|−4.192 / −4.238|+2.154 (+6.346)|+2.190 (+6.382)|
|75° / −60°|−22.758 → −20.666|1.465 / 3.451|+2.092 / +2.275|−0.003 (−2.095)|−3.736 (−5.828)|
|85° / −60°|−23.141 → −21.760|1.848 / 4.545|+1.381 / +1.325|−2.187 (−3.568)|−8.702 (−10.082)|

At 35° the span ranges are 0.372 and 0.418 dB. T gives −36.331 → −34.177 dBsm and F gives −24.498 → −22.308. The changes nearly coincide while the levels differ substantially. This case fails the joint test. At 85° the span ranges are 0.072 and 0.128 dB. All four span pairings give +1.252 to +1.453 dB. The two tab methods also get the sign wrong there. A rule that accepts the direction whenever the coupled predictions agree fails on this hull.

## Whole-vehicle levels

The four method columns count misses against F871. Flip counts levels that change by over 3 dB between T and F. Stable means the span test on the total alone.

|Selection|Samples|PO|GHOST option|T|F|Flip|Largest flip dB|
|---|---:|---:|---:|---:|---:|---:|---:|
|A, all|432|128|128|80|176|168|30.990|
|A, stable|420|124|120|72|164|160|30.990|
|A, joint|392|112|112|68|152|148|30.990|
|A, both|364|100|100|60|132|124|30.990|
|B, all|432|164|130|0|108|92|15.179|
|B, stable|384|128|94|0|68|52|15.179|
|B, joint|364|116|88|0|56|48|15.179|
|B, both|308|96|68|0|48|40|15.179|

**B is an unusually good result for T.** Every B sample is within 1.606 dB of F871 and 2.162 dB of S24. On A at 0°/+60° HH, 10.185 dB down, the two span controls give −33.020 and −32.913 dBsm. T gives −53.127 (−20.108 dB) and F gives −22.137 (+10.883 dB). On B at 20°/+60° HH, 11.333 dB down, the span controls give −35.691 and −35.331 dBsm. T gives −34.693 (+0.999 dB) and F gives −19.513 (+16.178 dB). Both examples pass the level and complex tests on all three fields. Increasing the end cutoff from ±32 to ±40 moves no level by more than 0.0063 dB.

|All samples by depth|Count|PO misses|GHOST option|T|F|
|---|---:|---:|---:|---:|---:|
|A, under 10 dB|364|104|88|40|124|
|A, 10 to under 20 dB|68|24|40|40|52|
|B, under 10 dB|336|100|66|0|52|
|B, 10 to under 20 dB|88|56|56|0|48|
|B, 20 to under 30 dB|8|8|8|0|8|

On the 420 stable A levels, relative to PO, the option gains 36 passes and loses 32. T gains 92 and loses 40. F gains 56 and loses 96. On the 384 stable B levels, the option gains 34 and loses none, T gains 128 and loses none, F gains 96 and loses 36. The option still shares PO's 184 misses in the fin increment out of 288 oblique samples on each drawing. B's maximum quarter-turn changes are 1.145 dB for PO and 1.308 dB for the option. The [Round 13 joint correction](../../PO_REVIEW_13/R6) is absent from these tests.

## Is the common bare calculation decisive?

Both [extracted profiles](profiles.csv) follow the cone, cylinder and taper at their sampled axial positions to within 10⁻¹⁰ m. The bare GHOST responses agree between drawings within 9.74 × 10⁻¹⁰ m. Against F871's bare wall the GHOST differences at −60°, 0° and +60° are +0.278, −0.001 and +0.532 dB in VV and +0.017, +0.110 and +1.018 dB in HH. The largest phase difference is 4.45°. These are six distinct cases.

For a [sensitivity check](stress.py), use A's GHOST bare field on both drawings and add each whole-surface solver's own complex fin increment. This keeps the fin response and the original selection fixed. The alternative field is assembled algebraically. Its bare term also appears in the tab option, so no independent accuracy claim follows from agreement with it.

[Substitution on A](A_stress.png) · [Substitution on B](B_stress.png) · [Signed changes](stress.csv) · [Counts](stress_counts.csv)

The substitution retains the change direction on all 184 eligible oblique samples on both grids. Reapplying the 0.5 dB criteria retains 180, including all 12 jointly wrong samples. The largest change in the predicted reference difference on the eligible set is 1.555 dB for F871. T remains within 2.629 dB of the substituted F871 level everywhere on B. A change in the bare term of this size does not explain the failures.

## Cost and decision

[Timing and memory](timing.csv) list single-worker processes under shared Linux load. The coupled runs include both cutoffs. A uses 7,632 band triangles and 11,544 band currents. B uses 8,304 and 12,552.

|Method|A CPU seconds / peak MiB|B CPU seconds / peak MiB|
|---|---:|---:|
|PO|6.05 / 217|6.17 / 213|
|GHOST option|117.36 / 1,355|112.07 / 1,353|
|T|315.07 / 2,984|380.54 / 3,973|
|F|310.49 / 2,971|358.49 / 3,952|

T adds about 309 CPU seconds and 2,767 MiB on A and 374 seconds and 3,760 MiB on B relative to PO. Early option attempts on A encountered GHOST memory admission or compressed reload limits during concurrent disk-intensive solves. Both reported runs completed under default memory settings once the other workloads subsided. The repeat command runs the trials sequentially.

T deserves further testing because it gains passes on both hulls. Its success on B cannot certify the change from A. Retain the 35° and 85° HH cases as regression tests of any proposed ranking rule.
