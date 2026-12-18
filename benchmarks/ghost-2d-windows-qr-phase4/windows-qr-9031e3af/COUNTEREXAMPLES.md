# Where the combination fails

[Engineering report](README.md) · [Primary replay](PRIMARY.md) · [Per-column transitions](results/transitions.csv.gz) · [New metric misses](results/new_misses.csv) · [Full channel table](tables/channels.md)

A passing angular check does not certify the approximation of the physical operator. A passing full dense residual check does not by itself certify the field. These three independent tests show both limitations in the unmodified and candidate paths. Each row is a separate four-thread 361-direction, 722-column test. Counts are numbers over the original limits. The last column counts unique failures, so a solution which fails two tests counts once.

| Test | Fit | Angular path | P | E | F | Any |
|---|---|---|---:|---:|---:|---:|
| `coatSkew`, P3, 1 GHz | Weighted | Off | 103 | 0 | 0 | 103 |
| | Weighted | Auto | 103 | 266 | 0 | 279 |
| | Weighted | Support | 103 | 0 | 0 | 103 |
| | Tight | Support | 0 | 0 | 0 | 0 |
| `coatSkewHigh`, P1, 1.35 GHz | Weighted | Off | 0 | 0 | 123 | 123 |
| | Weighted | Auto | 0 | 0 | 123 | 123 |
| | Weighted | Support | 0 | 0 | 123 | 123 |
| | Tight | Support | 0 | 0 | 0 | 0 |
| `coatHigh`, P3, 1 GHz | Weighted | Off | 0 | 361 | 149 | 510 |
| | Weighted | Auto | 0 | 361 | 172 | 510 |
| | Weighted | Support | 0 | 361 | 149 | 510 |
| | Tight | Support | 0 | 361 | 275 | 500 |

## A local physical error survives every angular path

The 4,500-unknown skewed coating has exactly the same 103 HH physical exceedances for weighted off, ordinary auto and support, 129° through 231° inclusive. Support removes the ordinary angular E failures. The worst weighted-support E is 9.451e−13 on HH and both field limits pass. The peak physical error instead occurs at **205° HH**. Sampled validation of the original proposal at this angle gives 4.436e−14.

| At 205° HH | Value |
|---|---:|
| Full physical residual numerator | 2.489005e−11 |
| Normwise denominator | 20.87623471 |
| Physical P | 1.192267e−12 |
| Retained residual on the dense denominator | 1.675e−16 |
| Operator discrepancy on the same denominator | 1.192287e−12 |

This column misses P by about 19%. The discrepancy persists on the direct solve. The HH condition estimate is only 1.45e4. The weighted run requests 7,755,781 shared coefficients and retains 153.5 MiB of operators. Tight needs 10,719,893 and 157.5 MiB. It reduces peak HH physical error to 2.358e−14. [All returned columns](results/columns/coatSkewP3-lu.csv.gz)

**The physical failure is confined to one row.** An independent reconstruction of the first 256-column batch found the entire physical miss set on zero-based system row 2842. It is an excited row. The three original 64-row validation samples all omit it. The separately evaluated dense sample maximum at 205° with weighted support is 4.427e−14. The real solver's combined sampled metric there is 4.436e−14. These are different calculations.

To separate accumulation error from approximation, the package includes the actual failed dense row, its RHS, the returned coefficients and the row determining the dense infinity norm. Evaluating the residual, magnitudes and denominator with 56 and 80 significant decimal digits gives **1.1922628130e−12** for weighted support at 205°. The off and ordinary values are 1.1922664448e−12 and 1.1922810319e−12. The evidence is specific to the stored binary64 inputs. It does not establish the accuracy of the underlying discretization or of every matrix entry. [Row identities](results/row_check/identity.csv) · [Sample reconstruction](results/row_check/sampled.csv) · [Row exceedances](results/row_check/angles.csv) · [Independent decimal sums](results/row_check/decimal.csv)

### One weighted low-rank block accounts for the failed row

