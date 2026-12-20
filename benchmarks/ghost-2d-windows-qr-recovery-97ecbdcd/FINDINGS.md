# What the patch changes on Windows

## Where the new checks help

The five Linux examples test different numerical mechanisms. At half frequency, support QR alone sufficed. On the 1 GHz forced tile case, only R applied the support change on the tiled path. No retained correction was required there. At nested εᵣ 100 and 200, Q retained the earlier error. R's checked correction of VV basis solutions removed all backward and field misses with the weighted fit. The εᵣ 400 diagnostic also improved on these equations. Its condition estimate remained above the native 1,000,000 limit on all arms, including the reference. All strict attempts therefore stayed rejected.

For R at four threads, the first and second VV basis batches on εᵣ 100 and 200 contain 33 and 7 solved directions. The factor telemetry counts the width of an updated batch. Those 40 columns are basis directions. They do not represent 40 final angle failures. On εᵣ 400 the first 33 directions were corrected. The [factor records](results/factors.csv) and [per-attempt samples](results/refinements.csv.gz) distinguish the solve, check and retry paths.

The distinction matters at fixed fit. On the standard εᵣ 100 case, all arms still failed every equilibrated check. R eliminated two VV field misses at 54° and 55° and added 17 at 119–121° and 211–224°. The peak dropped from about 6.25e−10 to 6.12e−10 while the count rose from 244 to 259. A separate high-accuracy reference probe on those 19 changed angles kept all 17 additions above the limit. Their operator contribution was large enough to account for those misses even after allowing for the other measured terms. Reducing solve error exposed field errors previously masked in part by cancellation.

## What still limits accuracy

[CATALOGUE.md](results/CATALOGUE.md) lists the 17 priority labels and every other Phase 4 request. The 17 labels cover seven distinct full grids and ten fits. All ten retained the same acceptance masks in Q and R. A failure can appear twice, once as an absolute miss and once as an added miss relative to B. Counts from these rows must not be summed.

| Case | Decisive observation |
|---|---|
| F005 | Weighted asymmetric P3 gave 103 HH physical misses at 129–231°. The worst was 1.19227e−12 at 205°. The operator term exceeded the limit on all 103. A single incidence at 205° sufficed. |
| F013 | Weighted asymmetric high-contrast VV gave 123 field misses at 164–286° with both backward checks clean. All 123 had an operator field contribution greater than the tolerance plus the remaining observed terms. |
| F019 | Weighted P2 reduced the HH equilibrated maximum from 3.184e−12 to 1.503e−12 but missed all 361. The retained part on R peaked at about 7.33e−16. Tight fitting passed this request. |
| F020–023 | P3 weighted missed 134 VV equilibrated, 15 VV field and 361 HH equilibrated. Tight missed all 361 HH equilibrated. A single 198° angle with no QR attempt retained all four failures, including a weighted VV field error of 1.0223e−10 using the original channel peak. |
| F032 | Weighted P3 HH had 45 field misses on B and 50 on Q and R. The maximum fell from 1.391e−10 to 1.177e−10. R with angular compression off had the same 50 misses. A 32-angle request at 198–229°, width 31, retained two of the introduced angles. |
| F053–055 | On `coatHighN96`, weighted and tight HH both missed all 361 equilibrated columns. Tight HH field misses rose from 110 on B to 119 on Q and R. The operator contribution was large enough to account for all 119 on R. |
| F093–098 | On `coatHighN55`, weighted VV had 171 field misses. Weighted HH equilibrated went from 217 to 210 by clearing 26 and adding 19. Weighted HH fields rose from 48 to 49 with an addition at 83°. Tight HH still had 46 equilibrated misses. |

The suffixes N55, N56 and N96 denote the second segment property on both contours. These three geometries use the same constitutive inputs, εᵣ = 40 − 0.06i and μᵣ = 1. They differ in discretization. The nested εᵣ cases change material values.

The [field decomposition](results/field_attribution.csv) uses a new dense assembly and the actual linear far-field map. Its operator-dominance counts are conservative for the observed complex split. On F021 all 15 VV fields satisfy that criterion. The largest weighted P3 field change between R and R with angular compression off was below 9.46e−15 of the reference peak. Neither a better QR nor extra iterations against the same retained operator can be relied upon to cure these cases.

## Which crossings depend on reference roundoff

The official comparison always uses the original double-precision LU. The additional [sensitivity study](results/reference_sensitivity.csv) tests which crossings are robust to improving the reference residual. It never changes the official counts. The [component checks](results/reference_checks.csv) use fresh LU factors and independent 96-digit spot evaluations on selected rows.

