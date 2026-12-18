# Native Windows QR validation · research log

## 2026-12-16 UTC

### 02:55–03:02 · Preserve evidence and reproduce before applying any code

Verified SHA-256 of the previous local distribution, `1d16065a8d7c876f227628852ab201081c05778705751f42ff050f08a850db56`. Left that folder and its private records in place. Fetched only the requested comparison commit. Created two new detached checkouts at `9031e3af37857db4cd78c330b57722d0f03885a4`. The original two clean `1d5501c38f8ac1cfdad332112dba51587b389874` worktrees remain available. Only previous input and evidence records are read from `62c42d35bae5956856ecae67f4eb566c18cd4758`.

Repeated the original six-process coatLarge auto study in fresh folders in each revision before making any patch. Preserved both raw sets. The pinned tracked far DLL changed from 7ed3b90e to 1bf5122f. Updated the revision and DLL assertions in copies of the prior harness. The first baseline reduction caught one stale DLL assertion in the offline records reader. Corrected it in the private copy, then reran only reduction. Both runs matched in all 2,888 full column records, solution hashes, fields and numerical classifications. Standard had 722 equilibrated misses per budget. Tight had 202 HH misses per budget, all in columns 0–255, worst at 74° with 4.418529565638001e−12. Both differ from the supplied Linux tight result of 28.

The product's public batch-size validator permits 1–256. The 361-column request requires a separate low-level diagnostic, with the public 256 limit retained. The referenced review ZIP was not visible among the local attachments at the start. Requested its location and continued the independent baseline work.

### 03:03–03:12 · Three standard-code paths before QR trials

Built the Phase 4 worker from the previous independent audit routines. All live jobs use the pinned native library, strict gate, condition estimation, double precision, the specified 1,024 cutoff and the original storage checks. Timings exclude numerical instrumentation. Reused the Phase 2 private dense-reference allocator after checking its hash and self-tests. It charges the complete matrix at admission and changes only the backing store of the separate large dense reference. No compressed job uses it.

With the existing automatic reconstruction, each thread budget had 722 standard, 202 tight and 245 weighted equilibrated misses. The latter 245 split across 236 first-batch and nine second-batch HH columns. Worst at 74° for each fit. The dense-scaled retained term was 4.1648e−12 at that angle. Peak equilibrated errors were 8.29249e−12, 4.41853e−12 and 4.61630e−12 respectively. With RHS compression off, both tight and weighted cleared all 722 columns, while standard missed every equilibrated check. Physical and field tests passed for all six configurations.

First-batch QR saw 5,832 rows including 1,960 exactly zero rows. The rank-29 full-batch basis had a maximum component of 0.04446 on the zero rows. The projected second batch then had 3,900 active rows. The 32-job mesh study started at 03:11:38 UTC. The 1d5501c and 9031e3af baseline records are identical to the archived 2,888 original records.

### 03:15–03:17 · Located and verified the candidate

Owner identified `benchmarks/ghost-2d-windows-fit-9031e3af`. Resolved to `9253e580a9db8fccbd4b1fd1bb369d9631de5c24` and read the two source blobs directly. ZIP integrity passed, and the standalone support patch matches its archived copy byte for byte. See `patch.json`. Applied only `support-9031e3af.patch` to the second clean detached 9031e3af checkout, after collecting the unmodified failure. The three production files are stored with CRLF. A generic `diff --check` flags CR as whitespace. The supplied `core.whitespace=cr-at-eol` check, reverse-apply check and all four Git blob IDs confirmed the patch including the ignored new test. All five supplied tests passed. No changes to the control or to branches.

### 03:17–03:22 · Unmodified mesh series and four-thread candidate

All eight additional mesh references completed. The first detected tight / weighted auto misses in this ladder are 101 / 126 HH columns at 240 per contour (2,952 unknowns). Miss counts vary nonmonotonically. At 600 per contour weighted auto misses 313 while weighted direct still passes, with peak E = 8.64e−13.

The candidate ran at 03:20 UTC. Its four QR proposals have 3,872 rows each, 1,960 fewer than the system. The native event independently reports 7,840 skipped row occurrences. Ranks added per channel remain 29 and 7. All nine inactive controls (disabled auto, disabled direct, enabled direct across fits) matched their respective clean controls for every solution, retained residual, field, mesh and excitation hash. Tight + support passed all 722, peak E 2.70007e−13. Weighted + support passed all 722, peak E 5.38662e−13. Standard + support missed all 722, peak E 4.24722e−12. Maximum retained E per variant is below 2.21e−16 with support. Peak normalized field differences are 2.01e−12 (tight), 4.46e−11 (weighted), 1.80e−11 (standard). Exposure is in the operator contribution once support is enabled.

### 03:22–03:29 · Identity, guards, and the high-contrast pilot

At one thread the 722 / 202 / 245 baseline equilibrated failures and 722 / 0 / 0 support results match four threads. `identity.py` also verifies every numeric comparison array across the 18 inactive runs. Initially requiring equality of *all* internal sweep metadata caught different sampled maxima. GHOST independently draws a 63-bit seed for each joint assembly. Inspected both the source and recorded seeds, and retained the exact telemetry separately. All unmatched events here differed only in the sampled maximum. No seeds were fixed.

Manifests 01–19 separate audits from plans 20–27, which preregister alternating paired timings in randomized cell order. A static input check caught two later study inputs absent from the original Phase 2 catalog. Added `prepare_lab.py` to generate a separate input-only adapter in private storage with the original archived magnetic and nested definitions plus analytically tractable circular and transfer cases. All 164 distinct planned input forms preflighted. Added direct support and state tests. A first test fixture lacked two event counters. Initialized them on that synthetic factor and repeated all tests, leaving GHOST untouched. All 360 proposal and 48 state tests passed.

On high-contrast coatHigh at four threads, standard support QR produced 247 field misses versus 221 with existing auto and 247 direct. Both improved fits passed all three metrics. Investigate the field error vectors for cancellation before ascribing a failure to QR.

### 03:30–03:37 · Component isolation and Linux comparison

All 26 additional coatHigh standard field misses are HH at 277°–302° for both thread budgets. All 26 also fail direct. The ordinary QR increment is opposed to the direct discrepancy in every one, with median cosine −0.957 at four threads. The support solution differs from the uncompressed field by at most 2.23e−14 for that HH channel. This is a real regression in release counts and an example of cancellation concealing operator error.

During instrumented accuracy work only, separately launched fresh diagnostic replays with the original full H-matrix checks. The first diagnostic launcher resolved the older Phase 2 worker after setting up its import path. The pilot stopped before starting a solver. Bound and checked the local worker before adding Phase 2 to the search path. Subsequent replays check full solution, retained residual and field hashes. At 74° tight auto HH, projected excitation contributes 4.16472e−12, of which 4.16455e−12 comes from inactive rows. Basis-solution propagation contributes 5.87e−17. Support brings the representation term to 1.61e−16 with exactly zero inactive contribution. No cause is inferred from the Linux angle alone.

Both Windows thread budgets passed all 4,332 weighted + support columns over the six original coatings. Maximum P 6.177e−13, E 5.387e−13 and peak-normalized complex field 4.461e−11. Recomputed the supplied Linux JSON / NPY counts 722, 28, 47, 0, 0 and cost ratios +8.495% / −41.629%. The two weighted trials are distinct. The six snapshot hashes and settings match. Peak cross-platform dense field difference on coatLarge is 1.52e−13, while weighted support VV differs by 4.35e−11. Weighted max rank / coefficients were 39 / 12,345,889 on Linux and 40 / 12,041,256 here. The data do not isolate compiler, kernel or hardware effects.

### 03:37–03:47 · Angular width and regression qualification

The attribution run completed with 8,060 checked vectors and exact matching of all associated delivered solutions. During accuracy-only work ran the full native tools/GHOST/tests suite in independent processes. The baseline passed 188/188, disabled and enabled passed 193/193 each with no skips. The synthetic state tests are separate. Timed jobs will run without concurrent diagnostic or test workloads.

Width 128 ordinary auto clears all tight and weighted columns but peaks at E 7.57e−13 and 9.54e−13. Width 192 produces 175 and 192 HH misses, with the peak moving to 107° for these two fits. Support directly controlled both. Both budgets agree. The 361 input cap is explicitly tested and respected. The low-level 361 stress reaches a single rank-31 reconstruction per channel. A downstream reducer assertion originally counted public projection sections instead of logical sweeps. Aligned the assertion with 361 / 0 / 361 / 0 logical counts and retained both public sections as well as the two measured reconstruction calls.

Added unmodified single-frequency job execution in an auxiliary continuous driver for an additional 1–10 GHz series. It uses the original airfoil input and frequency-dependent global mesh, with strict acceptance and condition estimation throughout. It will compare cumulative memory use in one process with isolated frequency jobs. Four clean paired contrasts are specified before those measurements.

### 03:48–04:10 · First offline checks, angle ordering and storage validation

The offline reader verified 141,512 captured columns, including per-angle field fingerprints, dense comparisons recalculated from saved numerators and denominators and full angular coverage. To aid independent review, built a standalone angle inspector from the primary trials and checked all 18 combinations in a browser, including keyboard and narrow-window tests. See [primary results](PRIMARY.md). The retained equilibrated audit misses 32 tight and 75 weighted failing columns. The independent dense audit remains necessary.

All 56 order trials completed. Rotating or reversing produces 194 and 219 tight and weighted E misses. The stride permutation gives 0 and 7. Offsetting the grid by 0.375° gives 12 and 30. All these tight and weighted support runs pass at both budgets. In the strided order the proposal count and skipped rows do not coincide with the number of accepted batches, so both are recorded independently.