The three replays use the same 4,500-row tree with 32 leaves. The leaf containing row 2842 has 140 rows. With 64 validation rows this gives a **98.57%** chance of omitting that specific row in a draw, conditional on this partition and the existing sampler. Its omission in all three original samples is unsurprising. Evaluating it at fixed norms would reveal 103 misses with weighting and none with the other fits. A later uninstrumented timing sample did include this row. It triggered a rebuild. The [instrumented replay](REBUILD.md) matches the resulting field exactly. The rebuilt ordinary solve still exceeds the E limit in 25 directions.

Four disjoint blocks contribute to row 2842. The near block agrees exactly. One 281 × 1,125 far block accounts for nearly the entire action on the weighted solution at 205°. Operator errors are complex, so the component magnitudes need not sum to the magnitude of the total.

| Support fit | HH maximum rank | Block rank | Relative row L₁ error in that block | Block action on P scale | All blocks on P scale |
|---|---:|---:|---:|---:|---:|
| Standard | 33 | 22 | 6.353e−11 | 4.785e−15 | 6.474e−15 |
| Tight | 37 | 24 | 1.065e−11 | 6.602e−16 | 1.039e−15 |
| Weighted | 36 | 24 | 6.080e−10 | 1.194e−12 | 1.192e−12 |

The weighted and tight fits use the same rank in this block. Their actions differ by a factor of about 1,808. Changing the angular basis cannot repair that stored block. Test row-sensitive operator validation separately from angular admission. [All three replays](results/row_check/by_fit.csv) · [Block contributions](results/row_check/slices.csv)

## A field failure passes both dense backward-error checks

At 1.35 GHz the 1,886-unknown skewed, high-contrast P1 coating has 123 VV field misses from 164° to 286° inclusive for each weighted angular path. The largest is 1.25233e−10 at 255°, normalized by the peak dense VV field at 139°. At weighted support the VV maxima of P and E are only 9.12e−14 and 1.24e−13. Even a perfect measurement of those two norms would have released these inaccurate fields. Tight support clears the case with peak VV field error 2.71490e−11.

At one thread the 1.35 GHz weighted result again has 123 VV misses. At four threads the nearby frequency checks below share one 1,886-unknown mesh, with maximum H-matrix rank 43 for weighting. All pass both backward-error limits with weighting and have zero tight-support misses across all three limits. A single fixed rank or operator byte count would miss this difference. The 1.350 and 1.351 GHz weighted operators each use 52.429 MiB in total.

| GHz | Weighted support VV maximum F | Peak at | VV over limit | Weighted off over limit |
|---:|---:|---:|---:|---:|
| 1.300 | 3.45306e−11 | 268° | 0 | 0 |
| 1.340 | 1.60157e−10 | 298° | 41 | 41 |
| 1.349 | 8.03931e−11 | 299° | 0 | 0 |
| 1.350 | 1.25233e−10 | 255° | 123 | 123 |
| 1.351 | 9.93905e−11 | 242° | 0 | 0 |
| 1.360 | 2.00266e−11 | 296° | 0 | 0 |

At 0.62, 1 and 2 GHz the same boundary and material family pass with weighting and support QR. Frequency-dependent meshing can change the number of unknowns. Passing spot checks at the ends of a band provides no bound between them. [1.35 GHz data](results/columns/coatSkewHighf1350-lu.csv.gz)

## Neither improved fit covers the P3 high-contrast case

The 4,536-unknown coating at 1 GHz has relative permittivity 40 − 0.06i. Both improved fits still violate the equilibrated limit in **every HH column** with the patch and with compression off. Weighted support peaks at 2.025e−12 and tight support at 1.803e−12. The retained E maxima are about 1.1e−15. These failures are dominated by the operator approximation.