The five added F032 HH angles in the full request are 68°, 69°, 221°, 222° and 268°. At 68° and 69°, four-thread R's discrepancies were 1.000199 and 1.000155 times the limit. With the extra reference check, those ratios were 0.999423 and 0.999472. The other three stay above one. These last three provide stronger regression examples. They also fail with reconstruction disabled. At εᵣ 200 and 138° the same B field was just above the original limit at one thread and just below at four. The independently adjusted estimates at both budgets were just above. R was about 0.061 times the limit.

Dense agreement here is a test of the discretized equations. Neither this check nor the sampled acceptance test certifies a full electromagnetic solution on an arbitrary mesh.

## Recovery and resource behavior

[replay.csv](results/replay.csv) and the [individual traces](results/diagnostics/) cover nine intentional failure cases. The test forces the exception after successful work to distinguish a real replay from a first-attempt dispatch. The injected failures demonstrate control flow. They are excluded from measured failure rates and all clean timing tables.

| Injection | Outcome |
|---|---|
| Correction failure with 0.78 GiB allowance | Dense estimate 0.626 GiB fell outside the unchanged 20% margin. Fresh tiles passed. Maximum field error 2.13e−12. |
| Correction failure at 0.55 GiB | The same dense estimate exceeded the allowance itself. Fresh tiles passed. Maximum field error 6.21e−11. |
| P2 with dense admitted | Dense replay matched the independent dense fields exactly. |
| P2 with admitted dense solve then failing | A simulated late allocation error caused a fresh tile replay. It passed at 2.53e−13 maximum field error. |
| Deliberate integrity failure | Tiled replay used the integrity recovery scope, then cleared it. All columns passed. |
| Second-frequency failure | Five successful batches were discarded. The 1.00 and 1.01 GHz requests replayed all eight batches and returned 16 checked columns. |
| Explicit compressed failure | The original correction rejection propagated. |
| Cancellation | The interruption propagated. No replay or partial field was delivered. |
| Tiled replay also failed | The final hierarchical error retained the original correction exception as its cause. No partial result was delivered. |

All six successful replays, 56 columns in total, passed the full-row and field checks. The failed factor was no longer live by the first solve of each replay. The original advisory text can mention a dense override that fits the raw budget even when Automatic refuses it on the reserved margin. Reviewers should distinguish these decisions when interpreting logs.

At each thread budget, 53 synthetic QR and 35 tile checks exercised exact support, restart, storage and failure behavior. A nonzero 1e−310 excitation survived direct fallback. Basis or tolerance changes discarded the old span and retried all 80 test columns. Optional reservation denial, hard allocation failure and cancellation were tested separately. Synthetic row tests show why sampled validation cannot certify all-row accuracy. One residual passed both full norms near 7.24e−13 while a sampled test reached 1.45e−12. Another was invisible to the sample with a full error near 4.995e−10. The combined check rejected both. These were deliberately constructed algebraic controls.

Read [METHOD.md](METHOD.md) for metrics, denominators, batch accounting and the limitations of these diagnostic cases.

## Direct solves and tiled controls

The [direct masks](results/direct_masks.csv) separate a reconstruction failure from an inaccurate solve of the retained system. For weighted nested εᵣ 100, switching off angular compression in B or Q leaves 96 VV equilibrated misses. With automatic compression, 70 of those 96 disappear and 17 different misses appear, for a total of 43. R clears both direct and automatic requests through retained correction. On εᵣ 200, B and Q retain the same 301 equilibrated misses with either RHS setting. R clears them. The weighted half-frequency HH and forced-tile HH misses on B disappear with compression off. For the forced-tile run, they also disappear on R with compression active. Q leaves the tile implementation unchanged. The εᵣ 400 direct result remains diagnostic.

The larger forced-tile checks below use four threads, 1 GHz, 361 angles and both polarizations. Each counts one solve per arm. All R columns also pass directly. Compare [the actual budgets](results/forecast_comparisons.csv) and [the factor records](results/factors.csv) before applying any timing result to a memory-constrained job.

| Request | N | Misses on each B and Q | Misses R | R checked correction | Added tile coefficient requests | Added retained MiB | Added forecast MiB |
|---|---:|---|---:|---|---:|---:|---:|
| Asymmetric P3 | 4,500 | 20 HH equilibrated | 0 | None | 1,440,000 | 22.11 | 35.35 |
| Nested εᵣ 100 | 3,320 | 39 VV equilibrated | 0 | 33 + 7 VV basis columns | 1,062,400 | 16.32 | 26.62 |
| Larger coating | 7,752 | 247 HH equilibrated | 0 | None | 2,480,640 | 38.09 | 60.90 |