Compared paired in-memory, single-channel disk-spooled and owned file-backed matrix references on the original 1 GHz airfoil. The three 2,940-unknown systems gave identical mesh, B, X, residual comparisons, L2, numerator and denominator arrays. Splitting channels altered the last digits of the projected dense fields (VV 2.724e−15, HH 2.908e−15 of the respective peak). File-backed and ordinary split results match bitwise. The auxiliary reference process uses full solver estimates for the mapped matrix. Aggregated work for the separate-channel references uses both actual channel profiles and first-channel entry memory. All original profiles are retained locally.

The 9 GHz unmodified auto replay rejected 25 HH columns out of 256. Maximum checked 1.873e−12, sampled 2.310e−14. The first reconstruction check completed at 3.652 s. The complete retry took 5.952 s and the remaining 105 columns went direct. This 9 GHz run is instrumented. Wall-time ratios use later clean matched pairs only.

### 04:10–04:20 · 9 GHz recovery and the independent assessment of trial checks

The 25,612-unknown, unmodified 9 GHz solve finished its dense replay. All 722 delivered columns passed P/E/F for both automatic and off. Both recovered HH solution hashes match the direct solve. The two VV solution hashes differ. The largest delivered normalized field discrepancy was 2.45e−12. The coefficient relative L₂ difference reaches 1.46e−10 for HH despite the much smaller field and backward errors. Coefficient relative L₂ has no user-specified limit. Preserved the four high-degree nodes warning. Peak LU working set was 10,936.51 MiB. The 10,495,592,704-byte matrix and independent residual spool were each charged in the original budget where applicable.

A second compact export covered 286 complete processes, 178,334 audited solver columns and 28,158 LU columns. The verifier checked the three limit decisions, 101,038 native trial decisions and the dimensions of 240 reduced proposals. Found that aggregate counts can hide a new failure under a different metric on an already failing column. Added per-limit joins and comparisons of exact angle sets. For the 26 matched configurations so far, ordinary-to-support QR cleared 2,428 weighted and 1,974 tight column failures. Standard retained 14,546 aggregate failing columns.

Added a separate, untimed high-band tracing procedure for discarded reconstructions. It inspects the actual QR inputs and solver error checks, verifies return hashes against the independent captures, and runs dense LU for rejected trials. It changes neither the acceptance decision nor recovery. The 8 GHz original run checked five failing columns at 47°, 48°, 235°, 242° and 243°. Its peak sampled error reached 1.08e−12. Seeds are allowed to vary in every replay.

### 04:21–04:42 · Baseline high-band completion and extra coatings

Baseline automatic rejected 5, 25 and 17 HH vectors at 8, 9 and 10 GHz respectively. All 47 angles, ranks 73/77/83 and final field hashes match Phase 2 diagnostic control at `62c42d35`. Different seeds can yield different sample maxima. The three independent dense runs took 264, 425 and 497 seconds including full comparisons. Their peak working sets were 8,712, 10,937 and 13,324 MiB. All 4,332 returned columns for automatic and direct passed all three limits. The returned HH coefficient hashes match direct in all six batches.

An auxiliary replay assertion compared the SHA-256 of `−(Ax − b)` with `b − Ax`. The first 1 GHz pilot stopped after the solve. Preserved its folder. Repeated with the two raw arrays, kept their original digests and checked each real and imaginary number. All values were exactly equal. The only differences were signs of exact zeros, 42,474, 14,545, 27,527 and 11,576 by batch. The additional replay retains this test without weakening comparison of the actual delivered data across processes.

All 2,166 columns on the shifted, skewed high-contrast and mixed additional coatings passed for each of weighted support and tight support. At ordinary auto the offset mesh had 10 tight and 16 weighted E failures. At standard fitting the new skew case introduced a field failure at 149° and the mixed problem cleared eight and introduced seven HH field misses. For each new failure the direct comparison also exceeds the field limit. Prepared plans for short angular windows containing a peak of the original dense HH response. Added a higher-cost P2/P3 block on the original coatLarge snapshot to avoid inferring its behavior from smaller high-order meshes.

### 04:43–04:54 · High-order counterexamples

The P3 skewed coating at constant panel counts produced 103 HH physical failures from 129° to 231° for all three weighted paths. At 205° weighted support, P is 1.19226719e−12. The retained residual gives 1.675e−16 and the approximate versus dense operator gives 1.19228739e−12. The sampled live value here was only 4.436e−14. Weighted ordinary auto also has 266 E misses, which support clears. Tight support passes this mesh. Prepared single-angle runs at both budgets, a second full-grid budget, a replay of the original row samples and an independent high-precision sum of the controlling row.

At P3 on the unskewed high-contrast coating, both weighted and tight support fail E on all 361 HH columns. Weighted fails F on 149 VV columns and tight on 139 VV and 136 HH columns. Each fit has the same principal failures with compression off. At P2 this coating is close to the field threshold with weighted support (9.533e−11), while ordinary weighted auto fails 18 field checks.

Added separate follow-up plans for high-order confirmations, measured costs and a count ladder varying the original subdivisions. The original scripts are frozen. A separately hashed adapter changes only the contour counts for those studies. The same unmodified source and supplied patch are used throughout.

The original large coating at 0.62, 1.35 and 2 GHz showed 210, 167 and 33 weighted ordinary-auto E misses. The weighted and tight support runs pass all three frequencies.

### 04:54–04:57 · P1 frequency counterexample and full-support check

At 1.35 GHz on the skewed high-contrast coating, weighted fitting passes P and E in both channels yet misses F on 123 VV angles from 164° through 286°. Peak F is 1.25233e−10 at 255°. Off, ordinary auto and support QR agree on all these failures. Tight support passes. The other tested frequencies on that snapshot (0.62, 1 and 2 GHz) pass with weighted support. Planned a fine frequency neighborhood, a one-thread repeat and independent shorter sweeps. A stricter retained-residual gate alone could miss these field problems.

The separate numerical reduction through block 10 checked 421 processes, 262,808 solver columns, 41,154 reference columns and 159,205 native reconstruction decisions. On the first full-support two-body control all 4,348 rows were present in every projected matrix under both fits. The patch left coefficient and complex-field hashes identical. Standard fails E throughout and weighting clears all of those misses.

### 04:57–05:04 · Full-support control set and a 32-direction trigger

Both dielectric pairs and the single magnetic body have full row support in all proposals. The enabled candidate passed the full row count into every QR. Its B, X and field digests match ordinary auto at the corresponding fit. The tilted geometry omits only two VV rows from each projected batch. HH fields are identical. Relative changes in VV stay under 2.1e−15. Weighted support removes the 722, 713 and 361 standard E misses on the two pairs and the nested fixture, and 82 standard HH field misses on the tilted geometry. The magnetic case passes with both fits. Weighting increases its peak field discrepancy from about 1.9e−12 to 2.8e−12.

Shortened the P1 large-coating sweep to the smallest public total that can request angular QR, `0°–31°` with a 28 + 4 split. The first batch adds 13 vectors in each polarization. Tight ordinary auto misses 20 HH columns and weighted ordinary auto misses 26. Both support variants and both direct solves pass. The four-column tail falls back at proposal selection with automatic compression. No reconstructed column is rejected by the native check. A 31-direction control and other batch layouts are kept separately.

### 05:05–05:14 · Minimal batches and the failed physical row

The 31-direction control with a requested width of 28 called no QR and passed. A single width of 32 also passed, with weighted E at 9.54e−13. The 28 + 4 trigger repeated at one thread with exactly the same failures and peaks as four. One 44-column batch gave 40 tight and 43 weighted ordinary HH misses. The support variants passed. A single 74° direction on the standard fit still reproduces operator error. No angular compression is possible on a single input. The 105-angle separate tail on `coatHigh` does not preserve the previous basis and gives a different field miss set.

The separate weighted-operator replay and independent dense reassembly reproduced all source hashes. On the skewed P3 coating a single excited row, 2842 in zero-based system order, accounts for all 103 physical violations for all three weighted paths. Reconstructed the original 64-row samples using the live tree order and recorded original seeds. Checked the reconstruction procedure against the fresh capture's own sampled rows. None of the three original samples touched the failing row.

Recomputed that row at 205° HH using complex arithmetic on the exact binary64 inputs with 56 and 80 significant decimal digits. P at 80 digits is 1.192266444830e−12 for off, 1.192281031943e−12 for ordinary and 1.192262813039e−12 for support. This excludes the final dot-product roundoff as the explanation. Archived the complete contributing row, X, B and maximum row for reproducible offline sums. One thread gives the same 103 failures and the same weighted solution and field hashes as four.

### 05:14–05:20 · Thread confirmation and frequency neighbors

The one-thread P3 `coatHigh` confirmation gave weighted support 361 equilibrated misses on HH and 149 field misses on VV, union 510. Tight support gave 361 on E plus 139 VV and 136 HH fields, union 500. These counts are the same at four threads and with compression off. The weighted ordinary HH field count changed from 23 to 25 and the tight ordinary VV count from 139 to 140. Retained both measurements. The distinction between fit and QR persists across thread budgets.

For the P1 high-contrast skewed geometry, reused exactly the same mesh from 1.300 through 1.360 GHz at the tested interior frequencies (digest begins `22aa7fe5d455f6d8`). Weighted support fails VV fields 41 times at 1.340 GHz and 123 times at 1.350 GHz, with maxima 1.602e−10 at 298° and 1.252e−10 at 255°. Both pass P and E. The latter reproduces at one thread. At 1.349 and 1.351 GHz the respective peaks of 8.039e−11 and 9.939e−11 pass F. The weighted fit without angular compression gives the same classification. Tight support passes these spot checks. All these weighted fits share maximum rank 43. Full retained operator sizes are identical at 1.350 and 1.351 GHz. Neither the maximum rank nor the size predicts this field failure.