The VV field results cross in both directions. Of the 149 weighted and 139 tight failures, 84 are common. Weighting loses 65 previously passing angles and clears 55 previously failing ones. Tight support also misses the field limit on 136 HH angles, all already above the equilibrated limit. Weighted support has zero HH field failures. This explains why ten fewer overall misses with tight can coexist with 126 more field misses. It would be unsafe to infer a certified fallback from the ordering of fits. [P3 data](results/columns/coatHighP3-lu.csv.gz)

At one thread the weighted and tight support results retain the same failure counts. Ordinary auto changes slightly. Its weighted HH field count goes from 23 at four threads to 25 at one and tight VV from 139 to 140. All these results include the original 0° and 360° endpoints.

The same geometry at P2 has a weighted-support peak field discrepancy of 9.533e−11 and clears all three limits. Ordinary weighted QR misses F on 18 angles. Results at one polynomial order should not qualify another.

### Seven field decisions on the original 120-subdivision grid depend on the dense reference

The compressed field and coefficient fingerprints for all five relevant paths are invariant across one and four threads. Seven F classifications change at four angles. Five affect the union of the three tests. The remaining two are already outside E. The original threshold is applied separately to the dense references from each budget.

| Angle | Paths with changed F | One-thread F | Four-thread F |
|---|---|---:|---:|
| VV 94° | Tight off | 9.998893e−11 | 1.003272e−10 |
| | Tight support | 9.999764e−11 | 1.003360e−10 |
| VV 156° | Tight off | 1.000182e−10 | 9.987975e−11 |
| | Tight auto | 1.000156e−10 | 9.987713e−11 |
| | Tight support | 1.000209e−10 | 9.988246e−11 |
| HH 76° | Weighted auto | 1.000283e−10 | 9.981427e−11 |
| HH 77° | Weighted auto | 1.002088e−10 | 9.999932e−11 |

Two independent dense replays per thread budget separate the effects. The dense matrices differ at 696,868 VV entries and 672,574 HH entries out of 20,575,296 per matrix. The largest entry change is 3.895e−17. The relative matrix infinity-norm differences are 1.813e−14 VV and 1.671e−14 HH. All tested incident vectors and observation functionals agree exactly.

| Dense reference | Total field change | Matrix contribution | Solve residuals | Output projection |
|---|---:|---:|---:|---:|
| VV 94° | 3.446e−13 | 6.213e−14 | 3.770e−13 | 1.822e−16 |
| VV 156° | 1.548e−13 | 1.778e−14 | 1.660e−13 | 1.273e−15 |
| HH 76° | 2.144e−13 | 2.312e−13 | 2.847e−14 | 1.415e−15 |
| HH 77° | 2.095e−13 | 2.296e−13 | 2.165e−14 | 1.485e−15 |

All entries are magnitudes of complex contributions normalized by the four-thread peak. The dense solve residuals dominate the two VV differences. The tiny assembly changes have more effect in HH. Compensated estimates move both budgets to the same side of the field limit for six of the seven disagreements. HH 77° remains sensitive to assembly. Re-evaluation at 85 decimal digits of stored vectors and selected rows confirms the decomposition. It cannot restore precision absent from the original input matrix or replace the specified dense LU comparator.