The added coefficient count is 320 times N for these tiles. This is consistent with 64 VV and 256 HH sampled rows. The counts are logical coefficient requests across both channels. The retained figures sum channel payloads, including a spooled partner. They do not predict simultaneous peak working set.

On the weighted F032 grid the batch width matters. At one thread the B/Q/R HH field counts were 53/49/49 at width 128, 45/50/50 at 192 and 46/48/48 at 256. The four-thread counts were 53/50/50, 45/50/50 and 45/50/50. Both directions of change occur with the same geometry and limits. Every tested width still failed.

## All 61 additions against the original baseline

The archive comparison uses each distinct grid, budget and requested fit once. [All changes](results/archive_transitions.csv.gz) cover 2,090 columns where at least one metric flipped. The union has 61 additions, 1,465 removals and 564 changes on already-failing columns. In the main archive set all Q and R masks agree. The 61 additions relative to B consist of 51 field-only, eight equilibrated-only and two joint errors.

The new [angle-by-angle evidence](results/archive_additions.csv) links the field split, compensated sensitivity and operator terms to each addition. Of the 53 added fields, 48 had an operator term greater than the limit plus all other measured terms. Of ten added equilibrated failures, eight had an operator term greater than the limit plus the retained term. This explains how a small change to the solve can expose a larger pre-existing approximation error. It does not establish which solver is best outside this test set.

The alternative dense reference kept 50 of the 53 B-pass to R-fail field changes. A compensating residual evaluation kept all ten of the corresponding equilibrated changes. The two joint errors held under both tests. In total **58 of 61** additions retained their classifications. The three sensitive observations are as follows. Ratios use the 1e−10 field limit.

| Request | Channel | Angle | B original | R original | B after reference adjustment | R after reference adjustment |
|---|---|---:|---:|---:|---:|---:|
| full032 weighted | HH | 68° | 0.995841 | 1.000199 | 0.995060 | 0.999423 |
| full032 weighted | HH | 69° | 0.994698 | 1.000155 | 0.994027 | 0.999472 |
| full046 weighted | VV | 295° | 0.999930 | 1.000033 | 0.996490 | 0.996593 |

The reference probe also found two sensitive **shared** VV field failures on F093 at 66° and 83°. These differ from the **added HH** failure at 83°, which survives the probe. The three primary official limits remain unchanged.

### Repeated processes

On F046 at 295° the four-thread identical-seed trials exceeded the limit in two of four B, one of four Q and two of four R processes. The number of VV misses alternated between 64 and 65. A change in arm can have either sign depending on the trial. All four one-thread repeats on each arm gave 65. An isolated 295° request with no angle basis reproduced a miss on every arm even at the original full-sweep scale. This is weak evidence for attributing an added failure to R. The original 64 failing angles reproduced.

On F053 weighted HH, four one-thread runs on each arm produced one digest per arm. At four threads Q and R each had two distinct full field digests across four runs at the same observed validation seed. The largest within-arm difference against the first four-thread capture in HH was below 2.42e−14 of the dense peak. Every run retained all 361 equilibrated errors. B had ten field misses and both QR paths had zero. The [repeatability table](results/repeatability.csv) distinguishes a change in bits from a change in the pass mask. No cause is assigned to a specific BLAS kernel or scheduler event.

## Reproducing the new standard-fit VV regression

The original nested εᵣ 100 grid has a VV peak at 92°. In the first 256 columns B and Q have 145 field misses and R has 160, with 17 additions and two removals. The remaining 105 contribute the same number on all three arms. Direct angle solves change the B and Q count for the whole grid to 262. R stays at 259. The field mask for R matches the direct result here. All arms have 722 equilibrated misses under this fit.

One-angle attempts at 120° and 218° failed the field limit on every arm. They do not isolate a regression. The 32-angle request at 200–231° loses the large part of the channel. Every arm fails on all 32 with this local peak. Using the full peak alone would show eight additional R errors. Extending the request while retaining a first batch of 32 yields an added miss with **both** definitions.

| VV angles | Width | Local field misses B/Q/R | R additions vs Q with both peaks |
|---|---:|---|---|
| 88–119° | 32 | 1/1/1 | None |
| 200–259° | 32 | 24/24/28 | 224° |
| 200–263° | 32 | 27/27/30 | 223–224° |
| 0–255° | 256 | 145/145/160 | 119–121° and 211–224° |