The independent offline recheck through 11-body, 31-confirm and 34-field verified 519 process records including 73 dense references, 322,012 returned vectors, 200,359 original proposal decisions and 500 support reductions. Totals include deliberately failing standards and repeated controls.

### 05:20–05:27 · Reduced regressions and passive resource checks

The shortest public QR input, 32 incidences, reproduces new standard-fit HH field misses on each of `coatHigh`, `coatSkewHigh` and `coatMixed`. Short windows starting at 251°, 138° and 138° retained 4, 1 and 2 of the original new field misses respectively, even after checking the full-sweep normalization. The 246°–277° `coatHigh` pair is particularly clear at 277°, where ordinary F is 9.78655e−11 and support F is 1.00879e−10. The long direct path also misses that angle. A single 205° input in the P3 skewed problem gives weighted HH P of 1.1924e−12 versus tight 2.067e−14 without running QR. The 1,024 cutoff and every numerical limit remained in place.

The first 519 full plans and 145 short jobs had four flat process CPU intervals ≥0.5 s, all in independent mapped dense references. In the 10 GHz dense control the longest was 1.509 s with 3 MiB of process writes and unchanged RSS. The longest gap between launcher samples was 1.701 s at 9 GHz, with 15.625 ms of process CPU and exactly 26,226,688 bytes of additional writes and scratch growth. Of 23 gaps ≥0.5 s, 17 showed scratch growth. These are observations on audit I/O. They do not identify an OS wait or reproduce a pause in the compressed solve. Added separate passive counters and interval exports with the original observations intact.

### 05:27–05:35 · Field witnesses and independent verification

Repeated the single-angle P3 physical witness on one thread. The over-limit result persists. At one incidence the P3 high-contrast fixture also reproduces field failures for both weighted and tight at VV 271°, and E failures at HH 11°. The tight HH field fails at the latter angle too. The P1 1.350 GHz witness at 255° VV remains above F after normalization with the original 361-direction peak. For weighted support requested on a single angle the result is 1.25235e−10. No angular reconstruction is executed in these one-direction cases.

Added `replay.py` to rerun a complete named case against an independent fresh LU. Exercised its offline reduction on three distinct short cases. Verified both normalizations independently on the 204 completed jobs in the first six short manifests, covering 14,890 comparable columns. Tested the aggregation code in memory using placeholders for paired metadata. Only actual Windows measurements enter the results.

Extended the evidence checks to reconstruct every stored anomalous row-block contribution, signed projected field components and rejected trial decisions. Set up the same flat, gap, background and stage-deviation review criteria for the whole airfoil timing as for the separate processes. The criteria do not delete or replace observations.

### 05:36–05:43 · Limits of shrinking a comparison

The first six short plans completed 258 jobs with 61 fresh dense references and 20,066 audited solution columns. All shortened records passed the consistency verifier, including the short and original field normalizations. An incomplete reduction used only these six plans. Of the 22 failure groups known then, 19 reproduced on fewer than 361 incidences.

An attempted 32-angle P3 window from 198° through 229° put ordinary HH 214° at 9.520e−11 on the full peak but 1.011e−10 on the short peak. Its support value was 1.009e−10 on the full peak. The original pass-to-fail change is absent on the short normalization, so this test does not count as a reproduction of the regression. The 256-angle prefix restores the previous ordinary pass at 9.910e−11 and support miss at 1.009e−10 on both peaks. The 347-angle prefix also retains the 345° and 346° changes. For the P2 standard regression three 32-angle windows fail to retain the ordinary pass. The 256 prefix reproduces both changes. Additional minimum windows and one-thread checks were specified for the follow-up.

### 05:42–05:53 · First airfoil candidate observations

Both fresh unmodified auto captures at 9 GHz reproduced the 25 original failed HH columns. Changing only to weighted fitting left the same set. Both patched disabled variants give exactly the original B, X, retained residual and field hashes. Their maximum native check values can differ with randomized validation samples.

For standard and weighted support the 25,612-row HH proposal uses 16,689 rows. The first rank changes from 77 to 78. The maximum component of the first ordinary HH basis on the inactive rows is 0.06451, versus zero after lifting. The second batch adds 24. Both batches pass the live reconstruction checks. HH solves 102 directions, compared with 438 under an initial 77-column trial, full 256-column retry and suspended 105-column tail. Combined over VV and HH, four support proposals skip 35,692 row occurrences. Solver metadata are cumulative within a channel. Only terminal totals or per-proposal increments are counted.

For the standard and weighted controls respectively, the first rejected HH trial took 3.63 and 3.69 seconds through checking and full recovery took another 5.89 and 5.99 seconds. These are instrumented diagnostics. The mapped all-row independent audit of the seven returned solutions started at 05:52 UTC.

### 05:53–06:04 · Dense 9 GHz check and accuracy cost of avoided retries

The fresh independent 9 GHz LU took 577.04 seconds including seven comparisons and peaked at 10,937 MiB. All 5,054 returned solution columns passed P, E and F. The LU's own P and E arrays were identical to the separate unpatched audit in every batch. With support the peak field errors were 2.451e−12 VV and 1.443e−12 HH for standard, 2.105e−12 VV and 8.437e−13 HH for weighted. The standard operator used 90,787,826 requests, maximum rank 72 and 1,267.54 MiB. Weighted used 90,837,523 requests, maximum rank 74 and 1,332.14 MiB. Both inverse totals were 618.44 MiB.

Added an explicit comparison of delivered coefficient vectors at fixed fit. The first extraction attempted to add a missing pre-check time for a suspended batch. Corrected the reduction to sum pre-rejection time only for actual checked rejections. All raw observations remain unchanged.

The weighted HH maximum relative coefficient error increases from 1.00528e−11 at 36° to 4.95753e−11 at 311°. The latter incidence is in the second batch which formerly went direct. At 311° the dense-scaled retained term grows from 1.22e−17 to 8.64e−15 while the operator term remains 8.89e−15. The overall HH field change from the ordinary path never exceeds 1.012e−13 of the dense peak. The coefficient norm is an additional diagnostic. The original three gates apply without change.

### 06:04–06:22 · The effect on coefficients changes across frequency

At 1–6 GHz the four original-airfoil automatic variants delivered 17,328 vectors, all within P, E and F. Ordinary QR already passed the reconstruction gates in that band. For weighting the largest HH relative coefficient norm over the six frequencies fell from 2.577e−9 to 4.285e−11 with support. At 6 GHz the peaks occur at 179° for ordinary and 177° for support. This is the opposite of the high-frequency effect when the ordinary method substitutes direct solutions. Peak weighted field errors fall from 2.256e−12 to 1.838e−12 across these cases. Expanded the pre-check replays from 8–10 GHz to all ten frequencies to test the mechanism in accepted proposals as well as rejected ones.

### 06:22–06:37 · Transition from ordinary acceptance to whole-batch retry

The 7 and 8 GHz four-thread comparisons pass all three gates on 5,776 further returned columns. At 7 GHz ordinary HH has peak relative coefficient error 4.326e−9 at 85° for both fits. Weighted support reduces that to 4.041e−11, about 107 times lower, and reduces HH F from 3.763e−12 to 4.528e−13. At 8 GHz ordinary HH instead rejects columns 47°, 48°, 235°, 242° and 243° for both fits. Support clears the rejections but has larger delivered HH coefficient errors than the direct recovery, 4.796e−11 versus 2.747e−11 weighted. At 8 GHz the weighted VV field error of 4.223e−12 is higher than standard's 2.490e−12. Small residuals and ranks alone do not order observable response errors.

### 06:37–06:56 · Isolated four-thread frequency sweep complete

At 10 GHz the ordinary HH first batch again rejects 17 positions. The enabled variant changes rank from 83 to 84, passes both batches at each fit and reduces solves from 553 to 219 RHS across both channels. The weighted HH field peak remains about 5.7e−13. The 10 GHz reference took 575.26 s and peaked at 13,324 MiB. This completes 28,880 returned full-system columns in the common four-thread comparison. All P, E and F tests pass. The weighted VV peak is less favorable than standard at 8 GHz. Weighting increases the maximum operator rank at 10 GHz while lowering it at 8 GHz. Both retained byte counts increase.

Through the 13-foil block the offline verifier checked 572 records including 83 independent references and 353,058 audited solution vectors across controls, stress trials and repetitions. Verified 229,843 individual original decisions and 580 reduced QR proposals. These interim totals exclude the separate shortened cases. The one-thread 9 GHz standard control reproduced the four-thread field and rejection set. Its support counterpart accepted both HH batches.

### 06:56–07:16 · Identical compressed vectors, different dense decisions

The one-thread and four-thread 9 GHz captures at corresponding fits have the same solution and retained-residual hashes, fields, meshes and RHS for all 16 comparable batches. Standard and weighted support again pass both live HH checks. The independent one-thread dense verification was still running.

Comparing earlier finished budgets revealed that compressed X and field hashes agreed in all 264 paired channels then available, but seven individual F decisions changed on the P3 high-contrast case. Five change the three-gate union. The affected directions are VV 94°, 156° and HH 76°, 77°. Differences in the dense curves are below 4.44e−13 of the four-thread peak for this case. Added exact cross-budget comparison records and a separate dual-response diagnostic. No original classification is changed. The compensated kernel passed deterministic tests against 85-digit complex sums for eight rows at each of six sizes.

