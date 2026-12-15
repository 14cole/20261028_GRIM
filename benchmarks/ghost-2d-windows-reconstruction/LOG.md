# Phase 2 research log

[Report](README.md) · [Methods](METHODS.md) · [Reproduction](REPRODUCE.md) · [Ordered job manifest](manifest.json)

Times below are UTC. Windows job timestamps retain the local UTC−07 offset. Each completed solver job from the main manifest has a row in [runs.csv](results/runs.csv). The deliberate waits, injected worker delays, fixed-vector diagnostics and unit tests have separate records. No interrupted run supplies a benchmark figure.

## 2026-12-15

### 02:05–02:15 · Set up, trace, and replace a failed probe

* Verified the parent, PR and Phase 1 evidence hashes. Created separate detached control and experimental worktrees at cbc136f, and a publication checkout off 1e208f4. Found that a direct H-matrix solve may tighten and rebuild the operator. A failed auto batch can cause the following batch to be solved directly.
* A missing import stopped the first monitor harness before a worker launched. Fixed the harness. A 4.5 s positive control produced Python and Windows thread observations. The first stock 1 GHz smoke reproduced the Phase 1 field digest.
* The first heavy diagnostic accessed a missing optional oracle label and stopped at 8 GHz. Switched to the same optional-attribute handling used by the factor. The next run isolated the first failures at 8 and 9 GHz, then ended in 10 GHz assembly with Windows status `0xC0000005`. Its final periodic asynchronous traceback was incomplete. There was no explanatory stderr and no matching Python application fault record was found in the short queried window. A connection to the asynchronous traceback reader is plausible but unproven. That attempt was excluded in full.
* Removed the periodic native stack dumper. The replacement reads Python frames with the GIL, alongside an independent parent process monitoring OS counters and requesting Windows scheduler snapshots during low CPU intervals. A new positive control passed. Reran the diagnostic from the beginning. The worker keeps a crash-only fault handler.

### 02:15–02:25 · Establish two distinct mechanisms

* Mapped the historical Phase 1 B2 CPU plateau to a VSS snapshot request, a Volsnap storage timeout and two shadow-volume dismounts. Event timing and unchanged process counters support a storage-related wait. No settings were changed and no new snapshot was requested.
* Stock HH first batches at 8, 9 and 10 GHz failed for 5, 25 and 17 angles. Every controlling dimensionless row had exactly zero RHS across the batch. The 7 GHz control passed. An early analysis assertion compared two algebraically identical diagnostics bitwise. Magnitude-before-scaling and scaling-before-magnitude differed by up to 3.4e−16 *fractionally*. The reader now counts each actual gate independently. The solver limit never changed.
* One correction of the failed first-batch columns exposed a much less stable second reconstruction. At 9 GHz the largest failure occurred at 310°, with a 339,073-fold amplified contribution. The correction experiment repaired all 122 initially rejected columns across both batches of the three frequencies. This includes a nine-column second-batch failure at 10 GHz.

### 02:25–02:40 · Screen the angular basis

* Setting the computed basis to zero outside the projected RHS support produced good fields but damaged orthogonality. The combined 10 GHz VV error in the Gram matrix reached 0.887. Dropped this approach from the main timing campaign.
* Performing QR on only the exactly nonzero rows of the projected remainder avoided those entries at the source. Dimensionless row weighting was a second viable method. Both passed the high-band checks. Unit weighting was retained as a sensitivity control. A simple pre-solve estimate using only the weighted RHS in the denominator was very pessimistic even at 7 GHz.
* Selected exact-support QR, selective correction and dimensionless weighting for the main matched campaign before paired timing. Added controls for discarding the basis after repair, keeping a more nearly orthogonal combined basis, bypassing QR, and early refusal of a predicted failure. No control selects an angle, polarization, frequency, material, geometry or symmetry class.
* In the automatic suspension injection, the first synthetic constant-row fixture hit the existing 1e−14 excitation check at 1.079e−14 before reaching the intended failure. A single exactly representable row isolates the downstream recovery path. This is a fixture change only. See [injection source](scripts/safety.py).

### 02:40–02:44 · Verify the independent reference

The fresh API capture of the 1 GHz airfoil reproduced the stock GRIM digest exactly. Explicit double-precision LU with angular compression off checked the same 722 RHS for the stock solver and three variants. The airfoil, asymmetric bridge and P3 mixed sheet passed all dense checks. The P3 HH system used the stock tiled fallback after hierarchical validation rejected the fit. The instrumentation distinguishes sheet-internal checks from the sweep's reconstruction check.

Coated PEC was a counterexample. The HH equilibrated dense residual exceeded the target for all 361 angles in all four runs, even on the first 256 direct columns. Stock and selective repair reached 1.4443e−12. Restricting QR to nonzero rows or weighting by the operator scales reduced the maximum to 1.1886e−12. Those values are failures. The physical and field checks alone would have missed them. No cutoff or tolerance was changed.

### 02:44–05:25 · Test the three methods against the pinned PR

* Ran six complete pairs, six independent high-band pairs and two more full and high-band pairs each for the nonzero-row QR. Each pair used a fresh control. No numerical job overlapped another. Across the first two full pairs this change reduced wall by 6.45%. The four-pair estimate is 5.77%. The corresponding 8–10 GHz estimates are 10.03% and 9.90%. All 16 primary pairs favored the experiment, despite low-frequency regressions. See [the paired results](results/pooled.csv).
* All eight full controls matched the previous raw-field digest. The most pronounced field change at fixed excitation support occurred at 7 GHz, a case that had not triggered recovery. Operator and inverse payloads stayed unchanged. Every primary job's highest resident memory was first observed in the same interval in the first 10 GHz VV batch. Prepared finer memory boundaries for a separate check.
* The main timings have light measurement hooks. The cost of diagnostic matrix products, full traces from dense LU audits and instrumented memory breakdowns stays outside the timings. The original release and sampled-row checks remained active. No timing outlier was deleted.