These counts matched at one and four threads. At 224° in the 60-angle request, four-thread Q and R reached 0.99910 and 1.05746 times the local field limit, or 0.94655 and 1.00183 times the full limit. Use the 64-angle example at 223° for more margin or the complete first batch to reproduce all 17 additions. The 60-angle example is the shortest tested successfully with both scales. No claim of global minimality follows.

The exact jobs are in [plan 24](plans/24-nested.json) as `vv200n60t4`, `vv200n64t4` and `vv0n256t4` with matching one-thread jobs. See the [draw and boundary records](results/robustness.csv) for both scales. This is a change of one metric on already failing equations. It is separate from the 61 B-to-R additions in the Phase 4 cohort.

## Batch safety and consistency across a sweep

A historical F005 sampling pair let the normal solver reach the generation guard with a real P3 asymmetric coating. This test supplied recorded validation draws. It neither forced the refit decision nor injected a solve failure. In all cases the target is the original mesh and uncompressed equations.

The relevant HH row is 2842, using zero-based indexing. Omitting it in the recorded draw left 103 HH physical misses in R. The draw including it triggered a numerical refit from 1e−12 to 1e−13 with the normal native code. On the automatic 256-angle first batch, R retained one returned version and cleared those misses. HH requests rose from 7,755,781 to 13,500,893 and rank from 36 to 142. A changing sample set can therefore affect accuracy and cost. The two seeds drew different sets of 64 rows. Other rows changed too, so the comparison cannot isolate the effect of row 2842.

The main contrast is between a complete retry of the current batch and a complete replay of already returned batches. The following results use the original draw containing the problem row. [Per-batch data](results/version_batches.csv.gz) include the measured versions on entry and exit, all solves, timing of the changing call, sample rows and coefficient comparisons. [Summary](results/version_comparisons.csv) gives the number of previously completed angles. The complete process returns all columns together.

| R request | Threads | HH angle of first refitted batch | Earlier returned HH columns | Behavior |
|---|---|---:|---:|---|
| Automatic width 16 | 1, 4 | 128° | 128 | All 23 HH batches ran with reconstruction suspended |
| Automatic width 26 | 4 | 104° | 104 | All 14 HH batches ran with reconstruction suspended |
| Automatic width 27 | 1, 4 | 27° | 27 | A six-direction solve refitted the operator. The whole second batch was solved again |
| Direct width 36 | 4 | 108° | 108 | Refitted during a 36-column direct call |
| Automatic width 36 | 4 | 0° | 0 | Refitted on the first call |
| Automatic width 31 | 4 | 0° | 0 | Refitted on the first call |
| Eight automatic widths from 32 to 128 | 1, 4 | 0° | 0 | Refitted on the first call |
| Automatic width 36, starting at 72° | 1, 4 | 72° | 0 | Refitted on the first call |

All six R runs that returned HH batches on two versions passed the dense checks. All 2,166 HH coefficient vectors in these six runs were nearer the expected direct control. The largest relative distance to that control was 8.05e−15 or less. The smallest distance to the opposite control was above 2.23e−11. The RHS values agreed byte for byte. These are measured outcomes on a deliberately selected draw.

### The 27-column case

[Plan 25](plans/25-small.json) contains `version4w27a0-Rw` and its one-thread equivalent. The first 27 angles retained 13 directions on version 0. The next six-direction solve rebuilt the operator in place, changing its tolerance and generation. At four threads the proposal reached just 7.78533e−13 with no per-column failures. A policy checking only that number would have accepted the proposal. The version guard discarded the span and retried all 27 angles on version 1. The changing solve took 6.13 s, the complete direct retry 0.096 s and the observed batch 6.26 s. These are instrumented, nested times. The next batch started with a new 13-direction span. See [solve calls](results/calls.csv.gz) and [proposal checks](results/checks.csv.gz).

The patch computes a tentative reconstruction using the previous basis and the new solve *before* testing the version match. On this path the tentative result is discarded. I found no delivered column using a combined old and new span. I did observe a returned sweep containing whole earlier batches on a previous operator. Q also exhibited the width-27 transition. Those are distinct review questions.

If the invariant forbids even a temporary cross-generation product, check the version immediately after the basis solve and before forming the candidate. If a complete request must return one operator generation per polarization, this path also needs to replay earlier batches. Test that policy under normal memory admission with the same draw. There is no reason to weaken validation to avoid a retry.