### 07:16–07:26 · Thread repeat, block localization and field attribution

The one-thread 9 GHz LU audit completed in 1,171.3 s. All 2,888 comparisons pass. Up to the 14-foil1t block the portable checker reproduced 232,521 actual gate decisions and 588 reduced proposals. It verified 577 ordinary runs, 84 independently computed dense references and 355,946 H or fallback comparisons. Among the 274 paired channels at this point, all paired compressed solutions and output fields are bit-identical. Seven individual F decisions, including five union decisions, differ solely through the dense references.

The failed weighted skew P3 row localizes to one rank-24 block with normalized action 1.194e−12 versus 6.602e−16 for tight at the same rank. The near block agrees exactly. The reconstructed action of all 12 blocks in the three fits passed the independent check. Under the recorded sampler and tree, omission probability for that one row in a draw is 98.57%. At the 1.35 GHz field counterexample the weighted operator contribution alone is 1.252e−10 compared with 1.21e−14 for the support reconstruction’s retained residual. The maximum closure across 42 field decompositions is 7.506e−14.

Compensated reprojection of eight dense reference fields narrows the inter-budget gap on the two VV probes but leaves about 2.3e−13 of the peak on HH. Matrix fingerprints differ across budgets while the functional and RHS are identical. Added a second independent assembly replay to measure that difference directly. Added a separate scalar power-series reference check for the two coated cylinders. All 12 independent evaluations agree with the order-40 three-equation reference to within 1.20e−15 relative.

### 07:26–07:36 · Reduction, independence and verification checks

The six P2 windows starting at 165°, 168°, 171°, 175°, 181° and 184° with a single batch of 32 did not reproduce the original newly failing HH field at 194°. Three of four 28 + 4 trials reproduced it. The cleanest of those starts at 175°, with F 9.777e−11 ordinary versus 1.047e−10 support on the short peak. At P3 a 187° start with 32 directions reproduces the tight-fit HH 214° change at both budgets. Starting two degrees earlier gives a different result.

Added a separate check of the reference change using both assembled matrices, a first-batch angular sensitivity screen and portable independent checks of the physical studies. Planned timing summaries include all pairs, separate AB and BA medians, and influence ranges obtained by omitting balanced two-pair blocks for diagnosis only. No outliers will be excluded from the primary statistics. A provisional privacy, CSV and JSON scan passed on 555 files at 76.6 MB. Rechecked the original archive and patch hashes, the two detached checkout heads and the three tracked comparison files. The previous study archive is unchanged.

### 07:37–07:40 · Independent response and prospective cases

Two new dense assemblies per polarization matched the original matrix and vector fingerprints at the corresponding budgets. The cross-budget matrix changes are tiny, less than 1.82e−14 in relative infinity norm. At 94° and 156° VV most of the difference comes from the dense solve residuals. At HH 76° and 77° the matrix changes dominate. The largest closure using the compensated terms is below 6e−29 of the four-thread peak. The independent decimal verification of the eight projected observations and the four changes passed.

The initial 368-job short suite produced 97 independent LU references for 271 cases. It covers all 22 then identified failure groups at a single incidence or 32 directions, and provides a reduced QR witness at 32 for all 22. Among 52 already measured position-window observations, the exploratory transpose screen reproduces five regression signs and 47 non-crossings, with a maximum F discrepancy of 2.47e−14. It is retrospective and relies on knowing the dense response. To test prediction, fixed ten additional 32-angle windows in `subsets/prospective.json` before running them. They target the largest cancellations and deliberately ambiguous near-limit values. This is a diagnostic for selecting short examples only.

### 07:40–07:54 · P1 mesh crossing and untimed diagnostics

The four-process two-frequency pilot matched all 16 linked solution and retained-residual batches and all eight output curves. Added separate exploratory observation of the high band to investigate CPU plateaus in the audit runs. On a 9 GHz mapped dense reference the longest flat interval was 4.546 s. The one-thread compressed 9 GHz baseline also had 1.194 s of unchanged measured CPU near the start of the call. Earlier timestamps alone do not establish a wait cause. Observation uses only the diagnostic child processes.

On the original P1 square, weighted support first missed the E limit in the initial refinement grid at 640 subdivisions per side. All 21 affected directions are HH at 120°–140°. At 720 there are no misses and at 800 and 960 all 361 HH values miss. Turning off angular compression gives the same counts. Tight support passes all four. The 960 grid has 11,600 unknowns on this machine. The full field change between the 480 and 960 square LU grids peaks at 5.103e−7 VV and 1.827e−7 HH. Added seven compensated all-row probes, an independent second-budget test and local refinements either side of 640. The original physical boundary and materials are unchanged.

### 07:54–08:07 · Other operator families and a recorder interruption

All six additional weighted P1 transfer controls pass at 1 GHz under both ordinary and support QR. The two new body pairs reproduce 722 standard E misses each. The switch makes no change to the fields or solutions on either pair. The native path on the sheet-body controls changes only two VV batches and passes at both fits. The four-slab test shows a modest P regression with weighting while both fits remain well below the limit.

The 64 and 128 side circle controls completed. At the first 256-side trial the original observer raised a TypeError on the absent sample vector from the tile factor. Native code uses its all-row tile check and returns `None` for the H-matrix-only sample. Kept `failed-tile-circleN256-s-auto` under the raw root and restarted independent study blocks while diagnosing. The new isolated recorder preserves the original checks on H-matrix samples, rejects an incomplete H sample and admits `None` only on the expected tile type. Tested the return object identity, preserved detection of a failing vector and the negative control. Added tile counters and operator metadata to the reduction. None of this edits either solver checkout. Remaining circular measurements will use the new adapter.

### 08:08–08:10 · Mixed sheet validation

The first transfer reduction rejected a 32-column internal check while expecting the full angular width. Inspection of the implementation, call order and factor counters confirmed that the existing sheet correction uses the same callback on its solved basis. Exported these records separately. The direct sheet path post-checks all 361 incidence directions under each fit. The two automatic paths per fit post-check the 32 vectors of the first VV basis. All 850 post-correction decisions pass. No affected basis vector is assigned an incidence angle. The partial offline verification through 16-transfer now checks 656 records including 101 separate LU references, 400,710 returned vectors, 265,733 native angular decisions and all separate sheet corrections.

### 08:10–08:17 · Frequency extension and polynomial order

With 0.25 GHz P1 on high-contrast, magnetic, skew and offset cases, ordinary weighted and tight miss 311 and 153 HH E checks. All weighted and tight support columns pass at 0.25 and 3 GHz on those four cases. High contrast and skew take a direct first batch at 0.25 GHz. The 105-direction tail alone can cause a failure. At 3 GHz the standard high-contrast union is 245 misses, including 109 shared between E and F.

On the 260-subdivision P2 square, ordinary weighted and tight miss 261 and 128 HH E checks. Both support paths clear all 722. The P3 tests at 190 and 250 subdivisions have 361 weighted HH E misses with the patch, with ordinary QR and with compression off. Tight support passes both. This motivates the full-order tests on the exact primary snapshot.

### 08:17–08:36 · Original mesh, higher order

Ran all nine fit and angle combinations at P2 (11,664 unknowns) and P3 (17,496). P2 tight falls from 290 E misses to zero with support while weighted has 361 on all angular paths. P3 tight support has 361 E misses and weighted support 495, including 15 VV F misses. Off has the same failure counts for both fits. On weighted P3 HH the peak E of 3.775e−12 has a retained component of 4.053e−16. The native reconstruction checks all accepted. Tight requests 205,256,099 coefficients on P3 and leaves every HH column above the E limit.

### 08:36–08:39 · Recorder replay

The first automatic call in the already queued P3 coarsening series also selected a tiled factor. The original observer stopped at the same missing sample check. Retained the incomplete run in private storage and routed the remaining jobs through the separate recorder as with the circle. The original direct measurement is retained unchanged. The circular run now completes the previously interrupted tile case, then uses H-matrices at 512 sides.

### 08:42–08:46 · Physical reference and residual checks

Completed 140 polygon curves, 26 curves on the square meshes and a second scalar series check at three truncations for four circular fields. Worst relative difference between the independent implementations 1.1946e−15. The 512 to 1,024 polygon doubling has orders 1.988–1.999 across materials and polarizations. The H-matrix support change is active only at 512 and 1,024 sides on these circles. Smaller requests use tiles. The ordinary and support standard fits miss 87 and 163 HH E checks on the 512-sided geometries, then 361 apiece at 1,024. Weighted and tight support pass all checks.

The intermediate portable audit through the original P3 sweep now covers 830 complete runs, 509,010 returned vectors, 125 independent LU references, 313,777 original angular checks, 816 reduced QR proposals and 850 distinct post-correction checks. Added an independent intersection count for weighted and tight on exactly matched requests. At this stage 1,252 columns fail both choices with support enabled. Column-wise agreement between two failures can occur despite a small retained residual. All comparisons use complete separate solves.

### 08:47–08:49 · Extra cost comparisons fixed before clean timings

Checked the reduced data for private paths, unexpected file formats, malformed CSV rows and secrets. The initial 752 files pass. Added 48 matched pairs for the original higher-order mesh, two mixed sheet cases and a larger full-support control. These secondary tests were selected after the accuracy results to quantify costs where the degree, correction work and support behavior differ. No clean pairs had been run when making this addition. Four pairs per added comparison, alternating in shuffled rounds as before.

### 08:49–08:55 · Newly failing columns in a smaller P3 case