### 05:25–05:33 · Look for counterexamples beyond the stock airfoil

* Completed the six remaining same-mesh geometry audits. Seven of nine additional cases passed both all-row and field tests with all four methods. The tilted bridge failed the HH field comparison with all four. The stock maximum was 1.794e−10 at 185° with 82 angles over the target. It passed the independent all-row algebraic checks. The untilted bridge passed, despite nearly identical dense condition estimates. The four narrow-gap slabs gave a maximum 7.535e−11 VV difference in stock.
* Added follow-up controls for the coating, both bridge orientations and the four slabs with direct angular solves on the compressed operators. Specified reverse-order repetitions of all the early screen and alternative-basis pairs before those timing blocks began. Scheduled projection-on checks separately from timing.

### 05:33–05:52 · Check generality, schedule follow-ups and audit the records

* Finished 108 geometry timings in matched reversed orders at 05:50. There were no rejected reconstructions requiring recovery. The nonzero-row method was slower in seven of nine case means. The 60 µm bridge improved mainly in assembly. Both the asymmetric PEC and the distorted magnetic case declined QR before reconstructing. The P3 HH fallback persisted.
* The first combined readback failed because the magnetic case has no `compressed_assembly` timer. The collector now uses the reported `hmatrix_assembly` for both members of that pair and explicitly records the timer name. No solve was discarded, rerun or assigned zero assembly time.
* Matched the historical stall onset by both wall offset and accumulated process CPU in each of 16 stock processes. All 32 observations fell in H-matrix assembly with cross approximation on the stack. This localizes similar work. It cannot recover the historical waiting thread.
* Scheduled two alternative batch caps, an asymmetric high-frequency airfoil, two 600 µm gap cases and independent repetitions of the key diagnostic runs. The 600 µm two-body test was motivated by a reported equilibrated miss in [the PR #64 benchmark ledger](https://github.com/14cole/20261028_GRIM/pull/64). Only the pinned PR #63 product was run here. The follow-ups stay separate from the original nine cases.

### 05:53–06:48 · Separate basis stability from the cost of refusal

* An extra double projection plus a small Cholesky QR reduced the largest high-band Gram error of the extended nonzero-row basis from 0.0385 to 5.64e−15. The maximum scaled solution-basis condition estimate stayed near 164. The improvement in orthogonality did not imply an equally large change in the solution.
* Discarding the basis after correcting a rejected batch reduced second-batch failures at 9 GHz from 66 to two. It introduced two failures at 8 GHz and increased the 10 GHz count to 22. The new ranks were 39, 41 and 44, compared with retained-span extensions of 22, 24 and 26. Correction still passed.
* The first 8–10 GHz comparison of the RHS-only screen gained nothing. A premature VV rejection activated the existing shared hint and suspended HH. Using the actual denominator after the basis solve saved 0.98% in the first pair with identical fields. The direct control saved 0.33% at a cost of 74.6 MiB. The extra orthogonalization saved 9.44% in its first pair. These are first-pair observations, before the reversed-order repetitions.
* The pre-solve bound was too loose and the post-solve bound was late. Scheduled a separate experiment that estimates the denominator for one selected column using the existing inverse. The probe can decline an attempt and can never certify acceptance. Also scheduled full and non-stock comparisons of the reorthogonalized basis. These exploratory additions are separated from the primary pooled statistics.
* All four methods passed same-mesh double LU comparisons at the first four airfoil frequencies. The comparison does not treat agreement with PR #63 alone as a reference test.

### 06:50–07:06 · Recover the dense 6 GHz audit without changing the RAM policy

Five GHz passed. At 6 GHz the automatic dense request refused live space for the residual spool after 12.25 s. Requesting disk explicitly with the ordinary two-channel call produced the same refusal after 12.73 s. Peak private commit was about 9,493 MiB in each attempt. Neither returned a reference.

Ran TE then TM through the solver's supported single-polarization diagnostic entry point on the same mesh, so that no optional partner matrix was held. Both used the solver's explicit disk residual path. GHOST's original channel packer placed their two distinct physical outputs in the normal VV/HH order. All 2,888 original solution columns passed the dense audit. The process took 140.70 s and peaked at 5,113 MiB. The [admission plans](results/plans.csv) show one 4,656,697,600-byte matrix per channel, a 5,842,026,752-byte forecast and the unchanged 256-column cap. [Excluded attempts](results/attempts.csv) are separate from all estimates.

### 07:07–07:25 · Check the 8 GHz memory refusal and calibrate file-backed dense LU

The original 7 GHz automatic disk job passed in 183.20 s, peaking at 6,941 MiB. At 8 GHz the ordinary request failed the live spool check in 14.58 s. Single-channel disk mode failed the same check in 15.27 s. Private allocations alone peaked above 8,430 MiB. These failures are workload and headroom dependent.

* Tested an ordinary mmap-backed NumPy view at 1 GHz. The solver refused to overwrite a borrowed matrix. This was the correct outcome. That trial is excluded.
* Implemented an optional Windows allocator in the **reference harness only** for one NumPy-owned Fortran array backed by a temporary file. Preserved admission, cancellation, the original full matrix price, the solver's existing disk spool, factorization and all quality checks. Verified restoration and release in the self-test and after each complete channel. Compared against already completed references before proceeding.
* At 1 GHz, all four stock residual block summaries matched the ordinary two-channel reference. The largest absolute VV/HH field differences were 4.62e−14 and 4.07e−14, normalized 4.17e−15 and 3.73e−15. This comparison changes both storage and the two-channel call.
* At 6 GHz, the reference call structure and disk mode were matched. Both complex fields were bit-identical, and the four residual blocks again agreed exactly. The matrix and peak admission prices matched the original split solve. The reference run checked stock only. Its 126.76 s wall time cannot establish a storage speedup.

### 07:25–07:30 · Finish 8 GHz

The admitted file-backed reference completed both 22,730-unknown factorizations. Its two successive mappings each held 8,266,446,400 bytes, against 9,742,079,552 forecast bytes per solve. The process took 281.16 s and peaked at 8,746.38 MiB. None of the 2,888 captured columns failed the dense residual checks. Selective correction gave the largest physical error, 5.55e−13, and the largest HH field discrepancy, 4.28e−12. Both stayed under their respective limits. No additional VSS 8231, Volsnap 25 or NTFS shadow dismount was present in the monitored Phase 2 window as of 07:30 UTC.

### 07:30–07:38 · Recheck wait attribution

The 8 GHz file-backed reference triggered one scheduler query. Two independent Python samples taken during the 2.077 s equal-CPU interval showed the temporary-file resizing step. The scheduler observation came after the interval ended. Added a separate record of in-window and adjacent frames to make that lag visible. For B2, checked the historical timeout volume against the original trace directory and confirmed they match. Read-only searches of available storage channels revealed no competing storage event in the selected 75 s window. Kept only event IDs, time bounds, counts and a Boolean volume match. The reference-only pause and B2 are different observations.

Disambiguated peak RSS for the measured correction from the peak including final batch bookkeeping. Added private commit, high-water increases and the actual failed-angle lists to the timed records. This changes no collected timing or solver output.

### 07:35–07:45 · Verify the exposed second-batch failure against dense LU

The native automatic 9 GHz request stopped at the spool recheck after 16.36 s. The file-backed independent reference passed both channels in 415.38 s, peaking at 10,966.92 MiB. The original allocation was 10,495,592,704 bytes per polarization and the admitted forecast was 12,118,784,256 bytes. The high-memory reference did not reproduce the long pause.

All four variants passed every full-row test and both field comparisons. After correction, the maximum HH equilibrated residual was 4.034e−13 at 272°, immediately before the 66 repaired angles, and the maximum HH field difference was 2.903e−12. Nonzero-row QR gave 1.152e−13 and 1.445e−12. This motivated a second independent, per-angle check of corrected versus already-accepted columns at 8, 9 and 10 GHz, as well as checks of the coating and the two bridge orientations.

Reserved two additional full pairs each for exact-support QR and selective correction with the consolidated harness. These pairs are reported independently of the original estimates. Extended the reorthogonalization and single-column screen comparisons to the extra gap cases so the methods have matching coverage.

### 07:48–07:58 · Complete the primary comparison

The ordinary 10 GHz dense job was refused at live spool admission in 18.88 s. The calibrated file-backed solve completed in 537.62 s at 13,359.31 MiB peak with both 28,402-unknown mappings released. All 2,888 columns passed. Across the ten frequencies, 40 airfoil method/frequency comparisons passed with zero excitation differences. The largest physical and equilibrated errors were 5.552e−13 and 4.034e−13. Stock-relative and dense-relative field changes are recorded separately. The two failures among the nine original non-stock cases remain in the results.

Started the isolated regression matrix after the final primary job completed. The consolidated harness added direct operator-residual attribution, relative-residual memory boundaries, the one-column inverse probe and the additional case definitions. Each timing pair still uses the same harness on both sides.

### 07:58–08:18 · Validate the consolidated experiments

All 14 test configurations passed under native Windows. Stock, exact support, selective refinement, equation weights, the extra orthogonalization and the inverse probe each ran the same 146 existing tests with projection checking disabled and enabled. The two safety runs passed the same 28 injections each. Compared the actual test identifiers in order, including the injection disclosures, against the [initial test inventory](results/test-index-initial.json). In total, 1,808 test executions passed. All four solver comparisons and both extra methods use detached checkouts of the identical PR revision. The test environment used one BLAS thread per numerical library. Timing work returned to four. Both trees were clean after testing.

Started the supplemental serial queue with two 10 GHz peak-location probes, then compression-off controls paired with new dense reference solves. The timing jobs have no memory instrumentation beyond their shared measurement harness.

### 08:18–08:23 · Locate the peak and separate the two material failures

Both 10 GHz high-water observations fell in the relative-residual function of the first 256-column VV batch. The measured rise above entry RSS was 277.375 MiB each time. This is close to five 28,402 × 256 float64 arrays. Added two follow-up norm-call observations, outside timing, to distinguish the real and complex norm steps. A small-array test of the observer initially rejected NumPy's conversion of axis 0 to the one-element tuple (0,) inside the call. The corrected observer checks either equivalent representation. It returned bit-identical real and complex norms in two layout tests and left the profiler unset.

Compression-off controls for the coating, both narrow bridges and four slabs reproduced their earlier dense classifications. The coated HH retained-operator residual was at most 2.692e−14 under dense equilibration, while the operator discrepancy reached 1.187e−12. The rotated bridge missed the HH field target at the same 82 angles with a 1.794e−10 peak. Both negative controls reproduced the discrepancies without any angular reconstruction. All four new dense field pairs were identical to the first references.

### 08:22–08:30 · Projection sensitivity

With projection validation enabled, all 16 primary results at 9 GHz and on the coating, rotated 60 µm bridge and P3 mixed sheet matched their corresponding projection-off capture fields exactly. The P3 case still used the mixed backend. The changes in validation did not remove the rotated HH field discrepancy. Projection-on jobs are controls, excluded from timing estimates. Started the reverse-order block for the basis and refusal sensitivity tests.

### 08:30–09:17 · Preserve the reversal in the late-screen comparison

Unit scaling, clearing the basis after correction and reorthogonalization all gained time in the second 8–10 GHz pairs. The direct control and the very conservative early screen were close to flat. The late screen had saved about 1% in its first pair. In the second pair its process took 249.87 s versus 230.85 s. About 17.7 of the 19.0 extra seconds occurred in assembly, before the screen runs. At 9 and 10 GHz the assembly times changed from 52.25 and 58.86 s to 60.31 and 68.61 s. All coefficient counts, thread settings and ranks remained consistent. The next two processes also spent about 60 and 68 s in assembly, including the unmodified control. The later stock control took 261.42 s with 467.9 CPU s. There was no flat-CPU trigger.

Kept all observations. Added an independent later block of two reversed pairs per screen, separate from the original estimate. A read-only [processor counter sample](results/perf-state.json) during the following 128-column stock control reported no active performance limit and a zero processor queue at the instant sampled. It cannot reconstruct the earlier operating state. The extra query occurred outside the primary comparisons. No machine setting changed. The 128-column stock control still failed its initial HH reconstruction, this time on 13 of 128 columns.

### 09:18–09:24 · Restart an interrupted pair

The first 128-column nonzero-row process ended with its execution session during assembly, without a solver exception, exit record or complete fields. Its 94.42 s stock partner had finished. The pair was unusable. Preserved both entries in [excluded attempts](results/attempts.csv) and repeated both sides from new processes under the `1r` labels. No change to the algorithm, thresholds or workload. The completed partner is an observation only, excluded from the paired estimates.

### 09:24–10:21 · Change the partitions and bend the airfoil

Reran the interrupted pair in full and finished two order-reversed pairs each of nonzero-row QR, row balancing and one correction, at 9 GHz. With width 128 the original HH batch failed on 13 columns. Retaining the basis after successful correction exposed 6 and then 56 more failures. With width 192 the counts were 15 and 72. Every correction passed. Nonzero-row QR and row balancing avoided all of these retries. Nonzero-row QR improved process time by 8.90% and 8.99% respectively. These are sensitivity measurements, with no change to the default width.

With the camber from the asymmetric foil benchmark and the high-frequency mesh policy, all 15 initial HH corrections passed. The next 105 columns exposed a genuine limit of one-step recovery. On both timing repeats 69 failed initially. Of the first 64 corrections, 22 still failed at 290–298° and 306–318°. The remaining 5 were never attempted. The whole-batch path recomputed all 105 from their original RHS. Retaining that cost, one correction gained 5.24% against its control, compared with 9.46% for nonzero-row QR and 9.20% for balancing in their respective pairs.

Captured all three and the stock result. The independent file-backed 25,598-unknown LU completed in 405.51 s with a 10,949.56 MiB peak. All 2,888 column checks passed the dense thresholds. Maximum normalized field differences were below 1.70e−12 VV and 2.20e−12 HH. The one-step path reached a 3.19e−13 maximum HH equilibrated error **after** complete recovery.

### 10:13–10:22 · Design a bounded follow-up

Added a separate opt-in second correction only on the subset that still fails the first check. No benchmarked process used this variant yet. The direct retry remains the final numerical recovery. Added 10 injected tests for that path and per-chunk recording of failed rechecks. Reserved reversed timing pairs, fresh dense references and a per-angle audit on the cambered case. The original estimates and the unsuccessful one-step attempt stay in the record. No tolerance, forecast or product file changed.

### 10:21–10:35 · Repeat the column diagnostics and strengthen the evidence checks

A new stock process repeated the original ranks and failed angles in each of 13 checked batches, including both passing HH batches at 7 GHz. For example, the maximum sampled error at 9 GHz in the first HH batch rose from 2.01e−14 to 5.03e−13, while the controlling full dimensionless error remained 1.873e−12. A second one-correction process reproduced all 122 failures and repairs. A fresh support-restricted QR process again passed all 12 checked high-band batches. Its maximum HH check was 2.66e−14.

Added diagnostics that preserve rejected vectors privately in the later two-step captures. A separate dense process can then measure those exact vectors and the intermediate steps, including residual components. Four small recorder fixtures passed. The first exploratory fixture was missing a prior mock batch event list. Fixed the fixture before testing split-angle joins, discarded chunks, changed right-hand sides and changed operators. Extended the safety suite with eight support or reorthogonalization cases. The offline audit now also checks matching operator work and forecast fields across every timing pair. A first audit found no differences over the first 424 such comparisons.

### 10:35–10:37 · Test the wider gap

The fresh 1 GHz `bodies600` comparison exposed a third kind of transfer concern. **All** 361 VV and 361 HH columns exceeded the dense equilibrated bound for stock and all three original experiments, despite normalized fields below 1.48e−11. Stock maxima were 1.538e−12 VV and 1.464e−12 HH. The 600 µm mixed bridge passed both checks. It differs in outline, connectivity and discretization, so the two results cannot isolate a sheet effect. Added a matched separation control from the pinned benchmark, `bodies100mm`, with the same two sheet-free shapes and material assignments farther apart. Extended the independent direct-solve residual concentration records to both polarizations.

### 10:36–10:42 · Repeat with direct columns on the same compressed operators

The 600 µm bridge still passed. The sheet-free 600 µm pair missed the independent equilibrated criterion on all 722 columns with compression off. VV peaked at 1.5382e−12 at 73° and HH at 1.4645e−12 at 55°. The VV residual on the retained operator had a 4.23e−17 maximum with the dense denominator. Its discrepancy term reached 1.5382e−12. Corresponding HH maxima were 2.43e−14 and 1.4644e−12. Both dense field arrays were bitwise identical to their respective earlier references. This result merits separate investigation of operator fidelity even if angular changes are deferred.

### 10:42–10:50 · First paired one-column probe

The first 8–10 GHz pair took 228.363 s stock and 220.375 s with a one-column estimate. The method probed all six VV trials without refusing any of them. At 8, 9 and 10 GHz the respective HH probes were columns 243, 145 and 254 of the first batch. Each was a true rejection. They estimated 1.1923e−12, 1.1874e−12 and 1.5567e−12 by 0.578, 0.667 and 0.774 s after batch entry. The three first HH batches saved about 9.04 s together. All three second HH batches remained suspended. The 9 GHz angle illustrates why the estimate is only a refusal heuristic. The largest leakage numerator occurred at 145° while the true maximum checked ratio was at 9°.

### 10:49–11:31 · Full-band cross-check and generalization

First full-band reorthogonalization pair, 404.62 → 382.29 s. All 40 batches reconstructed. First full-band probe pair, 405.54 → 394.53 s. It kept the 34 passing trials, sent the three rejected batches directly to solve and retained all three subsequent suspensions. These are interim pair results.

Across the next two reversed pairs for each of the nine original transfer inputs, the probe reproduced the unchanged fields exactly in all 18 comparisons. No batch changed disposition. Of the 52 passing trials, 36 got a bound without an inverse application, 12 used one column and 4 had no probe. Mean changes ranged from −0.32% to +0.63%. Extra reorthogonalization ranged from −0.55% to +0.91%, with the largest normalized field change of 9.09e−12 on the coating. Results support a high-band-specific benefit in this workload, with no justification for a geometry-specific selector.

### 11:29–12:03 · Reverse the high-band probe and full-band pairs

The later stock and one-column probe took 406.275 and 399.507 s. The corresponding support-restricted and reorthogonalized comparison was 404.740 and 382.353 s. The high-band reversal took 229.551 and 219.248 s. Mean reductions over the two orders were 2.19%, 5.53% and 3.99%. All three refusal decisions repeated, with the same probe angles. No passing stock trial was refused. Orthogonality improved substantially, but at 9 GHz the solution-basis condition number was essentially unchanged from the simpler support-restricted QR. Kept the two approaches separate for dense validation.

### 12:03–12:35 · Repeat the stress cases and account for launch costs

With two reversed pairs each, support restriction plus reorthogonalization changed wall time by −6.55%, −8.01% and −9.36% for 128, 192 and cambered respectively. The probe changed those times by +0.40%, −3.14% and −4.42%. Its selected HH angles 119°, 160° and 227° flagged the first failure in all six pairs, with no lost passing batch. All three 128-column original comparisons for support restriction, row weighting and the probe had a slow startup on one side. The signs of the angular and process effects disagreed for the probe. Added launch and exit boundaries to the compact records and reserved a separate reversed block for these three tests. Kept every original pair.

### 12:35–12:44 · Find a short assembly wait and inspect the lock holder

The read-only event refresh found two later VSS starts. No 25 timeout had appeared. The 09:18:14.527 UTC event did not overlap a completed trace. At 10:00:05.714 UTC the 192-column 9 GHz stock control was in assembly. The longest flat interval was 0.43382 s. The longest low-progress span lasted **0.649987 s**, just shy of the unchanged scheduler capture threshold. It began about 711 ms after the VSS event. The Python samples inside it show one worker at the cgroup memory-limit file open with the global construction lock held, and three at the two lock statements. The owner was the same on the first two observations with no CPU advance, then changed. The controlling stack descends through the live construction allocation check. No similar coincidence was found at the 128-column slow probe startup.

Extended the retrospective readback to compare that signature across jobs and recorded filtered counters, local thread aliases and an alignment bracket. In the first 79,236 H-matrix assembly samples, six showed an open and three peers at the lock. Only the above consecutive pair had the same open thread and unchanged CPU. Added four ordinary stock runs with passive timing of native opens and construction checks. No wait or system snapshot is injected by these diagnostics. The source for the original solver, monitor threshold and memory checks remains unchanged.

### 12:34–13:22 · Recheck both corrections and untouched columns

Independent dense references for the probe and extra projection passed all 14,440 full-band columns. The new high-band references returned identical fields to the original ones. The 7 GHz reference using a different channel and storage schedule moved by 5.96e−15 VV and 2.23e−13 HH. At 8, 9 and 10 GHz the greatest one-step coefficient differences were 3.19e−9, 3.23e−9 and 4.92e−9, respectively. All three were on untouched columns. Recorded per-angle discrepancies, fields and action, with no change to any acceptance criterion.

### 13:22–13:26 · Resolve late scheduler queries

Two Python stack samples during a 0.652 s flat period at 9 GHz showed a residual spool write. At 10 GHz five flat intervals of 0.65–2.28 s coincided with temporary-file resizing for the second file-backed reference. The longest low-progress window spanned 3.26 s. External snapshots often arrived after the flat intervals. Both jobs are dense-only references. Added an earlier observer for the later untimed jobs. On a short local sleep fixture it recorded 21 observations with the waiting thread visible. The PID filter, sampling lag and complete query brackets are retained for interpretation. No timing pair uses this additional observer.

### 13:26–14:05 · Check batch width against independent LU

Completed the independent six-method checks at widths 128 and 192. All 8,664 columns passed. Peak one-correction physical errors reached 8.926e−13 and 8.450e−13 on the untouched HH angles 270° and 251°. The relative HH field differences from that same method at width 256 were 2.09e−12 and 3.48e−12. Support restriction moved by 2.74e−13 and 2.66e−13, while the HH fields of stock and the one-column probe were identical across widths. Dense LU itself moved by at most 3.72e−15 HH. Included the per-channel width comparisons. The secondary methods also inherited the failure on the sheet-free 600 µm case and passed the wider bridge case.

### 14:05–14:14 · Confirm projection sensitivity and plan two controls

All eight additional projection-on results matched their ordinary captures exactly. Reserved a separate four-process delay experiment to isolate the effect of placing a 4.5 s wait inside versus immediately after the construction lock. The trigger is local to one solver worker. No system-level event is forced.

A second follow-up separates sampling from norm choice. The seven direct controls provide fixed vectors. The repeated dense audits retain the residuals privately so the sample-check metric can be evaluated on every equation and on each recorded validation selection. This does not use the independent reference to tune the solver. Both sets of controls stay out of the timing estimates.

### 14:09–15:04 · Reverse the leading comparisons and observe the norm calls

Both later full sweeps with support restriction improved (−6.39%, −5.65%). The one-step method likewise improved (−4.82%, −5.06%). All 80 frequency outputs were byte-identical to their corresponding captures. In the eight later processes the peak again fell after the 10 GHz first VV check and before returning from that batch.

Narrowed the peak with two diagnostic jobs. The complex excitation norm set the lifetime record in 28.49 ms on stock and 28.10 ms with support restriction. In both, the high exceeded current working set at norm entry by 221.90 MiB. The supplied complex array contained 110.945 MiB. Observed size and installed source agree with a pair of temporary complex arrays. Both jobs reproduced the corresponding 10 GHz fields. No attempt to reduce forecast or drop the relative-error report was made.

### 15:04–15:50 · Repeat all three high-band screens

The one-column probe won both later pairs, with a 3.46% mean reduction. Across both blocks it won four of four and saved 3.73% overall. The late denominator screen improved by 0.85% in the later block. Its earlier loss still left a combined 1.42% regression. Both reproduced the stock fields exactly. The RHS-only bound again refused all three first VV batches. It lost both later pairs and added 77.0 MiB of mean peak across four pairs.

Completed the first 612 manifest entries, including the early monitor control. Only then enabled the prestarted scheduler observer in the measurement launcher for the next diagnostic block. Both sets of 46 isolated fault and boundary tests passed with projection checking off and on.

### 15:50–15:57 · Extend the sample comparison to the accepted HH vectors

The offline checks on the completed portion verified 768 like-for-like operator pairs, all 150 captures against dense references, the original failure counts and the peak location. The read-only Windows log refresh found no further snapshot timeout. In one later one-step run, the 10 GHz HH factor reported a maximum accepted sample error of 9.962e−13, close to the unchanged 1e−12 limit.

Extended the untimed HH audits to evaluate the sample measure on every independent dense row, both on the corrected columns and on the accepted, untouched ones. The capture records the actual denominators and new live sample checks. These calculations are outside the numerical gates. The nine recorder fixtures now include checks of nonidentity row order, changed input and operator identity, replay of a known hit and miss, and a changed dense batch partition. All nine passed.

### 15:50–16:13 · Native suite and injected tests

Every native test configuration passed. The final run contained 14 executions of the 146 solver tests and two of the expanded 46-case recovery suite, for 2,136 successful executions. Rechecked ordered test identifiers and confirmed that every initial injection remained present. The original 1,808 executions remain separate in the history. The maximum number of independent solver test names is 146. Each configuration reran the same suite.

### 16:13–16:18 · Delay one actual assembly worker

In the first pair the delays occurred at the pilot stage, in the reversed pair among the remaining tasks. Each delay lasted 4.5 s. With the lock held, all 18 and 17 Python observations respectively showed two workers at release or three at entry. After release, all other workers were idle at 33 of 35 observations. In all four cases the coordinator waited for a specific result in all observations, consistent with ordered consumption and bounded submission. After the first second each run accumulated at most 0.046875 s CPU between samples in the delay. All four fields were identical to stock. No external storage event was triggered.

The prestarted observer made 29 complete queries in the separate 4.463 s positive-control plateau. Every one identified the sleeping main thread in a waiting state. These synthetic observations strengthen the identification of a serialization mechanism but cannot attribute a real historical storage wait.

### 16:18–16:23 · Observe the Windows lookups without an injected delay

All 9,030 live construction checks in four fresh processes performed both attempted Linux limit lookups with the lock held. All 18,060 failed to find the file. These opens took 2.770 s in aggregate inside 6.717 s of live checking. Another 28,783 checks reused observations. None of the measured opens took 20 ms. No CPU plateau triggered a query. All 1,845 continuous scheduler records were collected in the passive runs, and all four fields matched stock. A change in implementation would need its own timings.

### 16:23–16:29 · Reproduce and recover the harder 9 GHz failure

The first correction failed again at 22 angles on the cambered foil. A bounded extra pass on only those 22 reduced their maximum checked error from 1.809e−12 to 1.469e−14, with no change of operator. The 289° angle just below the failed range passed after the first step at 9.908e−13. The cambered worst trial at 311° had a dominant amplification of 2,092,830 for vector 80. Support restriction avoided both rejections. Stock geometry at 9 GHz again needed 25 and 66 single corrections with no second pass. The same-mesh and timing comparisons are separate from this attribution block.

### 16:29–17:34 · Reverse the bounded-refinement comparisons

The two-step path won all four full and high-band pairs, saving 5.09% and 8.90% respectively. It never took the extra step on the stock airfoil. The second step was needed only on the cambered case and ran on the same 22 columns in both timed processes. It took 0.213 and 0.216 s. The complete second batch fell from a mean 4.559 s in the earlier one-step block to 2.368 s. Whole-run savings versus local stock controls were 7.60% on the cambered foil, 6.45% at width 128 and 6.75% at width 192. The shorter cases showed negligible gains and losses, including a 0.60% mean regression on the slabs. No peak RAM credit.

### 17:34–17:46 · Check the cambered trials against dense LU

The five new projection runs matched the ordinary fields. The cambered capture reproduced both timings, the diagnostic run and the projection check. The new reference verified all 190 intermediate and final HH trial records. Of 84 initial rejects, 67 also failed the dense audit. All 84 first-step vectors passed that audit while the original dimensionless gate still refused 22. Their largest relative coefficient difference dropped from 6.07e−9 to 6.04e−11 after the last correction. All 722 final dense comparisons passed. The largest final coefficient discrepancy was on an angle that had never been rejected.

### 17:46–17:48 · Distinguish the P3 solver's internal sheet correction

The first two-step sheet capture stopped at an assertion in the untimed recorder. It had mistaken the factor's existing `_sheet_refine` recheck of solved basis RHS for a check on angular columns. Preserved the trace and status as [an excluded attempt](results/attempts.csv). Limited the recorder to angular trials, retained the independent internal check and recorded its basis counts separately. An unrecognized caller still fails closed. Added a tenth fixture, reran the ten successfully, then repeated the entire sheet capture. The solver's two internal VV corrections covered 33 and seven basis columns. No angular correction fired. The capture matched stock fields exactly and passed all 722 same-mesh dense column checks. The coating still failed 361 HH equilibrated tests.

### 17:48–17:56 · Repeat the low-band checks and test launch order

Repeated the independent 1–6 GHz solves for bounded refinement. All 4,332 columns passed, with maximum physical and equilibrated errors 1.42e−13 and 1.97e−13. The six dense field arrays reproduced the first references exactly. The lower-frequency runs incurred no selective repair. Verified all 166 completed captures and the 216 matched timing pairs available at this point.

Grouped the elapsed changes by launch order within each workload and method. Full-sweep support restriction saved 6.25% with stock first and 5.45% with the experiment first. The high-band late screen was sensitive to the order, +3.98% versus −1.17%. Preserved the original regressions. Added an offline check of balanced order and the change in launch, frequency, inter-frequency and teardown times. Confirmed that the airfoil hashes pin both CRLF copies.

### 17:56–18:08 · A longer file write stall in a dense reference

The 7 GHz repeated LU passed and reproduced the small ordinary-versus-separate-channel differences seen earlier. At 8 GHz all five rejected trial columns happened to pass the separate dense physical and equilibrated tests even before correction. The solver still rejected them on its own dimensionless test. The worst coefficient difference on those five dropped from 2.51e−9 to 3.53e−11. All 361 accepted HH vectors matched the one-step results. At 251° an untouched column reached 9.988e−13 with the sample metric applied to all dense rows.

The 8 GHz dense reference ran for 264.37 s. Its 4.688 s zero-CPU window overlapped a write to the native dense residual spool. The observer recorded the main thread in a Windows executive wait in 30/30 queries. The first triggered observation took 5.82 s to arrive and missed the window. Preserved the independent query times, included every counter sample for each long window and verified the aggregates. A separate event query found no simultaneous snapshot start or timeout. These waits are excluded from the compressed timings. The 96 actual timed 8 GHz intervals all showed solver CPU progress across consecutive samples.

### 18:04–18:13 · Distinguish two kinds of rejected 9 GHz vector

The repeat returned the same dense VV and HH fields as the original. All 25 first-batch rejects passed the dense checks before repair. Of the 66 later rejects, 33 missed the dense physical and 62 the dense equilibrated target. The four passing both were the endpoints 273°, 274°, 337° and 338°. All 91 original rejects passed both native and independent checks after a single inverse application. The largest relative coefficient discrepancy in that second subset fell from 2.124e−6 to 1.474e−9. All 361 final HH solution columns agreed exactly with the earlier one-correction capture. No long pause appeared in the dense repeat.

### 18:13–18:22 · Finish the stock airfoil repeats and the 600 µm pair

The last stock LU passed all columns, with maximum physical and equilibrated errors of 5.210e−13 and 2.642e−13 for 10 GHz. The 17 first and nine later trial rejects there all passed the separate dense tests even before repair. The full set of 50,540 captured 1–10 GHz columns passed for the seven methods. Independent references agreed exactly between the primary and last blocks except at 7 GHz, where the largest normalized field difference was 2.232e−13. All 29 projection-on profiles matched their captures.

The 10 GHz dense job had a 0.542 s low-progress interval during file resizing. The prestarted observer recorded four executive waits inside it. Both 600 µm dense references reproduced the earlier fields exactly. The sheet-free pair still missed all 722 equilibrated checks, and the bridge passed.

### 18:20–18:35 · Repartition 9 GHz and repeat the direct references

At width 128 the repeated LU found 56 independent misses among 75 rejected reconstructions. At width 192 it found 31 among 87. The largest dense physical error at width 128 was 3.695e−12 before correction although the equilibrated error stayed below 2.39e−13. All 162 rejected reconstructions passed both the native and dense checks after one correction. The numerical audit spans all seven methods and 10,108 captured columns across these two widths. Across all six high-frequency HH cases the sample-check metric evaluated on every independent dense row stayed within the threshold for all 2,166 final columns. The closest margins belonged to untouched columns. Repeated the dense references for the first six direct-solve controls and retained the signed residuals privately for the separate fixed-vector checks.

### 18:35–18:40 · Change separation while retaining the two outlines

Moving the two sheet-free bodies to a 100 mm gap preserved the material values, segment settings and 4,348 unknowns. The midpoint moved 5 mm horizontally. No timed process needed an angular retry. All eight captures failed 713 of their 722 dense equilibrated tests. In the direct-compressed case only HH 311°–319° passed. A narrow gap cannot be necessary for this result. At the worst VV and HH angles, respectively, the largest 292 and 293 individual equation contributions accounted for half the equilibrated numerator of the operator discrepancy.

### 18:40–18:56 · Reverse the delayed starts

Completed the original 791 scheduled jobs, including the last six launch-order pairs. The three 128-column repeats had no startup over 1.46 s, compared with three over four seconds originally. Support restriction, balance and the probe gained 6.03%, 6.70% and 2.00% respectively on the new pairs. The probe gained only 0.80% with all four comparisons included. No paired job was removed for a time or memory outlier.

### 18:55–18:59 · Test the validation metric on every equation

All seven extra processes reproduced the direct solutions, excitations and retained residuals exactly. No column failed the sample formula on all dense rows or under any of the nine selections for that case. This includes 1,796 columns over the dense equilibrated limit and 82 over the separate field criterion. The largest full-row sample formula result was 5.1425e−13 on the tilted bridge. The all-row checks used fixed vectors and fixed scales, without modifying validation.

The aggregation audit stopped because the parser recognized the repeated method marker only after a comma. It counted the seven standalone `audit-+direct` rechecks in the primary column totals. Parsed the profile prefix before splitting its method list. The distinct primary and repeated tables then passed the original 361-angle coverage assertions, including 20,577 individual per-angle residual and field comparisons. No measurement or threshold changed.

### 18:58 · Close the remaining coverage gaps

The field audit covered every timing. Of 912 timed frequency observations, 870 also matched a dedicated coefficient capture for the same method. The other 42 came from the secondary 8–10 GHz controls. Added 18 captures and three independent LUs to the end of the manifest to cover the RHS-only screen, late screen, compression off, clearing the basis, unit weights and the diagnostic post-QR mask. The initial 234 matched pairs and all earlier jobs are unchanged. Enabled the same prestarted scheduling observer for the three new untimed dense references.

### 18:59–19:26 · Repeat the 8 and 9 GHz references for six additional modes

The first 12 added captures reproduced the earlier fields for each mode. The two new dense references reproduced their original VV and HH fields exactly. All 8,664 new column comparisons passed. The largest equilibrated residual in these captures was 2.209e−13 for the 9 GHz variant that discarded the basis after correction.

The 8 GHz reference had two flat CPU windows of 0.762 and 0.869 s inside a 1.958 s interval with only 31.25 ms of CPU progress. All ten complete scheduler observations in the two flat windows placed the main thread in an executive wait. The Python stack was in the original residual spool write. A 0.973 s low-progress interval in the 9 GHz reference placed four of six queries in an executive wait on the same code path. Neither reference contributes to the performance comparisons.

The portable reviewer now rebuilds coverage counts from the recorded frequencies, matches every observation to its method's coefficient capture, and checks field maxima even when the common reference and that capture's own LU differ a little. The exception path for distinct references checks the reverse triangle inequality on absolute changes. It does not change the solver tests.

### 19:26–19:45 · Finish the 10 GHz comparisons

The six 10 GHz controls reproduced all earlier fields and passed 4,332 independent column checks. Their LU repeated the reference fields exactly. During one 0.6504 s low-CPU window the reference read 1,192,429,568 bytes and all four scheduler observations showed the main thread running. Its stack was in the residual spool product. The low-progress indicator alone cannot establish a blocked thread. No additional VSS or Volsnap timeout appeared in the filtered event data.

The main manifest finished with 812 entries including two observer controls. The additional four injected worker delays and seven fixed-vector comparisons were recorded separately. All 991 non-reference, non-capture frequency observations reproduced the corresponding capture fields. The 200 captures cover 144,400 solution columns. There were no added misses from the last 18 captures. Repeated dense jobs were counted separately. The 32 captures with at least one independent miss remain in the tables.

### 19:46–19:47 · Audit the compact export

Regenerated the figures and tables from the complete manifest. Rechecked all ten recorder fixtures. The standard-library reviewer passed on Python 3.13.18 and 3.11.0, including a run with individual timing blocks. The separate strict numerical check exited with status 1 as intended for the four independent exceptions. The compact export includes an LF-normalized SHA-256 inventory. The package checks cover CSV shape, JSON parsing, Python syntax, PowerShell examples, Markdown links, solver references, SVG structure, portable paths and exclusion of raw arrays and credentials.

### 19:48 · Reconcile GitHub history before publication

The read-only remote check showed the same PR #63 head and Phase 1 evidence commit as at setup. GitHub reported PR #63 merged separately at 06:00:20 UTC in [10baf23](https://github.com/14cole/20261028_GRIM/commit/10baf23478cda459863218696110eef0a536ae3f). The [remote main observed before publication](https://github.com/14cole/20261028_GRIM/commit/1d5501c38f8ac1cfdad332112dba51587b389874) was 15 commits beyond the pinned parent and 14 beyond the tested PR head. Kept the requested revisions for all comparisons and the original evidence parent. Results for the coating and other cases require a separate check on later solver revisions.
