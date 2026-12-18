# What changed in the skewed-coating timing run?

[Report](README.md) · [Original row failure](COUNTEREXAMPLES.md#a-local-physical-error-survives-every-angular-path) · [Draws](results/replay/draws.csv) · [Checks](results/replay/traces.csv) · [Rebuilds](results/replay/assemblies.csv) · [Accuracy](results/replay/accuracy.csv) · [Batch versions and cost](tables/version-paths.md)

A timing discrepancy led to **a live demonstration of a missed physical row**. The real validation sampler happened to draw a row that the earlier full dense check had identified independently. The solver rejected the HH basis result, rebuilt that operator and solved again. The field changed. Reproducing the sample in a new instrumented process reproduced the timing run's entire field, down to the last bit.

## Natural run and original capture

The case is `coatSkew` P3, 1 GHz, 4,500 unknowns, 361 directions in each channel, with the weighted fit and ordinary QR at four threads. Two real processes received different values from the solver's existing random validation draw.

| Observation | Original instrumented capture | Uninstrumented timing |
|---|---|---|
| ID | `coatSkewP3-w-auto` | `T32-coatSkewP3-wQR-r03A` |
| Initial shared validation seed | `5475402387370179783` | `4301725588168052841` |
| Did the initial 64 rows include system row 2842? | No | Yes |
| HH rebuild | None | From 1e−12 to 1e−13 via the existing code |
| Replacement validation seed | — | `4318624578852667525` |

This was a **factor rebuild**, distinct from the complete-batch angular retry. Both are real costs and need separate counters. All gates and forecasts remained in force. The uninstrumented worker took 12.821 s in the solver and 14.292 s from launch through exit. Its largest field change relative to the capture was 2.19311e−11 of the relevant dense peak. The independently normalized peaks against LU were 6.57722e−11 VV and 1.30121e−11 HH. The timed output passes the field check. A timed worker does not retain its unreduced solution arrays. The residual results below belong to **separate numerical replays**.

## What the replay does

[The driver](scripts/seed_sampling.py) supplies the recorded 63-bit draw to the H-matrix module in a private child process. The native validation sampling algorithm, exact rows, residual calculations, limits and decisions are unchanged. The second draw is consumed only if the solver requests a new sample. The initial sample sets differ in more than one entry. The recorded maximum identifies the responsible row directly. The conditional experiments deliberately overrepresent that row. Their incidence cannot estimate a natural rebuild rate.

Instrumentation observes the actual residual that the sample check used. It records the physical and scaled maxima, row, local column, stage, proposed rank, active operator tolerance and retained basis count. It separately captures the real inputs and delivered coefficients at each batch boundary. Independent dense LU covers every delivered row and direction. The [link records](results/replay/sources.csv) distinguish the archived capture, the changed clean arm and their replays.

## Why this particular answer changed

In the included draw, **zero-based row 2842** is decisive. At four threads, ordinary QR proposes 31 vectors. The fifth basis right-hand side gives sampled physical and scaled errors of 1.0672613781771983e−12 and 1.0672613781771985e−12. These are basis errors. The index does not denote 4°. Support QR proposes 30 vectors. The same basis index gives 1.0672670944485137e−12. With angular compression off the sampled maximum is 1.19238676e−12 on direct column 206, which does correspond to 206°.

The earlier condition-estimation probe has its own existing probe limit. It does not trigger this recovery. The triggering solve uses 1e−12. On the ordinary path the retry of the basis solve lowers its sampled maximum to 8.256e−15. There are zero retained HH vectors when this happens. Both methods then construct their first batch on the rebuilt operator. The second HH batch begins on the new version and uses only that basis.

The original joint assembly requests 7,755,781 coefficients in 371 queries. The rebuilt HH operator alone requests another 13,500,893 in 466 queries. The event therefore costs **21,256,674 requests in 837 queries**. These are counts of requested entries, including repeated work. Final HH maximum rank grows from 36 to 142. The unchanged VV maximum is 38. An end-of-run counter from only one factor can understate this cost.

### Four-thread dense results

All field checks in these weighted rows pass. P and E count separate HH violations out of 361. The last column counts HH directions failing either limit once.

| Initial draw | Angular path | P misses | E misses | Union |
|---|---|---:|---:|---:|
| Omits 2842 | Ordinary | 103 | 266 | 279 |
| Omits 2842 | Support | 103 | 0 | 103 |
| Omits 2842 | Off | 103 | 0 | 103 |
| Includes 2842 | Ordinary | 0 | 25 | 25 |
| Includes 2842 | Support | 0 | 0 | 0 |
| Includes 2842 | Off | 0 | 0 | 0 |

On the ordinary path the physical miss disappears with the rebuild, but 25 equilibrated misses remain in the **second** 105-column batch. They are a subset of the previous E failures. At 317° HH, peak E is 1.72810e−12. The retained term is 1.63548e−12 and the operator term is 1.32846e−13 on the same denominator. On the rebuilt support path the HH E maximum is 1.53188e−13 and HH physical peak 1.88435e−14. VV still peaks near the physical limit at 9.805e−13. [All 4-thread columns](results/replay/columns/Rskew4-lu.csv.gz)

The independent one-thread run reproduced all 12 corresponding right-hand side, coefficient and field digests at four threads. The two original-draw replay sets have 17,328 independently audited vectors and 4,516 misses across all controls, including the intentionally weak standard fit. Both budgets have the same failure counts. Loading the disabled patch leaves the weighted ordinary result identical even when the operator rebuilds. [One-thread columns](results/replay/columns/Rskew1-lu.csv.gz)

This is a useful separation of mechanisms. Fixing the operator alone can leave an angular error. Correcting the angular support alone can leave an operator error. A random sample may or may not trigger the existing safeguard. Any proposed internal selection needs evaluation over that variability.

## Measured cost of rebuilding after the sampled violation

I launched 80 additional processes as 40 paired trials. These are plain timing processes with the draw fixed by the same private driver. There is no per-batch observer or dense audit in the timed call. Both draw states have separate dense-checked captures. The worker still evaluates its own sampled residuals, makes the recovery decision and checks the delivered solution. Each timing arm matched its capture’s field, support attempt count, maximum rank, rebuild count and fallback count. The [full table](tables/conditional-cost.md) separates these observations from the timings with natural draws.

| Threads | Weighted path | Failing columns, omit → include | Solver seconds | Median paired cost | Paired seconds added |
|---:|---|---:|---:|---:|---:|
| 1 | Ordinary QR | 279 → 25 | 10.20 → 18.66 | +83.09% | 8.48 |
| 1 | Support QR | 103 → 0 | 10.20 → 18.67 | +83.09% | 8.47 |
| 1 | Direct | 103 → 0 | 11.61 → 20.97 | +80.18% | 9.35 |
| 4 | Ordinary QR | 279 → 25 | 7.75 → 12.74 | +64.28% | 4.98 |
| 4 | Support QR | 103 → 0 | 7.77 → 12.75 | +64.24% | 4.99 |
| 4 | Direct | 103 → 0 | 8.76 → 14.23 | +62.49% | 5.47 |

The initial assembly clock barely moves. In the four-thread support comparison it reads 4.98 → 4.97 s, while the angular clock rises from 0.71 to 5.68 s. The rebuild happened **during the solve**. The angular clock includes much of this cost. The total requested work increases from 7,755,781 to 21,256,674 coefficients. For the four-thread comparison the median peak working set is 461.29 → 460.58 MiB and commitment is 848.33 → 864.54 MiB. A similar peak working set can accompany a large increase in CPU work.

With either draw held fixed, switching from ordinary to support QR changes the solver median by at most 0.15% in magnitude at either budget. Every four-pair range crosses zero. At the inclusion draw the change resolves the remaining 25 misses. The large conditional cost belongs to the operator rebuild. These measurements say nothing about how often a new problem would select the offending row. The original timing observations retain their natural frequencies of occurrence.

[Individual pairs](results/replay/pairs.csv) · [Per-run CPU and memory](results/replay/runs.csv) · [Timing and accuracy checks](scripts/conditional_cost.py)

### Separate investigation of the CPU alert

The single timing alert in the 80 observations was `Rskew4-missQR-r03B`, the third four-thread support arm under the omission draw. It used 16.016 CPU seconds against its within-arm median of 14.555 s, an increase of 10.04%. Wall time rose by 5.19% to 9.730 s. The largest timing shift was assembly at 5.323 s, 0.365 s above its median. The immediately preceding ordinary arm also took 0.235 s more than its own assembly median. Host activity was 5.00% and 6.22% in the two processes. The longest sampling gap was 0.112 s. Neither arm had a half-second CPU plateau. Both hashes and recovery paths agreed with the captures.

I reran just this comparison in four fresh alternating pairs, with the same omission draw and driver. All eight field hashes matched. No alert recurred. The median solver change from ordinary to support was −0.21%, compared with −0.07% in the original conditional comparison. The repeated arms recorded median assembly times of 5.322 and 5.300 s. A single CPU reading above 16 s also occurred on the *ordinary* arm of this repeat. The data show a shift in typical assembly time affecting both paths. They cannot identify the cause of that shift. The original result stays in the main conditional estimate.

[Both cohorts](results/replay/cpu/context.csv) · [1,208 process samples](results/replay/cpu/samples.csv.gz) · [Repeat pairs](results/replay/cpu/pairs.csv) · [Separate repeat driver and verifier](scripts/cpu_repeat.py)

## Deliberate checks of a later change

I used the observed inclusion draw for all the delayed-trigger tests and changed only angular order, width and thread count. Some plausible ways to exercise the guard failed to reach it. At width 128 the ordinary and support bases trigger an HH rebuild immediately, even though each individual original-grid HH direction in 0°–127° passes the physical test. In direct mode the first replacement happens later. At width 32 ordinary QR first triggers at 96° after a capacity restart, with no old basis left. These experiments help distinguish a change during initial basis construction from a change during recovery of a later batch.

### An actual retry with retained vectors

The increasing 1° grid with batches of 34, four threads, ordinary QR and the recorded inclusion draw exercises the second case. [The complete case](results/replay/columns/Lgrid4w34-lu.csv.gz) uses 361 directions.

| HH step | Measurement |
|---|---|
| 0°–101° | The first three batches retain 13, 20 and 26 vectors respectively. |
| 102°–135° | The next proposal adds seven vectors. Their maximum sampled solve error is 5.66e−16. |
| Reconstructed columns | Seven sampled checks fail, 129° through 135°. The largest sample value is 1.0218465e−12 at 135°. |
| Full direct recovery | All 34 directions are retried. The exact-row check on the direct solve is 1.0218568e−12 at row 2842. The operator rebuilds in place from 1e−12 to 1e−13. |
| Repeated inverse solve | The sampled maximum becomes 3.07419e−15. All 34 delivered coefficient columns match the independent direct control for this batch bit for bit. |
| At and after release | The basis count is zero after recovery. The 136° batch starts again with 13 vectors on the new operator. |

The failed angular checks caused the full retry. The version change occurred inside the direct recovery. This sequence tests the clearing of a real basis across recovery. The independent test with a controlled factor exercises a version change by itself, without a preceding failed residual.

A successful retry of this one batch does not qualify the entire angular sweep. The ordinary run has E misses in other batches. The support run rebuilds at the first HH solve and avoids this particular later incident. The direct and support versions both pass the P and E checks in this width-34 case.

This comparison uses only solutions obtained on each path. The previous and replacement operators are never combined into a single reconstructed solution. Earlier independent directions can have been released under a preceding version. The [version trace](results/replay/version_path.csv) records which version applies to each batch. [Ordered cases and costs](tables/version-paths.md) · [Short tests](tables/version-windows.md)

### Which misses were already released?

Across 16 requests, I varied width, thread budget and angle order under the recorded inclusion draw, comparing ordinary QR, support QR and direct weighted solves. Independent dense LU checked **34,656 returned columns** from 48 full solves. All 48 changed the HH operator once. The initial sample identified row 2842 in every case. Support QR prompted the rebuild during the first HH batch in all 16 cases. Ordinary QR prompted it during the first batch in 11 and later in five. Direct solves prompted a first-batch change only once.

Of 5,776 HH directions with ordinary QR, 318 failed E across 12 requests. Every P and F check passed. The direct and support controls passed all three checks on all 11,552 columns each. For ordinary QR the operator contribution to E alone stayed within the limit on all 318 failures. The retained contribution exceeded it on 80. On 238 both terms individually passed, yet the combined residual failed. The terms are measured on a common denominator. Their maxima need not occur on the same row and cannot simply be added.

| Position relative to the rebuild | Ordinary HH directions | E misses |
|---|---:|---:|
| Previously released batches, old operator | 528 | 235 |
| Batch containing the change, new operator | 1,076 | 36 |
| Later batches, new operator | 4,172 | 47 |

The 36 misses in the middle row occurred in accepted reconstructions. **None occurred in the four complete direct recoveries** in the following table. The four cases changed operator with stored basis vectors. The previous basis was discarded in every case. All 144 replacement directions agree exactly with their direct controls, checking mesh, incident vector, fit, final operator tolerance, assembly draw and coefficient fingerprint. Pre-rejection and recovery times come from instrumented batches. The assembly column is a subset of recovery and must not be added again.

| Order and width | First position | Prior basis | Failed checks | Recovered columns | Before rejection, s | Recovery, s | Of which assembly, s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Grid, 34 | 102 | 26 | 7 | 34 | 0.077 | 5.958 | 5.270 |
| Grid, 36 | 108 | 27 | 14 | 36 | 0.068 | 6.658 | 5.940 |
| Grid, 38 | 114 | 29 | 23 | 38 | 0.066 | 5.438 | 4.757 |
| Offset +0.375°, 36 | 108 | 28 | 15 | 36 | 0.079 | 6.736 | 5.904 |

A future recovery policy that needs one consistent operator across the entire request must explicitly address earlier releases. Repairing the current batch cannot revisit already returned columns. The live solver did not mix different operator versions within a reconstruction.

[All released batches](results/replay/released.csv) · [Per-run version and error counts](tables/version-paths.md#errors-by-operator-at-release) · [Instrumented recovery times](results/replay/batches.csv)

## Verify the threshold independently

The margin at 129° is small enough to require an independent check. I repeated the complex dot product for row 2842 with 56 and 80 decimal digits using the actual binary64 row, right-hand side and coefficients. I rebuilt the denominator using the independent dense matrix's maximum-row sum (row 2525) and the incident and solution infinity norms. The two calculations agree to better than 1e−44 absolute in all six single-angle tests. The input and solution vectors round-trip to their recorded SHA-256 hashes.

| Direction | 80-digit row ratio on omission | On inclusion |
|---|---:|---:|
| 128° | 9.963777407325e−13 | 9.963777407325e−13 |
| 129° | 1.000114564951e−12 | 2.388146233590e−16 |
| 205° | 1.192430882804e−12 | 2.486883233549e−16 |

This check establishes that the near-threshold 129° failure exists in the stored data, even after removing binary64 dot-product error. It tests a single row. The ordinary all-row maxima can be higher when the limiting row changes after recovery. The material kernels and LU were not recomputed in decimal arithmetic.

[High-precision calculation](scripts/threshold_129.py) · [Unrounded ratios](results/replay/windows/precision.csv) · [Short vectors](results/replay/windows/vectors) · [Stored physical and norm rows](results/row_check/coatSkewP3-w-off.csv.gz)

## Shortest verified requests for the draw-dependent change

The [short experiments](tables/version-windows.md) isolate three questions. Twenty-four numerical runs and twelve new same-mesh dense references yielded 2,952 checked vectors. All field checks passed against both the short and full-grid channel peaks. All cases use four threads, both polarizations, weighted fitting and the original 4,500-unknown skewed P3 mesh.

### A single direction can force a different factor

With angular compression off, a one-angle request suffices. The physical HH error at 129° is only about 0.013% over the threshold in the omission case. Keep the unrounded values and test the neighboring passing angle.

| Direction | Omitting row 2842 | Including row 2842 | Rebuild on inclusion |
|---|---:|---:|---|
| 128° | 9.963695e−13 | 9.963695e−13 | No |
| 129° | 1.000129e−12 | 8.598078e−15 | Yes |
| 205° | 1.192428e−12 | 1.676944e−14 | Yes |

### The smallest public angular request can expose error

With the inclusion draw, width 32 and the 31 directions 0°–30°, QR was never invoked. All paths passed. With 32 directions, 0°–31°, ordinary QR accepted its first HH batch without a rebuild. **31 of those 32 HH columns failed E** in the dense comparison, peaking at 1.948e−12. Support QR caused an immediate operator rebuild and passed. Direct solving passed without rebuilding. Changing the 32 directions to 301°–332° caused a rebuild with either QR variant, and both passed. Extracting a failing interval from a long request does not preserve the original projection history.

### One added direction reaches the recovery boundary

Keeping a width of 34 and starting at 0°, the 129-direction prefix ending at 128° did not trigger the version change. At 130 directions the last batch extends through 129°. A single sampled violation in that batch triggers full recovery of its 28 directions with 26 basis vectors previously retained. The appended 129° direction is the first over-limit physical direction on this grid. All 28 replacement solutions match the same-version direct solve. The 136-direction prefix has the seven-rejection, 34-direction recovery described above. Both recovered requests retain 63 E misses in the preceding three ordinary batches. These are the shortest **verified** prefixes for the onset and the complete 34-direction recovery in this ordering. The three support and direct prefixes pass all checks.

[Short draws and full solver outputs](results/replay/windows/outcome.csv) · [Per-channel errors](results/replay/windows/accuracy.csv) · [Reproduction script](scripts/sample_windows.py)