For review, compare full signed differences and each arm’s distance from the limit alongside the strict outcomes. The reference effect is far too small to account for the broad P3 failures. [Actual fields and estimates](results/roundoff/fields.csv) · [Reference hashes](results/roundoff/reference.csv) · [Assembly and solve terms](results/roundoff/delta.csv) · [Method](METHOD.md#assessing-reference-sensitivity)

## Five newly failing columns at a smaller P3 size

The first coarsening series uncovered a stronger regression than a change to an individual gate. At **56 subdivisions per side** on both contours of the high-contrast coating (2,184 unknowns), ordinary weighted passes all three limits at five angles where support fails the HH field limit. P and E pass for every returned column under both methods. The exact [angle records](results/columns/coatHighN56P3-lu.csv.gz) include every value. Figures below are rounded.

| HH angle | F off | F ordinary | F support | Cosine | E support |
|---:|---:|---:|---:|---:|---:|
| 68° | 1.00011e−10 | 9.95841e−11 | 1.00020e−10 | −0.874 | 9.175e−13 |
| 69° | 1.00003e−10 | 9.94698e−11 | 1.00015e−10 | −0.782 | 9.183e−13 |
| 221° | 1.00193e−10 | 9.58446e−11 | 1.00213e−10 | −0.925 | 9.115e−13 |
| 222° | 1.01548e−10 | 9.95045e−11 | 1.01569e−10 | −0.869 | 9.106e−13 |
| 268° | 1.00648e−10 | 9.99828e−11 | 1.00661e−10 | −0.595 | 9.023e−13 |

The cosine measures the alignment of the ordinary angular increment with the direct complex error. The negative sign at all five positions indicates partial cancellation. At 221° the ordinary increment has magnitude 4.721e−12. The support result differs from direct by 2.098e−14. The largest support versus direct difference over HH is 5.673e−14. Both fail F on the same 50 directions. Ordinary fails on 45 and has a worse peak of 1.391e−10 compared with 1.177e−10 after the QR change. **A better maximum can accompany a worse count.** All three use 3,128,343 coefficient requests and maximum operator rank 41. The support path skips 2,976 row occurrences, solves 74 basis columns and triggers no recovery.

The tight support run fails on 28 HH fields, disjoint from the 50 weighted misses. Choosing one of the fits for the entire input cannot pass it. Decomposing the changes by angle helps explain the discrepancy. The study never combines solutions across operators.

### Thread repeats and reference sensitivity at 56

A second four-thread run exactly repeats these five weighted crossings. One thread reproduces two at 221° and 222°. At 68° and 69° the one-thread weighted support error falls just below the limit. At 268° both one-thread paths exceed it. This changes which angles are new regressions. **All seven matched H-matrix configurations reproduce their respective coefficient and field hashes across budgets.** Dense references differ. The maximum HH reference displacement is 9.492e−14 of the four-thread peak.

| Angle | Weighted ordinary, 4 threads | Weighted support, 4 threads | Weighted ordinary, 1 thread | Weighted support, 1 thread |
|---:|---:|---:|---:|---:|
| 68° | 9.95841e−11 | 1.00020e−10 | 9.95633e−11 | 9.99991e−11 |
| 69° | 9.94698e−11 | 1.00015e−10 | 9.94492e−11 | 9.99947e−11 |
| 221° | 9.58446e−11 | 1.00213e−10 | 9.58347e−11 | 1.00203e−10 |
| 222° | 9.95045e−11 | 1.01569e−10 | 9.94999e−11 | 1.01565e−10 |
| 268° | 9.99828e−11 | 1.00661e−10 | 1.00029e−10 | 1.00706e−10 |

At 68°, 69° and 268° the change due to dense solve rounding exceeds the contribution from reassembled matrix entries. The matrices differ in 300,719 positions on 2,178 rows, with relative infinity-norm change 1.326e−14. Compensated reference estimates place 68° and 69° below the field limit for both budgets. The 221° and 222° support errors remain above it, and the ordinary status at 268° still depends on the reference. These are sensitivity checks. All counts retain their original comparator and limit. The 85-digit replay checks eight directions, both budgets and 96 field differences. [Assembly and solve effects](results/roundoff56/delta.csv) · [Compensated estimates](results/roundoff56/fields.csv) · [One-thread record](results/columns/again56t1-lu.csv.gz) · [Four-thread record](results/columns/again56t4-lu.csv.gz)

**Tight fitting also shows cancellation.** Ordinary tight has 17 HH field misses plus two different equilibrated misses at 253° and 254°. Support clears both equilibrated misses and three field misses, but adds 14 new field misses from 190° to 203°. This changes the HH union from 19 to 28 at either budget. At 192° on four threads, the retained contribution to F falls from 1.148e−11 to 9.517e−15 while the operator contribution stays near 1.050e−10. Delivered F goes from 9.382e−11 to 1.050e−10. The direct result is also above the field threshold.

### A smaller grid exposes a different failure

Filling the integer counts from 24 through 56 on the high-contrast family found a **VV field discrepancy at 44 subdivisions per side**, 1,728 unknowns. This is the first failing count for these two support fits in that interval. Both backward-error tests pass. On this mesh the two fits fail different directions. The weighted HH channel passes throughout. A clean result one mesh step away in either direction misses this case.

| Count | Weighted support VV peak F | Tight support VV peak F | Weighted / tight VV failures |
|---:|---:|---:|---:|
| [43](results/columns/coatHighN43P3-lu.csv.gz) | 1.720e−11 | 4.862e−11 | 0 / 0 |
| [44](results/columns/coatHighN44P3-lu.csv.gz) | 1.193e−10 at 274° | 1.507e−10 at 74° | 33 / 85 |
| [45](results/columns/coatHighN45P3-lu.csv.gz) | 5.738e−11 | 2.925e−11 | 0 / 0 |

On the middle grid the weighted VV failures span 257–289°. Weighted direct and ordinary QR give the same failing positions. The tight support set spans 0–17°, 41–99° and 353–360°. Weighted peak P and E on VV are 1.248e−14 and 6.539e−14, leaving considerable margin despite the field misses.

The [transpose solves](results/field_trace/operators.csv) isolate the effect. At 274°, weighted support's operator contribution has magnitude 1.199e−10 of the dense VV peak. The retained contribution is 1.227e−14. At the same observation the operator term is only 1.120e−11 and 4.730e−11 on the two neighbors. Tight support's 74° operator contribution is 1.507e−10 at count 44 and its retained contribution is 1.229e−14. Neither failure is explained by angular residual.

The first **new** weighted HH field failure relative to ordinary QR in this interval occurs at [50 subdivisions](results/columns/coatHighN50P3-lu.csv.gz). At 139° ordinary gives 9.98044e−11, support gives 1.00688e−10 and direct gives 1.00689e−10. The new reconstruction also removes the failures at 209° and 226–231°, reducing the HH total from 117 to 111. Tight support passes this grid. At [51 subdivisions](results/columns/coatHighN51P3-lu.csv.gz), weighted support passes but tight support fails 12 HH fields, peaking at 1.01047e−10 at 7°. The study found no monotone cutoff in the number of unknowns that would choose between the two fits.

### Simultaneous changes to E and F

For [55 subdivisions](results/columns/coatHighN55P3-lu.csv.gz), weighted support lowers the HH union from 265 to 243. It adds 19 E failures at 68–86°, 15 of which already failed F. All four remaining directions at 83–86° previously passed all limits. At 83° both E and F cross. The VV side also has 171 field misses under all three weighted paths.

| Weighted HH at 83° | Retained E term | Operator E term | E | F |
|---|---:|---:|---:|---:|
| Off | 7.213e−16 | 1.00185e−12 | 1.00187e−12 | 1.00577e−10 |
| Ordinary | 1.010e−14 | 1.00185e−12 | 9.98349e−13 | 9.97504e−11 |
| Support | 7.241e−16 | 1.00185e−12 | 1.00187e−12 | 1.00585e−10 |

The support result again follows direct solving. The retained residual decreases, revealing the operator contribution that the ordinary angular residual partially cancelled. Individual norms cannot be added to recover the total. The HH field response at 83° has a similar explanation. The retained contribution drops from 7.614e−13 to 7.210e−14 while the operator term stays above 1.005e−10. The behavior also reproduces on a [32-angle request](results/subsets/columns/searchcoatHighN55P3wa68w27-lu.csv.gz) from 68° with a first width of 27. In that request six E crossings and the 83° field crossing recur. Their angle sets change because the excitation batch differs.

### Compare against the original defaults on the same cases

The [fresh comparison](tables/boundary.md) tested all nine combinations at each of six grids on both budgets. The 39 earlier matching candidate or reference runs repeated exactly in all solution batches and the complete field. The original standard automatic fit misses all 722 E checks on each of these requests. It could register zero additional failed columns even if every field worsened.

| Subdivisions per side | Weighted support failures at 4 threads | Tight support failures at 4 threads | Shared |
|---:|---:|---:|---:|
| 44 | 33 | 85 | 0 |
| 50 | 111 | 0 | 0 |
| 51 | 0 | 12 | 0 |
| 54 | 0 | 125 | 0 |
| 55 | 414 | 46 | 46 |
| 56 | 50 | 28 | 0 |

The 51-subdivision repeat adds a **tight** pass-to-fail example at 2–4° and 11–13° HH. Direct tight and support tight have 12 field misses. Ordinary tight has six. The standard 55-subdivision run adds two HH F misses at 217° and 315° under support, but fails E there regardless. The weighted and tight changes at 50, 55 and 56 also repeat. The 44-subdivision tight support count is 84 at one thread and 85 at four. Neither budget passes.

At 54 subdivisions the ordinary tight HH E at 237° is just below the threshold. The support and direct results are just above it. A fixed-denominator [residual estimate](results/tests/e_screen.csv) selected a 32-angle window beginning at 231° with first width 31. The independent public solves reproduce this change at both budgets. At four threads ordinary gives 9.97612e−13 and support 1.00049e−12. On the original grid the corresponding errors are 9.99818e−13 and 1.00049e−12. The original operator term alone is about 1.00050e−12. The angle-specific regression accompanies a decrease in total HH misses from 127 to 125. [One thread](results/subsets/columns/escanlimit54t1a231w31-lu.csv.gz) · [Four threads](results/subsets/columns/escanlimit54t4a231w31-lu.csv.gz)

### Mesh sensitivity

[The mesh table](tables/p3-grid.md) varies only the matched subdivision requests on the two contours within each family. All cases use P3 at 1 GHz with both polarizations. The 24 setting routes to tiles in both families. At 32 both use H-matrices and pass with weighted support. On high contrast at 64 the weighted and tight support totals are 73 and 323 failures. At 72 the totals are 40 and 293, but only four failures are shared. At 80, 88 and 112, weighted support adds 7, 14 and 5 HH field failures over ordinary QR, all already failing E. At 88 the 295° VV discrepancy crosses the limit in the opposite direction, 1.000045e−10 to 9.999404e−11. The difference is too small for a robust general claim.

The asymmetric skew family shows the benefit and limit of the reconstruction change on adjacent grids. At 119, support removes all 261 ordinary weighted misses. At 120, support and direct both leave the 103 physical violations discussed above. Maximum weighted operator rank is 38 on both grids. A single rank statistic does not identify the failed row.

## Which error reaches the field

An independent transpose solve at each selected observation point splits the complex field change into effects of the reference, the retained-system residual, and the difference between the physical and retained operators. The largest unexplained remainder in the first 42 checks at seven observation points was 7.506e−14 of the dense peak. The table gives magnitudes of the signed terms. [All signed terms](results/field_trace/operators.csv) · [Transpose solves](results/field_trace/functionals.csv) · [Derivation](METHOD.md#supplemental-error-attribution)

| Field observation | Path | Retained | Operator | Delivered F |
|---|---|---:|---:|---:|
| P1 skew high, 1.350 GHz, VV 255° | Weighted auto | 2.228e−14 | 1.252e−10 | 1.252e−10 |
| | Weighted support | 1.210e−14 | 1.252e−10 | 1.252e−10 |
| | Tight support | 1.939e−14 | 1.388e−11 | 1.387e−11 |
| P3 high, 1 GHz, VV 271° | Weighted support | 1.132e−14 | 2.275e−10 | 2.287e−10 |
| | Tight support | 1.809e−14 | 1.100e−10 | 1.111e−10 |
| P1 high, 1 GHz, HH 277° | Standard auto | 2.610e−11 | 1.008e−10 | 7.838e−11 |
| | Standard support | 2.318e−15 | 1.008e−10 | 1.009e−10 |
| | Weighted support | 1.757e−15 | 1.157e−11 | 1.167e−11 |

The P1 observation at 277° distinguishes a field regression from a less accurate angular basis. The ordinary reconstruction partially cancels the standard operator error. Support reduces the retained contribution by more than four orders of magnitude and exposes the larger operator error. At 1.350 GHz and 255° the weighted retained contribution is already tiny. Both cases need a test that is sensitive to the observable.

At the same 255° angle, the weighted support operator term is 5.243e−11 at 1.349 GHz and 9.051e−11 at 1.351 GHz. The largest source contribution moves from row 570 to 584 to 583 across these three frequencies. Fixed geometric probes or a single failing direction cannot qualify the interval.

## Short independent replays

The [witness ledger](tables/witnesses.md) covers **136 failure groups**. A group is a full request, fit, polarization, metric and comparison. Repeated observations remain visible. The 102 absolute failures of tight or weighted support all reproduce with a single incidence. All 34 groups with a newly failing angle compared with ordinary QR reproduce with **32 incident angles**, the minimum for a fresh automatic-compression proposal in this interface. These include 29 field and five equilibrated groups. The active column of the ledger gives a 32-angle test for every one of the 136 groups and links its per-angle results. The candidate actually reduced and accepted the indicated batch. No smaller positive incidence count is possible in the direct case. A minimum over geometry types or an arbitrary sequence of directions is outside these claims.

The complete shortened study includes unsuccessful attempts. It has 505 comparison runs and 240 dense references, with 35,128 independently audited solution columns. The [replay command](REPRODUCE.md#replay-one-finding) accepts any of the listed run names.

Each of the following public requests uses one direction. No QR call occurs. The solver settings below request support. These tests isolate a fit error from any effect of angular reconstruction. F uses the original full sweep's peak and the single-angle LU field in the numerator. The auxiliary [short-trial table](tables/reduced.md) also uses the local peak.

| Case | Angle | Fit | P | E | F on original peak |
|---|---|---|---:|---:|---:|
| `onecoatSkewP3t1d205` | 205° HH | Weighted | 1.192e−12 | 8.555e−13 | 1.486e−11 |
| `onecoatSkewP3t1d205` | 205° HH | Tight | 2.067e−14 | 5.930e−13 | 8.552e−13 |
| `check4f1350256` | 255° VV | Weighted | 9.001e−14 | 1.223e−13 | 1.252e−10 |
| `check4f1350256` | 255° VV | Tight | 6.783e−15 | 3.332e−13 | 1.387e−11 |
| `onecoatHighP3d271` | 271° VV | Weighted | 1.615e−14 | 1.548e−13 | 2.287e−10 |
| `onecoatHighP3d271` | 271° VV | Tight | 2.749e−14 | 5.181e−13 | 1.111e−10 |
| `onecoatHighP3d11` | 11° HH | Weighted | 3.926e−14 | 1.779e−12 | 2.345e−11 |
| `onecoatHighP3d11` | 11° HH | Tight | 1.177e−14 | 1.540e−12 | 1.354e−10 |

`coatHighShort246` gives an independent angular regression using 246°–277° on P1 at 1 GHz. At 277° HH, ordinary standard F is 9.78655e−11 and standard support gives 1.00879e−10. Both miss E. The 361-angle standard direct field error there is 1.00879e−10. [Replay a named case](REPRODUCE.md#replay-one-finding)

### Short cases that require angular compression

Three more reduced tests reproduce a passing ordinary field becoming a failing field under the same fit and thread budget. These are independent 32-direction requests with fresh references. F below uses the peak of **that short request**. The sign of the classification change also holds using the parent sweep peak. The failing direction is already outside E in each example.

| Request key | Fit | Threads | Angles | Split | HH | Ordinary F | Support F |
|---|---|---:|---|---|---:|---:|---:|
| `edgeP2t4w28a175` | Standard | 4 | 175°–206° | 28 + 4 | 194° | 9.777e−11 | 1.047e−10 |
| `edgeP3t1w32a187` | Tight | 1 | 187°–218° | 32 | 214° | 9.298e−11 | 1.019e−10 |
| `edgeP3t4w32a187` | Tight | 4 | 187°–218° | 32 | 214° | 9.312e−11 | 1.020e−10 |

For the P2 case, a single 32-column batch at 175° makes both versions fail F at 194°. Changing only the batch split produces the ordinary pass. The corresponding four-thread P3 test starting at 185° instead of 187° also makes both paths fail at 214°. Testing only one angular origin can therefore hide the regression.

### Prospective test of angular cancellation

The [angular screen](scripts/window_probe.py) estimates the change caused by ordinary QR at a selected HH angle. It uses a dense transpose solve, the original support field and the ordinary excitation defect. It helps find short, informative examples. It needs information unavailable in a normal compressed run.

On the original high-contrast P2 and P3 cases, 1,650 first-batch and target-angle combinations met the initial cost rule. The rank test ruled out 482. The remaining 1,168 produced predictions. The first 52 comparable observations used earlier short trials, yielding five pass-to-fail field changes. The subsequent ten **new** 32-angle trials contributed 17 comparable observations. All 11 predicted changes and all six predicted non-changes agreed with the actual public solver and the new independent LU. Both groups use the local and parent peak definitions. The largest difference between predicted and measured ordinary local F on the 17 was 2.836e−14.

| Degree, fit | Threads | Start | First width | HH | Estimated ordinary F | Measured ordinary F | Measured support F |
|---|---:|---:|---:|---:|---:|---:|---:|
| P2 standard | 4 | 172° | 29 | 194° | 6.58275e−11 | 6.58438e−11 | 1.04654e−10 |
| P2 standard | 4 | 181° | 27 | 195° | 9.99834e−11 | 9.99988e−11 | 1.15810e−10 |
| P2 standard | 4 | 193° | 31 | 194° | 1.00030e−10 | 1.00029e−10 | 1.08335e−10 |
| P3 tight | 1 | 190° | 27 | 214° | 8.79045e−11 | 8.79240e−11 | 1.03049e−10 |
| P3 tight | 4 | 326° | 29 | 345° | 9.83440e−11 | 9.83724e−11 | 1.02191e−10 |
| P3 tight | 4 | 326° | 29 | 346° | 1.01224e−10 | 1.01251e−10 | 1.04624e−10 |

After adding the smaller grids and independent repeats, the complete screen has **170 comparable angle observations**. All 82 predicted crossings and 88 predicted non-crossings were confirmed. The largest absolute error in the estimate of ordinary local F was 3.055e−14. In the separate E search, absolute differences between the estimate and the measured short result at 237° are 1.646e−19 at one thread and 3.666e−20 at four. These are selected windows, and some use the same input in multiple experiments.

A marginal prediction can lie closer to the limit than the largest observed prediction error. These targeted checks test an explanation of cancellation. They provide no general guarantee of a pass. [All measured and predicted observations](results/tests/window_trials.csv) · [Selected full solves](subsets/prospective.json)

## Why the regression table counts gates separately

Standard plus support QR can restore a discrepancy hidden by angular cancellation. At 1 GHz the standard `coatHigh` P1 sweep gains 26 HH field failures at 277°–302°. The additional skewed high-contrast P1 case gains one at 149°. The mixed P1 coating adds seven at 153°–159° and clears eight elsewhere. In all 34 newly failing examples at four threads, compression off also fails F and the ordinary angular contribution opposes the direct discrepancy. All were already failing another gate. An aggregate pass rate would hide the change.

The [complex field decomposition](results/field_crossings.csv.gz) stores the direct and incremental real and imaginary parts, with a sign-sensitive alignment statistic. The [per-limit ledger](results/new_misses.csv) lists the first and worst affected positions, including those already over a different limit. Comparisons use the same mesh, order, angular sequence, thread budget and dense reference fields. Repeated orders and budgets are separate experiments.