The four-thread high-contrast coating with 56 requested subdivisions per side has 2,184 unknowns. With weighting, support QR adds five HH F failures at 68°, 69°, 221°, 222° and 268°. Both dense residual checks pass on all 722 columns. The count moves from 45 to 50. Direct weighted has the same failing set as support. At 221° the normalized complex error of the direct path has magnitude 1.00193e−10. The ordinary angular increment has magnitude 4.721e−12 and cosine −0.925 against it. Support is within 2.10e−14 of the direct field. Two other crossings are close enough to the gate to warrant a separate reference and budget check.

This is the first observed increase in the union of failed columns at fixed weighted fit. Added fresh full comparisons at both budgets with a disabled switch, four matched pairs per extra cost comparison, an independent projected-field diagnostic and a finer test of every integer subdivision setting between 24 and 56 on the high-contrast P3 case. No numerical request was modified mid-run.

### 08:58–09:00 · PID check and compensated accumulation

Both interrupted tiled measurements completed on replay. The first monitored storage pilot captured the Windows virtual-environment launcher rather than its child. Its assertion caught the process mismatch. The proxy recorded just 0.015625 s of CPU, compared to 9.671875 s for the solver. Preserved that pilot as rejected. The measurement runner has always used a worker PID file and checked the process relationship. Brought the separate diagnostic monitor into line with that practice. The repeated pilot reports the actual child, 61 counter observations, 20 Python stack snapshots and 41 .NET thread snapshots. Its numerical outputs match.

On the 640-subdivision P1 coating, compensated products preserve all five weighted support HH E decisions at 119°, 120°, 130°, 140° and 141°. Peak absolute change below 9.5e−19. At 130° weighted off still misses and tight support passes. Verified all scaled sums and the dominant row independently from the saved samples. The portable full study through the first 28 P3 coarsening cases checks 589,874 returned vectors from 817 comparisons, 153 LU references and 368,281 checks of original angular reconstructions.

### 08:59–09:05 · Prospective angle windows

Completed independent LU for ten new P2 and P3 short requests chosen after the first 52 comparisons. The dense transpose response predicted 11 new field crossings and six non-crossings at the 17 eligible directions. All classifications agree, with worst absolute error in ordinary local F of 2.836e−14. The four-thread P2 case at 195°, start 181°, width 27 gives ordinary F of 9.99988e−11. That margin is smaller than the observed prediction error at other directions. Only directly verified results enter the witness data. Short sweeps at this point include 25,648 returned vectors against 107 independent LU references.

### 09:04–09:14 · Mesh sensitivity around the first observed P1 crossing

At 620, 639, 640, 641 and 660 requested subdivisions, weighted support and weighted direct have respective HH E counts 46, 0, 21, 0 and 90. The one-thread 640 repeat matches the four-thread solutions, retained residuals, fields and all decisions despite a different dense reference hash. Tight support clears all five meshes. The 641 case requests 17,660,137 coefficients against 15,818,831 at 640. A simple monotonic resolution threshold does not describe these outcomes.

### 09:14–09:36 · High-band replay and wait localization

The 9 GHz single-thread replay preserved solution hashes. Its earlier 1.194 s flat CPU stretch did not recur. At four threads, ordinary QR again rejected the same 25 first-batch HH directions at both fits. At 9° on the standard fit, the dimensionless term was 1.873e−12, almost entirely representation error on inactive excitation rows. Transport of basis-solve residual was 1.178e−17 at that direction. Standard support first-batch maximum checked error was 2.020e−14. Reassembly of both 256-column discarded batches showed all 512 within the two dense backward-error limits. This does not waive any original product check. Added a follow-up offline projection to assess their fields.

In the separate 9 GHz dense replay, the one-second worker diagnostic highlighted a 7.363 s low-CPU interval. The independent parent counters then identified a longer, separate 9.653403 s flat event. The latter covers 90 counter readings, 62 main-thread observations in Wait/Executive and three Python frames in the residual file write. There is an 8.450 s gap before the first in-window Python frame. The next process write increment equals a complete 64-row block. This is a finding about the replayed validation process. The old compressed-solver pause has no simultaneous evidence from this study.

### 09:30–09:58 · Replays at 8 and 10 GHz

Both high-band ordinary methods rejected 5 and 17 columns at 8 and 10 GHz respectively. These cases, like 9 GHz, place their maximum scaled residual on an unexcited row in every rejected direction. All 1,536 discarded coefficient columns across six full batches pass the two independent dense backward-error checks. Relative coefficient L₂ peaks at 5.084e−9 over the discarded set. The native gate and the audit metrics serve different purposes.

All eight monitored repeats now pass the offline event verifier. Of 26 flat process-CPU intervals, 22 have simultaneous snapshots at the residual writer and two at mapped file resizing. Two have no simultaneous Python snapshot. The longest 10 GHz wait covers 7.512 s, 21 frames in the residual write and 48 Windows samples in Wait/Executive. No monitored compressed repeat shows a half-second flat interval. No timing sample is removed.

### 10:10–10:16 · Fit and thread controls on the smaller case

The separate four-thread request at 56 subdivisions repeats all five new weighted HH field failures. At one thread two remain, 221° and 222°. Tight support adds 14 failures at 190–203° at both budgets. Ordinary tight instead has two backward-error misses at 253° and 254°. All seven H-matrix configurations, including the disabled path, give matching fields and all four matching solution hashes across budgets. Dense HH fields shift by up to 9.492e−14 of the four-thread peak. Prepared a second sensitivity and assembly replay using the same compensated projections and independent 85-digit verifier as on the larger case. Extended the short-window search to identify the fit separately for each parent grid.

### 10:16–10:30 · Identify which errors move with QR and with the dense comparator

The contiguous P3 scan found its first field failure at 44 subdivisions. Both adjacent grids pass. Weighted and tight support fail different sets of 33 and 85 VV angles. The two peaks are dominated by the approximation to the operator. At count 50 the weighted HH field at 139° starts to fail while seven other field failures clear. At count 55 support adds 19 E failures at 68–86°, four of which had passed every test. Both E and F newly exceed the thresholds at 83°. A 32-angle public run from 68° with first width 27 reproduced the field and six of the E crossings.

Verified 127 field decompositions and 28,972 attempted columns, including the pilot. Of 691,676 complete solution columns in the broad runs through `39-fine`, 124,429 exceed at least one independent limit. This population includes deliberately challenging grids and repeated controls. It is not an estimate of user failure rates.

For count 56 the independent dense replay reproduced exact matrices and delivered values at each budget. Rechecked the sensitivity analysis at eight HH angles with 85-digit arithmetic. Matrix assembly changes have relative infinity norm 1.326e−14. Dense solve rounding has a larger effect than the assembly changes at 68°, 69° and 268°. Only the 221° and 222° newly failing weighted directions are common to both budgets.

The first 9 GHz offline field projector failed the bitwise equality check on the **delivered** retry, with absolute difference 2.8935e−13. Restoring the plane-wave load cache alone gave the same discrepancy. The P1 wrapper routes to Gauss quadrature outside a solver state. It calls the assembly kernel on a live solve. Added the live kernel and retained a separate off-path Gauss comparison. No discarded field was accepted from either failed diagnostic.

The 1- and 32-angle extensions cover all later failures found so far. Prepared `41-boundary` for six P3 grids with newly identified field and equilibrated failures. Each uses all nine combinations and a new dense assembly at each budget. This fills in the previously absent standard controls, tests whether the observed sensitivity repeats and compares the candidate with the actual default. Added four fresh pairs per default comparison at four threads, plus two same-fit QR and two fixed-QR fit comparisons. These additional controls were chosen before clean timings.

### 10:30–10:51 · Verify the exact batch and direction

Added a single PowerShell launcher for repetition on a fresh machine. Both dry runs checked the pinned objects, Python environment and supplied jobs without creating a worktree. The primary sequence has 72 processes. The first broader archive scan after the mesh studies passes the data shape, allowed type and sensitive-content checks on 1,044 files. Full link validation runs at packaging.

Tightened reduction of the short examples. A reduced-QR witness requires an accepted, actually reduced QR for the very batch containing the angle, verified against its recorded local native error. All original 22 groups qualify. Subsequent windows confirm all 18 fit-specific QR regression groups through block 39 at 32 angles under both peak definitions. Of the first 103 comparable observed HH field changes from the projection screen, 50 crossed and 53 did not, matching the estimate in all 103. This selection uses prior errors and does not estimate out-of-sample predictive performance.

The single-incidence P3 replay on 17,496 unknowns at 198° gives E of 1.02301e−12 and full-peak F of 1.02232e−10 for weighted VV. HH E is 3.67859e−12 weighted and 1.47330e−12 tight. Reproduced with accepted rank 13 in the 32-angle sweep from 197°. The replay helper re-read the one-angle and the 55-subdivision shortened results and produced the expected misses.

### 10:59–11:01 · Resolve the rejected-trial projection and shorten all 98 groups

Using the solver's actual P1 assembly kernel and the saved monostatic-loading convention exactly reproduced the six delivered HH fields. All 1,536 discarded vectors pass all three separate dense criteria. Maximum F is 4.28150e−12. The retry lowers the first-batch field maximum in all six cases. The alternate evaluation using fresh moments differs by at most 7.698e−15 of the dense peak. Direct Gauss projection differs by up to 1.116e−14. Recorded those differences, while retaining the bitwise check on the actual path.

Verified 846 shortened channel sweeps. All 98 failure groups through block 39 reproduce at 32 angles with active reduced reconstruction. The 80 absolute candidate failures also reproduce in single-incidence solves. The screen now covers 120 comparable HH observations, of which 54 are pass-to-fail changes. Started the six-grid comparison against the original defaults.

### 11:01–11:17 · Complete the matched accuracy matrix

