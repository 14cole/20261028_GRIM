# What changes with support and angle ordering

[Engineering report](README.md) · [Full accuracy results](tables/accuracy.md) · [All channel peaks](tables/channels.md) · [Counterexamples](COUNTEREXAMPLES.md) · [Methods](METHOD.md)

## Selection and rejection paths

The exact support condition is important. A structurally zero row of the original excitation can acquire roundoff during projection. The patch selects support after projection, and preserves surviving entries. It can take a different path on the second batch. Rows skipped are counted per proposal, with repeats. The number of accepted reconstructions does not indicate how many support reductions actually executed.

| Check | Scope | Windows observation |
|---|---|---|
| Solver test discovery | Unmodified, then patched with switch 0 and 1 | 188/188, 193/193 and 193/193 passed. No skips |
| Independent row-selection tests | 180 at each budget, C and Fortran arrays, widths 24, 64, 128, 192, 256 and 361 | All inputs intact. 240 reductions and 120 existing-path or no-capacity cases |
| Nonzero sentinels | Real and imaginary minimum positive binary64 values, complex `1e−300` components, imaginary `1e−80` and real `1e−25` | Every nonzero row retained, including a matrix whose apparent empty rows all had subnormal entries |
| Zero rows | Signed zeros, empty matrices of RHS values, sparse inputs, active counts above, equal to and below width | Zero lifted leakage on every reduced factor. Fewer active rows than columns left QR unchanged |
| Independent state tests | Twelve scenarios × two budgets × both switch states | All 48 completed with the expected routing and exception behavior |

The largest observed relative representation error on reduced synthetic proposals was 8.94e−16 or less. Retaining a tiny entry in the QR input does not guarantee representing it exactly in a truncated basis. The existing rank and representation tests still govern that step. The few-active-row tests show a remaining limitation. When the reduced matrix would be wider than tall, the implementation keeps the ordinary full-row path. Its maximum component on the inactive rows was 0.06357 in these trials. This is a basis component and cannot be interpreted as a solution error.

The cancellation test stops before a solve. A nonfinite RHS is rejected. Bad or nonfinite checked reconstructions force the complete 64-column retry, as does an operator version change during a solve. Additional tests change support, change the operator between calls, switch the factor owner, disable compression, supply zero RHS, exceed available rank and use all rows. None alters the solver's allowed error or release path. The state tests use a controlled factor double. Real solver behavior is measured separately.

[Per-test outcomes](results/tests/suite.csv) · [One-thread selections](results/tests/selection-1.csv) · [Four-thread selections](results/tests/selection-4.csv) · [One-thread routing](results/tests/safeguards-1.csv) · [Four-thread routing](results/tests/safeguards-4.csv) · [Selection and routing script](scripts/edge.py)

### Actual paths across the full requests

The extended accuracy matrix contains 1,102 compressed captures and 208 independent dense reference runs, each with 722 columns. The H-matrix backend handled 1,058 captures. The other 44 used the tiled compressed backend. The latter are useful execution controls but cannot establish an improvement in an H-matrix fit. The 795,644 candidate and control column audits contain 155,872 over at least one limit. This total includes repeated inputs and deliberately weak controls. [Matched counts](tables/population.md) separate the effects.

Of 446 support-enabled automatic captures, 410 actually reduced a projected QR matrix. Fourteen H-matrix and 22 tiled captures had no such reduction. Across the full test matrix, there were 1,456 reduced proposals and 2,462,956 skipped row occurrences. A row can contribute to several proposals. Every compacted trial is checked against the original problem. The live check stream includes 499,421 individual column decisions, including attempts that the solver later discarded. There were 17 complete-batch recoveries involving 4,352 columns. The independent LU check applies to every delivered column regardless of what the live solver sampled.

The [identity tests](results/identity.csv) allow a more direct source comparison. All 31 matched disabled runs and six enabled-but-direct comparisons repeat the coefficient, retained residual and complex field hashes. The maximum live check can differ because of fresh sampling. Among 326 enabled versus ordinary automatic comparisons with a matching control, all 28 without reduced proposals produced identical fields and solutions. All 298 that performed reductions changed the coefficient and field hashes. The hashes establish path sensitivity. The independent error checks establish whether that difference matters.