All 120 additional jobs completed. At each budget every original standard automatic comparison on the six new grids fails all 722 E audits. Weighted support has 1,214 failures over the twelve requests. Tight support has 591. The mixed outcomes across grids persist. All 39 available earlier runs repeated their solution and field fingerprints. Added a separate screen for the new tight HH equilibrated crossing at 237° on count 54. Both budgets select 231° through 262° with width 31. Fresh runs reproduce the change from about 9.97612e−13 to 1.00049e−12. The estimate only ranks potential tests.

Verified 200 independent full LU references and 769,652 complete delivered comparisons, 1,384 reduced QR proposals, 473,849 original decisions and 850 sheet-correction checks. Additional short runs are separate. The original disabled path was invariant for all 31 available paired comparisons. Reviewed both all-trial counts and distinct request groups to avoid overcounting repeating cases. Across 154 distinct two-fit support comparisons, 116 pass both, four pass only weighted, 16 pass only tight and 18 pass neither. The lower total per request still leaves 4,279 failing columns.

Checked the direct source paths for all 1,704 clean timing jobs before launch. The additional four continuous-sweep comparisons have separate plans. The review worktree remains at the requested pin. The other detached checkout has only the supplied candidate.

### 11:17–11:24 · Complete the short cases and launch clean timing

All 136 groups have verified 32-angle examples with accepted reduced QR on the affected batch. The 102 absolute failures also have single-incidence witnesses. The 34 changes relative to ordinary QR consist of 29 field and five equilibrated groups. Verified 35,128 shortened solution columns with 240 fresh dense references. Across the tested short windows, all 82 predicted field crossings and all 88 predicted non-crossings were observed. The separate equilibrated estimate at count 54 and 237° agrees within 1.647e−19 at each budget. These are targeted screens with original errors and additional reference information.

Clean timing started at 11:24:06 UTC. First AB pair completed with exact field fingerprints. No instrumented diagnostic or second benchmark runs alongside the comparisons. Every timing and all flagged runs stay in the results.

### 12:46–13:07 · Primary timing block

At 298 completed jobs all fields matched. After all 352 primary jobs, the eight-pair medians for weighted support versus standard ordinary are +3.85% and +4.44% in solver time at one and four threads. Versus tight support they are −39.77% and −34.77%. The four-thread working set medians in the latter comparison are 767.7 and 608.3 MiB. The mean ratios give the same directions as the independently read Linux results. All six fixed-fit QR comparisons span zero change in their pair ranges. All timed primary fields match their respective audited captures.

### 14:31 UTC · Coating and support timing controls

The first 1,077 fresh timing processes completed with matching audited fields. The remaining five original P1 coatings save 1.04% to 5.53% in median paired solver time against tight support across the two budgets. The `coatHigh` P3 saving of 30.42% in the additional block comes with ten extra failing columns. At fixed weighted fitting the three full-support controls give −0.45% to +0.88%, with no reduced QR and identical numerical results. Recorded four-thread changes for width 128, width 192, offset and strided requests in [the timing review](PERFORMANCE.md).

### 15:01–15:18 · One production rebuild changes the timing and the answer

The first clean group finished at 15:12:08. It has 628 pairs in 145 comparisons. At 15:07:36 UTC a weighted ordinary 4,500-unknown P3 `coatSkew` worker (`T32-coatSkewP3-wQR-r03A`) produced a different field from its audited capture. The VV event records the original joint draw 4301725588168052841. Its validation sample includes physical row 2842. The HH event reports a sampled rejection of 1.0672613781771985e−12, a new tolerance of 1e−13 and a new draw 4318624578852667525. The largest change in peak-normalized complex field is 2.193107e−11. Both field limits still pass. The other 1,255 fields match bit for bit. No half-second flat sample was found in this timing block. The other 14 flags involve elapsed time, CPU or a stage. Two exceed 25% estimated background activity. These checks use reduced sample series. A first attempt to read the derived plateau duration directly from the completion record and a second attempt to read an observer batch from an uninstrumented worker failed. The correct process series and native metadata are retained.

Began separate airfoil process timings at 15:12:48. Set aside all 11 flagged comparisons for block 35 using fresh ordinary random sampling. Added a separate diagnostic to replay the two recorded P3 first draws with identical meshes and fresh LU, compare the active and disabled paths, and isolate the cost of a triggered recovery. This experiment never replaces a production sample in the main comparisons. The original timing jobs and captures remain intact.

### 16:22–17:05 · Airfoil 9 GHz and sampling follow-up design

At the user's status check 40 of 64 block 25 workers had completed. A process inventory in a separate command could not see the running worker. The live controller and completion log confirmed progress on the next pair. An early read-only summary passed the outer process record into the per-channel extractor, which expects the numerical job fields. Reading the job and its stage metadata resolved the error.

All 64 single-frequency 9 GHz runs then finished. The 24 ordinary cases retried 256 HH columns and all 40 support cases avoided retry. All 64 returned fields match. For the combined comparison median paired solver changes are −8.89% at one thread and −8.06% at four. Changing QR at fixed fit saves time in each of the 16 pairs across the four cells. Weighted fitting itself increases working set by about 63 MiB at fixed QR. See [the 9 GHz comparison](AIRFOIL.md#independent-fresh-processes-at-9-ghz). The high and low frequency workers continue serially.

### 18:10 · High-band timings

Completed all 48 fresh-process arms at 8 and 10 GHz. The 24 ordinary QR arms retried 256 HH directions and none of the 24 support arms did. All fields match. A first ad hoc summary of the completed runs passed the job container instead of its fields to the metadata extractor. Re-reading the proper record and inspecting each channel resolved that reporting error. Weighted support versus standard ordinary saved 9.76% at 8 GHz and 5.70% at 10 GHz by paired solver medians. The three slower pairs had assembly increases between 7.00 and 9.98 seconds despite angular reductions. The order, stages and background estimates are recorded in [the airfoil review](AIRFOIL.md#when-a-faster-angular-stage-still-lost).

### 19:22–19:30 · Weighted storage increase at 6 GHz

The remaining four-thread 1–7 GHz primary comparisons finished. Six GHz is a marked memory regression. In the first four pairs the weighted support worker peaks at 1,967 MiB resident, against 1,654 MiB for standard ordinary. The final inverse bytes match. Operator storage rises from 719.89 to 1,032.77 MiB, with 32 dense far interaction lists per polarization under weighting and one for standard. The two neighboring frequencies behave differently.

Added an independent observer of the real far-list assembly decisions to separate effects of rank estimation, one-query selection and exact-list SVD size caps. Added a 0° test at 6 GHz to isolate operator storage with no angle reuse. Expanded the isolated airfoil comparisons to the full set of four contrasts at one and four threads, including independent single-thread LU where missing. The 9 GHz results retain their own block. These are follow-ups to the observed storage increase and low-band timing variation. All new work stays outside solver source.

### 19:38–19:44 · First airfoil group and exact rebuild replay

Block 29 finished at 19:38:19. All 240 isolated airfoil arm hashes from blocks 25–27 and 29 match, with 11 flags in eight comparisons. Block 46 will repeat those eight comparisons plus the additional 8 GHz combined change with a slower pair. No flagged observations were removed. The one-command dry run found all 72 primary jobs and 4,496 jobs before the six delayed-rebuild comparisons were added.

Replayed the actual two validation draws on the skewed P3 mesh. The fresh 4-thread capture matches the exceptional ordinary weighted timing arm's field. The fifth basis vector triggers the in-place rebuild at row 2842 while the retained HH basis is empty. After the rebuild all physical checks pass. Twenty-five ordinary E misses remain, all on the second angular batch and all a subset of the original E misses. Support on the same recorded draw clears those while maintaining the field check. I am testing a delayed trigger with shorter and reversed batches so the operator-version behavior can be observed independently.

### 19:46–19:56 · Recovery timing and assembly observer check

Verified all 24 recorded-draw captures with two new dense references. All 12 one-thread and four-thread comparisons have identical coefficient and field hashes. A 24-job extension then checked widths 32, 64 and 128, reverse order and a cyclic shift. The direct solves can first rebuild on a later batch. At width 32 the ordinary HH sweep triggers at position 96 only after a capacity restart. No previous basis is live then. I added ten more width and order controls to test whether a live retained basis can survive until the bad row crosses the threshold.

The first interaction-list diagnostic returned identical fields but reported no observed lists on the first two 6 GHz trials. The H-matrix assembly timer wraps the function, so matching the live frame to the wrapper's code object skipped the body. I changed the private observer to match the actual module and body and require that its trace account for every reported list. The frozen campaign and solver are unchanged. The incomplete traces must be retained separately and repeated. A development reduction with only the standard 5 GHz trace also had no fit differences to tabulate. The complete comparisons require both fits.

### 20:13–20:18 · List accounting and a genuine retained-basis transition

The first attempted interaction-list export rejected an observer hash mismatch on the early empty traces. Preserved those two job directories and their source under the private empty-frames folder. Repeated both with the corrected observer. Verified 9,808 lists, 128 calibration levels and all 26 original field and coefficient comparisons. On the 6 GHz weighted list tree the level 6 estimate is 119. All eight pilots bypass cross approximation, leaving no measured calibration rank. Standard starts at 110 and uses four pilot ranks to revise the other lists to 46. Sixty-two polarization-specific lists switch from cross to exact storage. This accounts for 267.19 of the 312.89 MiB increase. [Routing and byte verification](STORAGE.md)

Width 34 exercises a change of operator during recovery in the actual skewed P3 solve. Seven reconstructed directions from 129° to 135° fail while 26 vectors are retained. All 34 replacement columns from 102° through 135° are bit-identical to the corresponding direct control. The basis is cleared. Widths 36 and 38 also exercise later rebuilds. Designed 36 short diagnostic jobs including 1, 31 and 32 directions plus prefixes ending just before and at the first failing angle. The reproduction wrapper now accounts for 4,596 manifest jobs across all campaigns, with secondary diagnostic traces separate.

### 20:25–20:28 · Verify delayed releases and expand single-thread airfoil coverage

The 40 additional jobs completed without a worker failure. Across the 90 jobs for the original and delayed replays, the independent reduction checked 51,984 delivered vectors. There were 4,834 misses over all variants and controls. The 16 delayed-trigger comparisons account for 318 of them, all ordinary HH E. Four operators changed during complete angular recovery with a live prior basis. All four full retries exactly match direct solving. The 822-batch version ledger includes 56 operator changes across the replay programs.

An initial cross-check assumed every constructed factor released a column. Thirty-six initial HH factors were replaced during the first batch and never released one. The revised check requires that **only** these initial factors are absent from the release ledger. It includes the incoming version in addition to the outgoing version. Among the delayed-trigger ordinary HH tests, 235 E failures preceded the rebuild, 36 accompanied it and 47 followed it. [Breakdown](REBUILD.md#which-misses-were-already-released)

Began block 43 at 20:25:27 UTC with the 6 GHz standard one-thread solve. The ten-frequency comparison uses a full single-thread reference at each frequency, with the earlier 9 GHz assembly retained.

### 21:11–21:52 · Memory refusal and independent comparison at 10 GHz

The one-thread dense references at 1–8 GHz passed along with the original 9 GHz single-thread comparison. All 25,992 returned columns from the four methods at these nine frequencies satisfy P, E and F. The four 10 GHz numerical captures completed. Their 16 angular batches match the 4-thread captures on mesh, excitation, solution and retained residual fingerprints. All four complex fields match. Ordinary QR rejected 17 columns before recovery under each fit. Support QR rejected none.

At 21:42:19 UTC the first 10 GHz single-thread LU request did **not** solve. The live commit check refused it after the normal automatic batch recovery reached 31. The job asked for the original width of 256. The forecast was 12.53 GiB, physical availability was 18.50 GiB and the active limit was 12.37 GiB. The process terminated after 2.673 s without releasing any numerical result. The archived four-thread dense control at 10 GHz used 256 + 105 and was admitted with about 15.97 GiB of initial available commitment in VV.

I preserved the incomplete job separately, including the original 1-thread options and failure message. The [record](results/review/unaccepted.csv) includes its failed admission and four earlier observer attempts. No previously accepted job or failed attempt was overwritten. Continued with the six short 6 GHz storage controls while observing the native headroom. Added an independent blockwise byte comparison of private arrays for all four compressed paths across the two budgets, separate from the dense references. Both detached controls are still at the requested pin. The previous fit ZIP and the candidate patch still match their original SHA-256 values.

### 21:56–22:06 · Full array comparison and reduced recovery cases

The 0° airfoil test at 6 GHz passed every gate at both budgets. With no angular QR calls, weighting still raises the retained operator pair from 719.886 to 1,032.774 MiB. Query, list, rank and storage counts reproduce the respective full sweeps. [Single angle](STORAGE.md#smallest-angular-request-that-reproduces-the-increase)

A separate reader streamed 43,446,240,256 bytes of raw payload, compared corresponding one- and four-thread arrays and recalculated each declared digest. All 160 batch pairs agree on mesh, RHS, retained residual and coefficients. All 40 field pairs agree. [Per-batch links](results/airfoil/budget_integrity.csv)

All 36 shortened recorded-draw jobs completed. A one-direction 129° HH request with row 2842 omitted measures P = 1.000129481180073e−12. Including the row prompts a rebuild and the measured P falls to 8.598077620526812e−15. With 31 directions there is no QR at all. With 32, ordinary weighted reconstruction fails 31 HH E checks. At width 34, a prefix of 129 directions avoids the version change. The 130th direction causes one failed check and a successful 28-column direct recovery. The longer 136-direction prefix gives the earlier 34-column recovery. [Results](REBUILD.md#shortest-verified-requests-for-the-draw-dependent-change)

The independent window verifier confirmed 2,952 delivered columns and 224 limit misses. Regenerated the short-case factor export with geometry query counts. An early attempt to verify all subsets encountered the pending parent table for `air6t1-lu`. Its private reference is complete. The combined verifier needs a fresh full-table export after block 43. The 10 GHz rerun remained below the available commitment needed by the previous full-width dense reference. Proceeded with the independent four-thread ten-frequency series at 22:06:30 UTC.

## 2026-12-17 UTC

### 02:38–02:43 · Complete all 36 continuous ten-frequency sweeps

Each process used a four-thread budget. Four instrumented sweeps linked 160 returned batches with no coefficient, retained-residual, excitation, mesh or field mismatch. Thirty-two clean processes gave 16 matched pairs. Each of 320 timing calls used the H-matrix backend with the same field and route as its audit capture. All ordinary sweeps solved 2,558 right-hand sides and repeated 768 HH columns. All support sweeps solved 1,549 with zero complete angular retries.

With fit held fixed, the median paired solver savings were 5.13% for standard and 5.63% for weighted. All eight pairs favored support. Weighting alone relative to standard at fixed support varied between −2.98% and +6.41%. In that comparison the second arm ran faster in every pair. The combined change won all four pairs, saving 4.35% at an additional 94 MiB of median peak working set. [Complete analysis](AIRFOIL.md#four-thread-110-ghz-sweeps-in-one-process)

The standard support arm in round 3 of the fit-only comparison had one 0.807447 s gap during 6 GHz. Both endpoints show the same CPU, read and write counters. The endpoints differ by 201 page faults. There are no internal samples during this gap. It is not comparable in strength with the 90-poll dense reference episode. Prepared separate monitored prefix replays for this and the next standard arm. The larger-mesh and boundary timing jobs began at 02:39:35 UTC. Live Windows commitment was still below what the extra 10 GHz dense assembly required.

### 03:42 UTC · second measurements and high-precision check

The larger and higher-order control block ended at 03:36:40 UTC. All 208 clean fields agree with the instrumented captures across 104 pairs. No sampling or host load alerts occurred in that block. I repeated two 1–6 GHz sweep prefixes under a separate scheduler and stack observer. All 12 fields match the original runs. The two 6 GHz calls lasted 45.52 and 45.25 seconds, with no recurrence of the 0.807 second gap. I separated the offline check from the in-process observer after a module of the same name in the earlier evidence package shadowed a postprocessing import. I re-exported the saved measurements and verified 349 captured stack frames and 578 scheduler records without repeating the solver calls.

A decimal replay at 56 and 80 digits confirms that the one-angle 129° physical error at row 2842 is 1.000114564951e−12 with the offending row omitted from the random check and about 2.388146e−16 after the rebuild. At 128° the unrepaired solution passes. The numerical boundary remains 1e−12.

I started the 296 fresh-process runs at 03:41:53 UTC. These test flagged timings under natural sampling, repeat airfoil controls and complete the four-thread fit matrix. The full four-thread sweep had a small median fitted-cost difference and the second arm always won in the fixed-support comparison. I will examine this order dependence with a separate sequence of adjacent fit comparisons. I will also run the full one-thread sweep to check the cost on both budgets.

### 03:52 UTC · planned cost cross-checks

Extended the continuous sweep design using the unchanged process driver. The four-thread follow-up alternates four adjacent pairs at fixed support, then four at fixed ordinary QR. The one-thread design has four numerical sweeps, the original 16 alternating pairs, then four more pairs at fixed ordinary QR. This supplies all five direct comparisons for each budget and an independent repeat of the order-sensitive one. The analysis keeps the two sets of fixed-support observations separate. All design cells resolve to the completed single-frequency captures.

I also compared the two routes to estimating cost interaction on the original coating. The QR ratio with weighting divided by that without weighting changes solver cost by −0.094% at one thread and −0.092% at four threads. Estimating the same interaction via the two fixed-QR fit comparisons gives +0.302% and −0.061% respectively. These small effects depend on which pairs are used. The original direct combined comparison remains primary.

Added a standalone read-only Windows memory probe and a portable record of pre-launch observations for the refused dense repeat. The previous scheduling target of 15.38 GiB allowed for full-width assembly. At the next break I will also allow the unchanged solver to consider ordinary automatic batch recovery if there is at least 14.2 GiB available. This does not adjust the solver's forecast or the live Windows admission check.

### 04:43 UTC · independent coating recurrences

All 96 native retest processes in block 35 reproduced the corresponding numerical capture's field hash. On the primary single-thread cost comparison the four fresh pairs gave −39.726% solver and −37.574% process-wall change from tight to weighted support. The original solver change was −39.77%. The eight weighting-fixed QR pairs on the skew P3 case gave +0.388% solver and +0.441% process wall. All returned the same fields as the captures. The earlier sampled recovery remains in the original block and in its own controlled replays.

### 06:08 UTC · completed four-thread single-frequency matrix

Block 46 and 45 completed with no new field mismatches. The combined reduction of 35, 46 and 45 rechecked all 148 pairs in 36 cells with no flags. Of the twenty selected retests, 15 preserved the direction of the original paired solver median. At four threads the two-change 8 GHz result repeated at −9.44% and the 10 GHz result at −5.62%. The 3 and 4 GHz regressions repeated at +4.25% and +3.71%. The 7 GHz change reversed from −2.22% to +0.53%. At fixed support QR the 6 GHz weighting arm took +0.20% solver time and +18.98% working set in the original isolated comparison.

At 06:07:57 UTC idle physical headroom was 17.66 GiB, but available commit was still 12.53 GiB before the next worker. The native reserve would leave too little for the 10 GHz one-thread LU. I started the separate four-thread cost follow-up at 06:08:11 UTC.

### 07:10 UTC · adjacent fit comparisons

The first eight process sweeps of the four-thread follow-up lasted 410–420 s each. With support held fixed, solver time changed by −0.85%, +0.62%, +1.35% and +1.03% across the four alternating pairs. The median was +0.82%. The second process won three of four, including when weighting ran first. The initial four-pair ordering pattern did not repeat exactly. Working set rose by a median 3.17%. All 80 per-frequency outputs agreed with the four-thread captures. The ordinary-QR half is running.

### 08:03 UTC · reference admission and continuous follow-up

The remaining four fit pairs with ordinary QR gave +0.876% solver, +0.875% process wall, +0.780% CPU and +3.188% working set. Only one pair was won by the process launched second. All 160 per-frequency fields from the two follow-up contrasts agreed with the original captures. The separate portable check reconstructed every complete process hash in the pilot, initial four-thread sweep and follow-up from the underlying complex data. It verified 1,056 polarization structures.

Idle commit headroom measured 12.33 GiB, below what Windows and the solver require for an additional 28,402-unknown dense factorization. I preserved both original manifests under `plans/reference`, the original refused process outside the package, and its failure summary inside. I connected only the four one-thread 10 GHz captures to the independently assembled four-thread LU using the verified byte-for-byte equality of every input, solution, retained residual and complex field. The read-only replay confirmed all eight comparisons and the same numerical results. No solved vector or operator is shared between solves. A separate fresh replication path restores the additional one-thread dense solve for hosts with higher headroom. I exercised that alternate setup on private copies. Both PowerShell dry runs passed, with 72 primary and 4,655 total plan entries including subsets and replay manifests.

### 08:06 UTC · final numerical counts

An assumption in the fit-limit report expected each reference to have only one source per fit. Sharing the independent 10 GHz comparison exposed that assumption. I grouped by reference, request key and thread budget to retain every source while still requiring uniqueness inside a comparison. Checks now report 162 matched fit trials, 154 distinct requests with 146 active, and the same 4,279 failures even with the better recorded whole fit chosen on each distinct input. No solver record was changed.

The complete primary matrix now covers 1,102 captures, including 1,058 H-matrix and 44 tiled cases, with 208 LU references. The independent check recalculated the status of 795,644 delivered vectors, of which 639,772 passed all three limits and 155,872 exceeded one or more. All 160 airfoil batch pairs matched across budgets. All 28,880 per budget passed, including the 2,888 verified one-thread 10 GHz comparisons. The portable checker also verified the 850 sheet corrections, 499,421 trial decisions, 1,456 compact QR proposals and 136 short witnesses. The shortened matrix covers 509 captures plus 242 LUs. At 08:06:12 UTC I started the 288 remaining fresh one-thread timings, followed by the 80 separate conditional sample timings.

### 12:54 UTC · one-thread fit matrix and rebuild costs

The 288 single-frequency process arms finished at 12:32:40 UTC, with 144 pairs, 36 contrasts, all fields matched and no flagged observations. This completes the airfoil matrix for both budgets, including the earlier 9 GHz cells.

The 80 deliberately conditioned timings finished at 12:52:03 UTC. All match the corresponding capture fields. Every weighted inclusion arm rebuilt HH once. The median solver change on support QR was +83.09% (8.47 s extra) at one thread and +64.24% (4.99 s extra) at four. Both the field and the all-row checks pass on the corresponding inclusion captures. The omission arm reproduces 103 physical violations. The ordinary inclusion arm retains 25 equilibrated violations. This is a cost conditional on sampling the row, without an estimate of likelihood.
 
`Rskew4-missQR-r03B` raised a CPU-only alert. Its process CPU was 10.038% above the four-point arm median and its process wall only 5.190% higher. Both arms in the pair ran more slowly and the assembly stage changed most in seconds. There was no half-second sampling gap or flat CPU interval. I scheduled a separate repeat of that contrast with the original recorded draw, keeping every arm in its original group.

### 12:59 UTC · isolated timing reduction and CPU retest

Paired reductions from the initial through final single-frequency plans verify 1,144 natural timing pairs in 273 groups. There are 26 investigation flags, with just the known skewed P3 sample changing the delivered field. The original 640 airfoil frequency arms cover the 80 requested budget, contrast and frequency combinations. Their outputs all match the audited captures. Summed isolated solver times change by −3.52% and −3.95% for the combined candidate at one and four threads. Applying support at fixed fit saves more. Weighting at fixed support adds 2.13% and 0.90% respectively.

I repeated the CPU-flagged conditional cell in eight separate processes. All draws and field hashes matched. None crossed the alert threshold. The new four-pair solver median was −0.21% from ordinary to support. Both arms showed higher typical assembly clocks than in the earlier group. All 1,208 counter samples of the two cohorts remain available. The evidence does not identify a root cause for the CPU shift.

The additional conditional repeat brings the combined preflight to 4,663 declared jobs. The final continuous one-thread series started at 12:59:04 UTC. It runs four numerical process sweeps and 40 clean ones. Each sweep is independently launched and comprises the ten frequencies in order.

### 13:47 UTC · linked one-thread sweeps

All four instrumented one-thread continuous sweeps finished by 13:41:43 UTC. The original isolated fields and all 160 batch records matched on mesh, RHS, solution and retained residual. Each ordinary fit required 2,558 RHS including 768 discarded-batch recovery columns. Each support fit required 1,549 RHS and retried none. The 40 clean arms are running separately.

### 20:29 UTC · continuous results and another check of the four-thread alerts

The one-thread campaign ended at 20:23:04 UTC. All 440 per-frequency outputs agreed, including the 400 clean timings. Switching QR lowered the one-thread solver median by 5.32% under standard fitting and 5.37% under weighting. At fixed QR, weighting took 2.03% longer under ordinary and 2.18% longer under support. The combined change saved 3.51% with a median paired 3.20% working set increase. The continuous series completed so far have 88 timed arms and all 880 frequency fields match.

Of 3,256 primary timing observations reviewed, 26 of 2,288 isolated processes, two of 88 sweep processes and 36 of 880 in-process steps were flagged. A step shares its process with nine others. All sweep alerts are from the original four-thread series. Thirty of the 36 step alerts involve only solver CPU. Preliminary time alignment shows an estimated 55.8% and 49.7% other work at 2 and 3 GHz on `whole-wQR-1A`, but only about 2% in the separate `whole-sQR-2B` CPU event. The presence of other work alone does not give a cause. I scheduled eight additional matched pairs in the two fixed-fit QR comparisons. The corresponding fixed-support fit comparisons already have independent observations. These repeats have a new manifest and do not replace or pool any observations.

I started a second execution of the public replay command at 20:24 UTC. The harness and input files were copied into a new private folder. The process has access to the same detached solver worktrees and no original output is copied. It solves the 12 primary, mesh and switch cells and the three examples from the reproduction guide. These checks do not enter the measured cost comparisons. With the four-thread QR repeat, the Windows preflight counts 4,679 declared jobs.

### 20:47 UTC · independent command replication

All 89 additional native processes completed. The fresh command used a copy of the harness with a new output directory and loaded the same pinned sources. All 74 compressed runs had distinct validation draws relative to their corresponding originals. The recorded mesh, RHS, solution and retained residual fingerprints matched across 336 batches. I compared the uncompressed numerical CSVs as byte streams. All 15 LU tables and 15 comparison tables were identical. They cover 8,794 reference columns and 43,844 delivered columns. There are 12,818 over a limit, exactly as in the original intentionally mixed controls. These are excluded from the main trial counts. I added the actual before and after validation draws to the portable process manifest.

The four-thread retest started at 20:46:35 UTC. It uses the original four-thread audited captures and repeats both fixed-fit QR comparisons with clean measurements, in the same relative order within rounds as before.

### 22:43 UTC · completed sweep retests and full reduction

The new 16 processes completed all 160 calls. All field fingerprints agree. Solver changes were −4.84% at fixed standard and −5.35% at fixed weighted, with support QR faster in all eight pairs. Every paired 8–10 GHz trial avoided a 256-column retry. Combined across the two fits, the high frequencies account for about 95.5% of the seconds saved in this separate block. No operator or inverse maximum rank, storage, query or coefficient count changed in the 80 paired calls.

The full reduction includes 1,144 isolated pairs and 52 timed ten-frequency pairs. All 1,040 timed sweep outputs and all 320 separately instrumented batches match their controls. The count of alerts over 3,432 overlapping cost observations remains 64. The 38 sweep alerts all occurred in the original four-thread series. None recurred in the separate fit and QR comparisons. I preserved all measurements, recorded the aligned Windows observations, checked every series against the independent captures again and exported the new replay seeds. The conditional recovery and pilot observations remain separate.

### 22:45 UTC · delivery checks

Reconfirmed both detached heads at the requested revision, an unchanged unpatched control, the expected changes in the disposable checkout and a successful reverse check of the supplied patch. The SHA-256 values of the patch and original Windows evidence ZIP match the archived values. The prior raw directory remains in place.

The link and heading checks, CSV shape checks, JSON parsing, personal-path and credential scans passed on the 1,574 evidence files before packaging. Ruff passed for all 123 Python files, including formatting. The packaging procedure repeats the content checks, adds the internal SHA-256 inventory, writes the ZIP and external checksum, compares the extracted bytes with the sources and invokes the offline verifier on a new extraction. The external checksum stays beside the ZIP. All study files are local and separate from product branches.