There are 282 same-input comparisons of one- and four-thread captures, including exact repeated geometries. Both channel solutions and fields match in all 564 channel comparisons. The independently assembled dense references can change. Four 10 GHz run pairs share their [verified dense comparison](AIRFOIL.md#one-thread-10-ghz-dense-admission) after the extra one-thread reference was declined. Across these trials 56 angle and channel comparisons change status on at least one metric, including 42 that change the union. [Budget comparisons](tables/threads.md) · [Reference sensitivity](COUNTEREXAMPLES.md#thread-repeats-and-reference-sensitivity-at-56)

## The same 5,832 unknowns in different batches

The first two numerical columns count ordinary-QR HH equilibrated violations. Counts match between one and four threads. Each support-QR test at tight and weighted fitting clears all 722 columns under all three limits. Standard fitting still misses E on all 722 in these inputs. The proposal and solve statistics are for weighted support at four threads and combine the two polarizations.

| Input | Tight E | Weighted E | Ordinary HH peak angle | Reduced proposals | Rows skipped | Solved RHS |
|---|---:|---:|---:|---:|---:|---:|
| Width 128 | 0 | 0 | 108° | 6 | 11,760 | 86 |
| Width 192 | 175 | 192 | 107° | 4 | 7,840 | 76 |
| Width 256 | 202 | 245 | 74° | 4 | 7,840 | 72 |
| Width 361, diagnostic | 210 | 302 | 75° | 2 | 3,920 | 62 |
| Reverse, width 256 | 194 | 219 | 286° | 4 | 7,840 | 72 |
| Start at 105° then wrap | 194 | 219 | 286° | 4 | 7,840 | 72 |
| Permute by `101i mod 361` | 0 | 7 | 357° | 2 | 3,920 | 66 |
| Offset by +0.375° | 12 | 30 | 269.375° | 4 | 7,840 | 76 |

Width 128 helped the existing QR on this case. Its ordinary weighted peak E was still 9.54e−13, close to the limit. It required more solves with support QR than width 256. The stride case has four accepted batches, but only two reduced proposals. The lower-level 361 experiment retains the existing basis capacity and releases two verified slices. The public 256 maximum remains in force. [Width and order definitions](scripts/cases.py) · [QR call dimensions](results/qr.csv.gz) · [All proposals](results/proposals.csv.gz)

## Separation from the fit on other operators

All rows below are four-thread P1 cases at 1 GHz with 361 angles in both channels. The counts are unique columns over any gate out of 722. F peaks use their respective full-channel reference peaks. The last column counts row occurrences omitted by weighted support.

| Case | Unknowns | Standard auto | Standard support | Weighted auto | Weighted support | Weighted support peak F | Omitted |
|---|---:|---:|---:|---:|---:|---:|---:|
| `bodies600` | 4,348 | 722 | 722 | 0 | 0 | 2.82e−12 | 0 |
| `bodies100mm` | 4,348 | 713 | 713 | 0 | 0 | 1.57e−12 | 0 |
| `magnetic` | 2,172 | 0 | 0 | 0 | 0 | 2.76e−12 | 0 |
| `nested` | 2,588 | 361 | 361 | 0 | 0 | 1.23e−12 | 4,144 |
| `tilted60` | 4,473 | 82 | 82 | 0 | 0 | 2.73e−11 | 4 |
| `coatOffset` | 2,488 | 361 | 361 | 16 | 0 | 2.31e−12 | 3,112 |
| `coatSkewHigh` | 1,890 | 722 | 722 | 0 | 0 | 3.28e−11 | 2,264 |
| `coatMixed` | 2,133 | 722 | 722 | 0 | 0 | 7.82e−11 | 2,596 |

For the first three, every proposal already has full support. The enabled path gives bit-identical excitation, solution and field digests to ordinary auto at each corresponding fit. The improvement for the two body pairs comes entirely from weighting. On the magnetic case weighting increases the maximum field discrepancy from 1.95e−12 to 2.76e−12 while both configurations pass.

The tilted case loses just two rows per VV proposal. On HH the selected path and the fields are unchanged for a given fit. The 82 standard misses are HH field discrepancies. Weighting clears all of them. Conversely, `coatOffset` has 16 weighted-auto and 10 tight-auto E failures, both cleared by support QR. These observations separate the two changes and show why they should be qualified independently.

The original six coatings and three added P1 geometries pass at 1 GHz under both tight and weighted support. The [frequency and P3 failures](COUNTEREXAMPLES.md) prevent extending that finding to other settings.

## Further transfer tests

These additional controls are all at four threads, 1 GHz and P1. The table uses the support setting. Counts are the union of the three limits out of 722. All field entries are maximum F. “Changed” counts the solution batches with different fingerprints between ordinary and support QR, out of four at the weighted fit.

| Case | Unknowns | Standard misses | Weighted misses | Standard F | Weighted F | Changed |
|---|---:|---:|---:|---:|---:|---:|
| `bodiesHigh` | 4,356 | 722 | 0 | 3.947e−11 | 9.466e−12 | 0 |
| `bodiesLarge` | 8,638 | 722 | 0 | 3.407e−11 | 8.825e−12 | 0 |
| `bridge60` | 4,473 | 0 | 0 | 5.080e−11 | 2.813e−11 | 2 |
| `sheet40` | 1,571 | 0 | 0 | 1.272e−11 | 6.301e−12 | 2 |
| `rotated80` | 2,904 | 0 | 0 | 1.481e−11 | 3.934e−12 | 0 |
| `slabs4` | 5,276 | 0 | 0 | 7.535e−11 | 7.409e−11 | 0 |

The two-body high-contrast test changes one real permittivity to 40. The larger variant doubles each contour subdivision setting from 268 to 536. In both, every standard miss is an E miss. Weighted support reduces the peak E to 5.762e−14 and 8.227e−14 respectively. No support reduction happens on these matrices. The QR switch produces identical coefficients and fields at each fit, as it does for the rotated and four-slab controls. The improvement is attributable to fitting.

On each mixed sheet and body case the reduction skips four row occurrences across the two VV proposals. The other two batches have identical solutions. On the four-material case weighting increases peak P from 3.974e−14 to 6.148e−14 even though E and F both improve. [Source geometries](results/inputs.json) · [Channel data](tables/channels.md)

### Existing sheet corrections

The VV solve on `sheet40` exercises a pre-existing sheet correction. Its direct path corrects all 361 incident columns per fit over two batches. The ordinary and support paths correct the 32 basis vectors of the first batch per fit. The corrections happen inside the solve. A basis vector is a combination of incident waves and has no unique azimuth.

Across these six captures there are 722 post-correction checks on incident vectors and 128 on basis vectors. The largest reported VV sheet error before correction is 1.3462e−11. The maximum checked sheet error after all solve calls, including the uncorrected second basis block, is 6.052e−13 or less. The compressed paths still check 361 reconstructed incidence directions per channel. The independent all-row audits pass. No selective angular correction was introduced. [Separate correction events](results/sheet_checks.csv.gz) · [Factor counters](results/factors.csv)

## Other frequencies on the same coating families

Each row uses a fresh 722-column solve, four threads, P1 and the original angular split. The count columns use the full three-test union. On these eight inputs, every weighted-off, weighted-support and tight-support column passes. Peak F spans both channels.

| GHz | Case | Unknowns | Standard auto | Weighted auto | Tight auto | Weighted support F | Tight support F |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0.25 | High contrast | 1,536 | 722 | 100 | 5 | 4.682e−12 | 4.914e−13 |
| | Magnetic | 1,512 | 361 | 0 | 0 | 2.167e−12 | 2.304e−13 |
| | Skew | 1,513 | 361 | 22 | 13 | 1.488e−12 | 1.763e−13 |
| | Offset | 2,498 | 722 | 189 | 135 | 3.074e−12 | 5.735e−13 |
| 3.00 | High contrast | 1,488 | 245 | 0 | 0 | 1.128e−11 | 1.358e−11 |
| | Magnetic | 1,480 | 0 | 0 | 0 | 2.892e−12 | 1.626e−12 |
| | Skew | 1,482 | 0 | 0 | 0 | 9.330e−13 | 8.761e−13 |
| | Offset | 2,476 | 0 | 0 | 0 | 1.654e−11 | 2.029e−12 |

At 0.25 GHz the ordinary weighted and tight misses are exclusively equilibrated HH errors. The high-contrast and skew tests take a direct first batch under the existing cost rule. The second batch of 105 directions is where the support reduction executes. This reverses the primary test's emphasis on the first 256 directions. With 3 GHz high contrast, standard has 58 VV and 187 HH field misses. The 109 HH E misses are already included in the failed field set. With support, tight gives a larger field discrepancy than weighted on this case while reducing P and E.

## Polynomial order at fixed frequency

The following square coatings retain the primary boundary and material and vary the requested subdivision count at 1 GHz and four threads. Counts are HH E misses. Every listed improved fit passes P and F. The full [test inventory](tables/accuracy.md) also includes the standard controls.

| Order | Per side | Unknowns | Weighted off | Weighted auto | Weighted support | Tight auto | Tight support | Peak weighted support E |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| P2 | 210 | 5,168 | 0 | 0 | 0 | 0 | 0 | 3.899e−13 |
| P2 | 260 | 6,384 | 0 | 261 | 0 | 128 | 0 | 7.925e−13 |
| P3 | 190 | 7,032 | 361 | 361 | 361 | 16 | 0 | 1.420e−12 |
| P3 | 250 | 9,216 | 361 | 361 | 361 | 303 | 0 | 2.038e−12 |

Support QR fixes both improved fits at P2 on the 260 grid. P3 retains a weighted fit failure on both of these grids. At 250 subdivisions the tight support E peak is 9.450e−13. The margin is small. These are factual counterexamples to a selection rule based only on the physical boundary, frequency and medium.

### Raising the order on the exact original mesh

The 480-subdivision input from the Windows failure is held fixed. The full nine combinations at four threads share one identical-mesh reference per degree. These numbers count **distinct columns failing one or more limits** out of 722. Maxima cover both polarizations with support QR. Every physical check passes.

| Degree | Fit | Off | Ordinary | Support | Peak support E | Peak support F | Operator rank | Coefficient requests | Operator MiB |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| P2 | Standard | 722 | 722 | 722 | 9.521e−12 | 4.121e−11 | 35 | 26,614,802 | 521.94 |
| | Weighted | 361 | 361 | 361 | 1.503e−12 | 2.196e−11 | 37 | 29,359,688 | 535.39 |
| | Tight | 0 | 290 | 0 | 7.514e−13 | 1.508e−12 | 192 | 71,866,347 | 788.54 |
| P3 | Standard | 722 | 722 | 722 | 3.315e−11 | 1.246e−10 | 29 | 46,341,658 | 807.76 |
| | Weighted | 495 | 495 | 495 | 3.775e−12 | 1.023e−10 | 33 | 53,473,260 | 830.83 |
| | Tight | 361 | 361 | 361 | 1.533e−12 | 5.849e−12 | 385 | 205,256,099 | 2,352.27 |

At P2 (11,664 unknowns), ordinary tight HH peaks at 78°. Of the 2.439e−12 E, the retained and operator terms at that direction have normalized magnitudes 1.732e−12 and 7.135e−13. Support removes the large retained term. Weighted support peaks at 27° with retained 4.074e−16 and operator 1.503e−12. The latter alone exceeds the limit. The inverse uses 252.03 MiB at maximum rank 82 across fits.

At P3 (17,496 unknowns), ordinary tight HH peaks at 23° with E of 3.796e−12. The retained term is 2.373e−12 there. Support lowers the HH peak to 1.533e−12 at 133°, where the retained term is 4.022e−16. **All 361 HH directions still fail E.** Weighted has the same HH count plus 134 VV E misses. Its 15 VV field misses fall inside that set, peaking at 197°. The maximum weighted support HH E at 318° has retained 4.053e−16 and operator 3.775e−12. The inverse uses 380.45 MiB at maximum rank 86. Tight requires 3.84 times the coefficient requests of weighted and still fails the HH criterion.

The support path skips 15,680 and 23,520 row occurrences over four proposals at P2 and P3. Per polarization, P2 ranks change from 29 + 7 to 31 + 6 and P3 from 32 + 6 to 31 + 7. The native check never requests a retry on these runs. Standard P3 support removes six ordinary HH field misses. The corresponding directions still fail E. These data show why a successful reconstruction check cannot guarantee agreement with the dense operator.

[All P2 columns](results/columns/largeP2-lu.csv.gz) · [All P3 columns](results/columns/largeP3-lu.csv.gz)

### Reproducing an order-dependent failure with one incidence

At P2, [27° by itself](results/subsets/columns/tinylargeP2a27x1-lu.csv.gz) gives weighted HH E of 1.50253e−12. At P3 a [single 198° incidence](results/subsets/columns/tinylargeP3a198x1-lu.csv.gz) reproduces four limit violations.

| P3 at 198° | VV E | VV F with full peak | VV F with own peak | HH E |
|---|---:|---:|---:|---:|
| Weighted | 1.02301e−12 | 1.02232e−10 | 1.39264e−10 | 3.67859e−12 |
| Tight | 1.64022e−13 | 2.029e−12 | 2.76374e−12 | 1.47330e−12 |

The single-column weighted VV solve leaves a retained E contribution of 7.447e−17 against an operator term of 1.02301e−12. For a short test with active reconstruction, use [197° through 228°](results/subsets/columns/tinylargeP3a197x32-lu.csv.gz). The accepted support proposal uses 11,616 of 17,496 rows and rank 13 in each channel. All 32 HH results fail E for both fits. The weighted VV channel also has 32 failures across the three limits. The [replay utility](REPRODUCE.md#replay-one-finding) accepts the keys `tinylargeP3a198x1` and `tinylargeP3a197x32`.
