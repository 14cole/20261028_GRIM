# GHOST 2D Windows recovery review · engineering log

## 2026-12-18 01:05 UTC

Pinned the implementing kit at `97ecbdcd7ed5645ebf5cfc1ac2c1e7b9e7678c12` and verified the standalone SHA-256 `adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c`, all seven outer files and 248 inner entries. Created clean detached reference B and recovery R at `9031e3af37857db4cd78c330b57722d0f03885a4`. Both matched all supplied initial hashes before patching. Applied just `01-qr-correction-recovery.patch` to R. All 15 target hashes matched, including the two new test files ignored by ordinary Git status. Q reuses the earlier isolated Phase 4 checkout with the original exact-zero patch enabled. No production branch is used as a work area. The separate Linux fitting experiments are outside the Windows patch comparison.

The three native unittest runs started at 01:04 UTC under one BLAS thread. Plans cover the five Linux checks at fixed input and standard/weighted controls, the primary P1 fixture, all 17 requested IDs on seven additional mesh/order combinations, earlier reduced examples, asymmetric and tiled cases, the original airfoil band and independent fault tests. Treat condition failure as rejection even when a diagnostic produces output. Retain the all-row 1e−12 backward checks and the 1e−10 channel peak complex-field comparison. Keep dense admission, integrity, cancellation, version boundaries and resource limits intact.

## 2026-12-19 23:10 UTC

Baseline B, Phase 4 Q and recovery R passed 188, 193 and 204 native tests, respectively, in 96.748, 96.682 and 104.795 seconds. A preflight attempt failed at JSON encoding of an input path, before numerical work. The fix stores the file name. The unsuccessful folder is preserved separately. Subsequent F032 pilot on the archived 198–229° request verified serial launch, identical RHS values, independent dense LU and exact Phase 4 field hashes for both controls. Local HH field misses B/Q/R = 10/13/13. These are request-normalized counts. Full-peak normalization and full sweeps are still required.

Resumed with a verified input freeze and 49 distinct snapshots. At 23:06 UTC began the primary matrix of automatic and compression-off comparisons and the Linux anchors. The accuracy-only validation stream is seeded from 923641 for matching with Linux. Timing runs use the unmodified random stream. No adjustment to the quality gate is permitted for any accepted run. The ε400 diagnostic is recorded independently of the strict attempt.

## 2026-12-19 23:16 UTC

At 4T and 1 GHz, 5,832 unknowns, B tight reproduced 202 HH equilibrated misses and 4.41852957e−12 at 74°. B weighted missed 245. Q and R cleared both and returned identical X and field hashes for each fit. Standard B/Q/R retained all 722 misses. All primary physical and field comparisons passed. Correction was not invoked on the improved 1 GHz results. Both direct controls were bitwise reproducible.

One-thread Linux anchors so far differ in magnitude. Weighted half GHz B/Q/R missed 282/0/0 backward gates. HH peak for both QR arms was 9.232e−13. For weighted ε100, 43/43/0; R corrected 33 and 7 basis RHS in VV and attained 2.446e−14. Standard remained 722/722/722 with field misses 244/244/259. Keep the new misses even though the standard peak fell. The F032 pilot also failed when normalized by the archived full-sweep HH peak (B/Q/R = 4/9/9 versus request-local 10/13/13).

Built frozen per-request plans for all 136 prior IDs (43 unique full and 125 unique reduced inputs including the pilot). A new same-mesh four-thread LU will check each of 12 solutions per frequency for the airfoil. The measurement worker asserts exact mesh and excitation identity including across budgets. Prior mapped-dense NumPy helper rechecked against the local build manifest; it does not reduce the admission charge.

## 2026-12-19 23:26 UTC

One thread, remaining Linux anchors. Weighted ε200 B/Q/R backward misses 301/301/0, field 112/112/0. Both successful R nested corrections so far used 33+7 basis RHS. Forced tiles B/Q/R backward 171/171/0, all HH and no correction. R sampled 64 VV and 256 HH rows; the prior support-only patch did not narrow tiled QR. Neither fitting label changed the tile outputs. The 15 Linux and 171 Windows baseline tile failures do not share an angle. The new path cleared both populations.

All seven strict ε400 requests failed at the original 1e6 condition limit, dense included. Diagnostic weighted B/Q/R produced 351/351/0 backward and 310/310/0 field misses. Windows R field error 5.50e−11 versus 4.78e−10 in the kit. The platform dense-LU VV fields agree to 1.06e−12 but the weighted VV results differ by 5.17e−10. Windows and Linux VV maximum ranks 93 and 96, corrected RHS counts 33 and 40, despite the identical seed. There is no basis to waive condition rejection or promise a universal count. Recomputed the reference numbers directly from the included raw Linux arrays and per-batch residual vectors. Linux labels never enter the measured Windows totals.

## 2026-12-19 23:33 UTC

The 1T primary matched every 4T automatic and direct field and solution fingerprint (15 of 15), and the 4T half-frequency check repeated the same miss totals as 1T. Cross-checking the 408 historical records exposed an analysis hazard. Group F048 had a second accepted short QR block; five other records included direct tail angles. The reducer now checks each original batch and both the request and full peaks before comparing a reduced request's original overlap. All 408 archived counts rederive correctly. Added targeted controls for compression-off nested and tile runs, a larger tile, a P3 asymmetric tile, alternate batch widths and new validation draws. No estimates, thresholds or default policies changed.

A fresh extraction of all eight pinned Git objects constituting the outer kit reproduced every hash and 248 inner entries. The earlier Phase 4 support patch hashes to `cad0915fae5e2c64e47d3956f7b854ab5f154d2ae42d805d9bb441fa8dccf27e`. The validated system inventory and every named native test are under `results/`.

## 2026-12-19 23:39 UTC

The four-thread weighted ε100 and ε200 corrections cleared all backward and field misses. The single-count difference in ε200 baseline field totals (112 at one thread and 111 at four) is due to the newly assembled dense reference at VV 138°. The returned compressed fields match bitwise. The relative field errors there are 1.00025655e−10 and 9.99649734e−11; the peak VV dense-reference change is 1.81e−13. No crossing is rounded through the limit. The new standard ε100 result adds VV 119–121° and 211–224° and resolves 54–55° at 1T. The operator contribution peaks near 8.09e−11, while retained residual improves from 1.14e−12 to 3.82e−16. Additional plans isolate direct solves, alternate validation draws and short VV requests.

The 4T forced-tile check matched the 171/171/0 backward totals of the one-thread check. The sampled row IDs matched at both budgets. Coefficient differences between budgets were at most 6.67e−24 in magnitude, with zero returned coefficient tails. The independent equation recheck is a separate job.

## 2026-12-19 23:44 UTC

Completed the five independent anchors at both budgets. Including the rejected ε400 diagnostic, the per-budget backward totals over 3,610 columns are B 1,148, Q 866, R 0. Excluding it, B 797, Q 515, R 0 across 2,888 eligible columns. R still missed all 722 equilibrated columns with standard H-matrix fitting in each of the three nested and half-frequency cases. The 4T ε400 diagnostic R field peak was 5.513e−11. All 14 strict requests rejected on condition.

53 exact-support checks and 35 tile checks passed at each budget. Injected matrix generation and tolerance changes both forced an 80-column direct retry with the old span discarded. Optional reservation denials retained a usable basis. Hard allocation failure, interruption and cancellation propagated. A synthetic 1e−310 RHS triggered direct fallback and survived. A supplied residual with sampled error 1.450e−12 had full physical and equilibrated errors about 7.24e−13. A separate unsampled residual gave sample error zero despite 4.995e−10 full error. The combined check rejected both. This is an algebraic scope demonstration, not an observed geometry failure.

F005 reached 1.192267e−12 HH physical at 205°. All 103 weighted misses (129–231°) persisted with angular compression off and all 103 had operator term above the limit, retained peak 3.20e−16. F013 weighted retained 123 VV field misses (164–286°) on B/Q/R and R-direct despite clean backward checks. R and R-direct differed by only 3.59e−14 of peak in VV. Tight R passed both configurations.

## 2026-12-19 23:51 UTC

F032 repeated exactly at the full 361 angles. Weighted HH misses rose from B 45 to Q/R 50 at 68–69°, 221–222° and 268°. The maximum fell from 1.391e−10 to 1.177e−10. R-direct omitted reconstruction and still missed the same 50. Its field differed from R by at most 5.67e−14 of the channel peak. The tight variant had 17/28/28, adding 14 while clearing three.

All nine labels F053–055 and F093–098 retained their original target failures. The high-contrast 96 setting missed all 361 equilibrated HH columns with both weighted and tight fits; tight also missed 119 HH fields. F053 reproduced the mask but did not reproduce the earlier field digest. The same-machine weighted Q field differed by only 3.93e−14 of dense scale or less. Retain this and replay the original validation draw. At 55, weighted HH equilibrated dropped from 217 to 210 by introducing 19 and resolving 26. The additional weighted field miss was at HH 83°. Field masks for R-direct and R-auto matched for all these controls. Added exact recorded Phase 4 draws, including a late width-36 refit request, as separate controls.

## 2026-12-20 00:01 UTC

F019 at P2, 11,664 unknowns, reproduced all 361 weighted HH equilibrated misses on B, Q and R. The worst B error was 3.184e−12. Q and R reached 1.503e−12 at 27°. R-direct kept the same misses. The dense operator discrepancy component crossed the limit on all 361. The retained component peaked near 7.33e−16. Tight R passed the full request at 7.514e−13 maximum equilibrated. The default fit missed 722 equilibrated columns.

Prepared the late public failure probes to compare each returned angle with its own frequency and channel dense peak, verify both dense residual masks and check failed-factor lifetime at replay entry. The native solver rejects duplicated co-polarized frequencies, so the repeated-frequency replay uses two distinct frequencies and checks both from the start.

## 2026-12-20 00:07 UTC

Rehearsed the reproduction package against a private local object store and fresh detached trees. The first local clone attempt hit the Windows sandbox's Git helper restriction. An approved local-only retry succeeded. Applying the exact two separate patches and regenerating all 63 manifests, snapshot JSON and the request list reproduced the originals byte for byte. This rehearsal used no clean timing process.

A new diagnostic propagates retained, operator-difference and reference residuals individually through a fresh B dense LU and the matched-angle linear far-field projection. Reprojection, cancellation on subtracting the near-equal fields and closure are recorded per angle. This is a diagnostic only. The measured field decides acceptance.

## 2026-12-20 00:19 UTC

All 17 priority labels reproduced their original full targets on R. Q also matched all 17 original failure masks, with 16 of the 17 corresponding field hashes exactly equal to Phase 4. Labels are overlapping claims on seven distinct full requests.

P3 coatLarge at 17,496 unknowns gave identical Q and R solution and field hashes on each of standard, weighted and tight. Weighted R still failed 134 equilibrated VV at up to 1.07484e−12, 15 VV fields at up to 1.02263e−10 and 361 equilibrated HH at up to 3.77547e−12. Tight R missed all 361 equilibrated HH at up to 1.53291e−12. Every R equilibrated miss on these two fits had an operator term over the limit and retained term below. The baseline weighted HH retained maximum fell from 2.373e−12 to 5.051e−16 on R. With compression off the R field masks matched both fits and both channels, and the largest normalized field change was under 9.46e−15. The independent split LU for 7,942 delivered columns plus 722 reference columns took 285.73 s and 5,309.43 MiB working set. Exclude this instrumented reference cost from performance comparisons.

## 2026-12-20 00:53 UTC

Replayed all 34 reduced priority requests. Every shortest and active reproduction matched its original overlap count on both Q and R. This includes 17 labels with a confirmed accepted, support-reduced QR batch at a failed angle. On the shortest common P3 request, one 198° incidence reproduces all F020–023 with zero reconstruction attempts. Weighted VV F021 measured 1.39264e−10 with local peak and 1.02232e−10 with the full channel peak. The F032 length-32 request at 198–229° with width 31 retains two original introduced angles under both normalizations.

The ten unique priority fits have identical Q and R threshold masks. Nine have bitwise-identical X and fields. On F053 weighted, the maximum R vs Q change was 3.926e−14 of dense HH scale and 1.004e−14 in VV, despite the same draw and no correction. Added a separate repeated-seed manifest (20-repeat) with alternating order at one and four threads. Repeated observations have distinct labels. The direct comparison reducer now preserves every repeat and prefers off controls sharing the same LU.

## 2026-12-20 01:20 UTC

All 26 controls per thread budget completed. Seven standard H-matrix configurations failed. Aggregate standard control misses per arm and budget were 2,781 equilibrated and 82 complex field. The two body pairs had 722 and 713 equilibrated and tilted60 had 82 HH fields. All 13 weighted labels passed, including the controls which actually used tiles and have no weighted fitting. The fresh-lab F032 active reproduction independently regenerated 10/13/13 local HH misses and two qualifying regression angles.

The first 0.78 GiB replay probe recorded a completed tiled replay, then its harness incorrectly required an exact exception string. Native failure handling appends a mesh-specific dense memory advisory. Retained the failed probe and changed the diagnostic to permit that suffix after the intact original message. Added a second, 0.55 GiB cap to distinguish a real budget denial from exclusion by the 20% automatic margin. Both settings retained all memory checks. The 0.78 and 0.55 GiB replays passed the eight-column independent dense audits with field maxima of 2.127e−12 and 6.213e−11, respectively. With dense admitted on P2 the replay exactly matched the independent dense solve.

HH F032 at 68° and 69° sits within 2.0e−14 of the 1e−10 field threshold. The reference contribution can exceed that margin. Added a separate sensitivity diagnostic that evaluates b−Ay with split binary64 products and accurate summation, independently checks selected rows with 96-digit decimal arithmetic, and propagates the reference correction without changing the original output or acceptance masks. The nested ε200 VV field at 138° is also sensitive to the reference. Its B/Q miss count varies by one across budgets with identical delivered fields.

## 2026-12-20 01:30 UTC

Nine late failure tests completed. All six successful public replays returned only fresh results, spanning 56 audited columns and zero misses. Dense failure after admission led to tile recovery with field maximum 2.53045e−13. The two-frequency injection followed five accepted batches, then replayed all eight batches from scratch. Explicit correction rejection, cancellation and failed tile recovery returned no partial result. The last retained the original correction error as its cause. No failed factor survived into the first replay solve.

Analysed 16,606 complex fields through a second B dense assembly. At F013, F021 and F055 the operator contribution remained above the field limit after subtracting the magnitudes of retained, dense and floating closure terms for every R target miss. This also held on all 259 nested ε100 standard R VV misses, including the 17 additional angles. F032 weighted HH had 48 such definite operator crossings among 50 observed. The two marginal cases are the ones under separate reference study. At ε200 weighted B VV the retained term alone exceeded 1e−10 in 100 of 361 responses, compared with zero operator terms.

Fresh dense equation probes on eight tiled configurations, including one and four threads, produced 32 batches. Four had no stored samples because asymmetric VV used no compressed tiles. Of 28 with rows, 26 also had an unambiguous matching angular check. No mask changes. Largest sampled check difference 4.325e−17. Two asymmetric HH batches used direct solves. Larger controls remain pending.

## 2026-12-20 01:35 UTC

Completed reference probes at 30 angle and peak positions. The checked binary64 residuals agreed after rounding with the sampled 96-digit row calculations. On F032 weighted HH the Q and R estimates at 68° and 69° moved from 1.000199 and 1.000155 times the limit to 0.999423 and 0.999472. The three other additional angles stayed above. All five remain recorded full-grid failures in the official comparison. On ε200 VV 138° the one- and four-thread dense reference sensitivity estimates for B both exceed the threshold. The four-thread unadjusted result is just below. R is about 0.061 times the limit. All 17 new ε100 standard field misses survived the sensitivity check.

The original ten-frequency airfoil audits started at 01:33 UTC. Twelve fresh numerical captures per frequency precede the common four-thread B reference. The native host still uses the original BLAS, cluster, memory and accuracy settings. Clean sweeps will follow independently.

## 2026-12-20 06:27 UTC

The airfoil reference stream completed at 04:34 UTC and the clean stream began at 04:36 UTC. All 86,640 delivered airfoil columns passed the three independent limits. R maxima were 2.46636e−13 physical, 3.07065e−13 equilibrated and 4.22295e−12 field. Every R channel had identical solutions and fields to Q. All 160 historical B and Q channels reproduced their mesh, RHS, solution and field hashes. The first HH batch at 8, 9 and 10 GHz rejected 5, 25 and 17 proposals by angle respectively on B. Each failed batch retried all 256. Across both budgets and both fits this was 188 checked failures and 3,072 retry columns. Q and R accepted these batches with no correction or fallback. Total columns solved over the airfoil captures were 10,232 on B and 6,196 on each of Q and R. Reuse and subsequent suspension also affect this difference. Largest reference was 28,402 unknowns at 10 GHz. Both file-backed matrices were charged in full, admitted at 13,993.09 MiB each in sequence, released and verified. The reference peak working set reached 13,325.00 MiB.

The first complete timing block took 1 h 50 min with fresh B, Q and R sweeps. The new patch saved 4.91–5.26% of solver wall time vs B across the four settings, and cost 0.07–0.30% vs Q. Observer code and seeds were off and all 240 channel fields matched the numerical runs. These are pilot observations. The subsequent blocks reverse or permute order and the full paired comparison supersedes this first look.

## 2026-12-20 15:18 UTC

Six full timing blocks completed, with 72 independent fresh sweeps and 720 public calls. The 1,440 clean channel fields matched the audited captures. R vs B median paired solver changes at 1T standard/weighted were −5.125% and −5.195%, at 4T −4.826% and −4.972%. R was faster in all 24 B comparisons. R vs Q costs were +0.074%, +0.138%, +0.162% and +0.182% in that order. R was slower in all 24 Q comparisons. The angular stage accounts for the main change. Peak working set shifts relative to B ranged from +0.27 to +1.92 MiB in these paired medians.

All 36 four-thread processes gave a greater than 10% deviation from the median of the other five repetitions. They form two clusters of three at every setting. Early vs late standard R at 4T was 470.81 vs 415.97 solver seconds, with 860.50 vs 726.63 CPU seconds and 311.34 vs 268.55 assembly seconds. At 1T R standard was 597.33 vs 579.77 seconds. The same three-repetition comparison preserves the sign of the changes vs B and Q for every fit and budget. All 120 budget, solver, fit and frequency combinations had stable fields and workload fingerprints over the six runs. No 9.85 s CPU pause recurred. The longest interval at a flat process CPU counter was 0.437 s before the first frequency, with a read counter increase of 288,681 bytes. The powerscheme overlay was unchanged. No scheduler or clock telemetry ties the shift to a specific cause. Retained every process and the time-stratified comparison.

Resumed the full, short and active non-priority archive tests at 15:14 UTC. Added plan 21 to cover the outstanding priority fits and the three larger tiled inputs with the same six clean permutations as the other timing controls. No plan already run was changed.

## 2026-12-20 15:58 UTC

Completed all 43 distinct archived 361-angle requests representing 136 labels and 63 distinct requested fit × grid combinations. All 136 full target overlaps replicated on both Q and R. The pass masks for Q and R matched on every label and on every deduplicated requested configuration. R vs B removed 1,465 failing columns and added 61 in that selected set. R retained 18,353 misses of 45,486 columns, compared with 19,757 on B. All 63 requests passed the native gate and failed at least one independent column on every arm. This set was deliberately selected for failures.

The sole difference in a historical full failure mask was F046 at VV 295°. In the archived N88 weighted P3 run, Q reached 9.999404e−11. The new Q and R both measured 1.00003254e−10 and B measured 9.99930064e−11. The original 64 angles still reproduced. Added plan 22 with the two old validation draws, identical-seed repeats and reduced requests. Extended the diagnostic sensitivity and field projection probes around this and adjacent crossings. A second clean setup rehearsal regenerated all 71 plans and the snapshot and request inventories identically.

The independent mesh comparison also completed. On coatLarge P1, the dense fields at subdivision input 480 differed from the 960 case by 5.10e−7 VV and 1.83e−7 HH. The same-mesh weighted R differences at 480 were only 4.46e−11 and 9.61e−12. Mesh sensitivity is much larger than the algebraic error. The 960-control result is itself a discretization.

## 2026-12-20 17:09 UTC

Replayed the 136 shortest and 136 active requests, including all 34 historical added-error labels in both sets. Q and R each reproduced all 272 and gave identical target masks to each other and to the archived masks. The three request classes together use 168 different replay grids. The portable partial verifier checked 408 group claims, 478,038 candidate and control columns, 72,768 reference columns and the six band timing blocks. All checks passed. The instrumented single-thread RHS-off controls at nested εᵣ 100 and 200 retained 96 and 301 weighted equilibrated misses on both B and Q. R cleared them. Multiple failures on the coatings persisted on direct angle solves.

Added a separate all-metric comparison of direct and automatic solves. Traced the 61 new misses versus B to 51 field-only, eight equilibrated-only and two joint errors. Added calibrated compensated probes at both budgets to examine all these added angles, including the stored-equation residuals near the tolerance at N54 and N55, the HH 74° coatLarge example and HH 205° F005. The official count always uses the original independent dense LU.

## 2026-12-20 17:28 UTC

The remaining direct controls at four threads reproduced the one-thread backward counts. Forced-tile controls added 306 B and Q misses on 2,166 columns. All three R automatic solves and the R direct controls passed. The asymmetric P3 and larger P1 HH cases needed no corrections. The nested VV case corrected both basis batches on 20 triggering directions, and both direct batches on 64 triggers. The new validation payload added 16.32 to 38.09 MiB and 320 × N coefficient requests. Widths 128 and 192 changed which F032 arm had more misses. No width passed.

One intermediate reporting attempt ran while new jobs were completing. The accuracy table had advanced past the process inventory. The join rejected a missing key. Regenerating the inventory from the completed jobs restored consistency. The final reduction runs after the last child. No solve was dropped or repeated for this reporting issue.

## 2026-12-20 17:59 UTC

On F005 a historical draw excluding row 2842 reproduced 103 HH physical misses. A draw including it triggered native reassembly from tolerance 1e−12 to 1e−13. HH coefficient requests rose from 7,755,781 to 13,500,893 and maximum rank from 36 to 142. The automatic B request still had 25 equilibrated misses. Q and R passed. The first HH batch's final validation seed reflects the replacement sample. The original joint row set is visible in VV and in the first three direct HH batches at width 36.

The width-36 R automatic refit occurred on the first solve. The direct HH refit instead started at 108°. The 108 earlier HH columns were returned on the initial version. The remaining 253 used the new version. They all passed, and all 361 were closer to the expected direct control. Maximum relative distance to the corresponding control was 8.043e−15, minimum to the other 2.232e−11. B and Q direct followed the same timing. B automatic rejected 14 proposals, retried all 36 and refitted at 108°, leaving 71 equilibrated misses. This is an in-place refit, separate from a public failure replay. Added a follow-up manifest testing automatic behavior at eight widths plus an offset sequence on both budgets and all arms. Rehearsed the updated design in the separate replica. The 72 plans, snapshots and request inventory match.

The study of repeated draws caught an analysis key collision. The earlier reducer selected the F005 comparison for prev53 because of a shared prefix. The exact mesh assertion stopped that join. Used an exact name match and now verify the geometry name as well. No numerical inputs or archived runs changed. In the partial offline verifier 605,364 delivered columns, 104,380 reference columns and all 408 target requests passed consistency checks. The HTML interaction test passed on all 136 labels.

## 2026-12-20 18:10 UTC

The additional sensitivity probes and field decompositions are complete. Of 53 added field errors in the full archive union, 50 retained the B pass and R fail after a compensated reference correction. The exceptions were F032 HH 68° and 69° and F046 VV 295°. The respective R error-to-limit ratios after correction were 0.999423, 0.999472 and 0.996593. At the ten added equilibrated failures including two overlapping field failures, all ten B vectors remained below and all ten R vectors above the limit after compensated recomputation. Also confirmed the 74° primary peaks and the F005 205° physical miss. Calibration against the previous sensitivity probes yielded zero maximum reported difference at each budget. The 96-digit checks matched at the selected rows.

For weighted F046, the repeated four-thread, identical-draw VV count at 295° was above the limit in 2/4 B, 1/4 Q and 2/4 R runs. The count flips between 64 and 65, even between fresh processes on a single arm. All one-thread repeats gave 65. F053 weighted HH gave two four-thread Q field hashes and two R hashes with unchanged masks. No claim of a standalone regression at F046 is justified.

Added plan 24 for the standard nested VV case. The request of 32 angles starting at 200° delivered eight additional R field failures at the full-channel scale but no additions when judged with the smaller local peak. The follow-up trials retain the first batch and add enough angles to check sensitivity to that normalization. The separate setup now matches all 73 plan files and both input inventories.

## 2026-12-20 18:36 UTC

Followed the alternate draw through 18 F005 automatic settings, with original and offset angles, at one and four threads. B sometimes refitted after 96, 105 or 111 returned columns, while Q and R refitted at the first batch in all 18. No old-version span was accepted in combination with a changed version. Added a last check at and below twice the observed 13-column starting rank at width 32 to test the short-batch path. The design replay matches 74 plans and both input files.

The nested standard regression reproduced at both budgets. The 60-angle 200–259° control at width 32 added angle 224° under both local and full normalization. At 64 angles a second robust example appears at 223°. The 256-angle request starting at 0° retained all 17 additions and both removals versus B and Q. One- and 32-angle controls did not isolate that same change at both scales. The portable verifier now reconstructs clean complex values from their stored capture and any individual changes before checking the native digest and field error.

## 2026-12-20 18:46 UTC

All planned numerical jobs and 31 diagnostic processes finished. The short-batch follow-up reproduced two-version sweeps on R with automatic width 16 and 27 on both budgets, width 26 at four threads and the direct width-36 solve. At width 27, the original 13-basis result was followed by six additional solves that triggered a refit. The proposed second batch had zero native per-column failures yet was discarded and retried in full. The first 27 angles were retained. All six R sweeps passed independent dense checks and all 2,166 affected HH coefficient vectors were nearest the direct control for the recorded version. No accepted old-span combination appeared on a changed batch. The guard runs after the tentative matrix product.

Verified all four pins, 255 kit hashes, three solver trees and the 702 planned clean control links. Started the final six blocks of 117 single-case children at 18:46 UTC. No other solver or reduction is scheduled during these measurements.

## 2026-12-20 22:53 UTC

Completed all six blocks of 117 clean single-case children between 18:46:03 and 22:16:37 UTC. The 702 processes and 72 earlier fresh airfoil sweeps give 774 timing processes and 1,422 public solver calls. Across the full 74-plan study, 2,520 main processes completed and 14 strictly rejected the εᵣ 400 case as expected. The 1,428 numerical captures have 689,982 delivered columns and the 318 independent LU runs have 129,698 reference columns. The main logs show no backend fallback and no sheet-specific correction. Checked retained correction in 48 captures covered 74 batches, all VV.

On P1 coatLarge, weighted R versus standard B cost 4.605% more at one thread and 4.533% more at four. With QR held fixed, weighted R cost 39.66% and 36.64% less than tight R. The 1 GHz tile check cost 4.57% and 7.23% versus B. At four threads the 7,752-unknown, asymmetric P3, nested and mixed tile settings cost 5.28%, 8.82%, 10.11% and 13.20% more. The last of these already passed on B. Tight P3 coatLarge still missed 361 columns. Its 2,733 MiB retained payload exceeded the 2,574 MiB estimate. Median working set was 4,181 MiB.

Investigated all 111 timing flags. Of the 37 elapsed-time flags, 36 were tied to the four-thread band shift and one to the first standard B primary job. This first process exceeded the median of its other five repeats by about 3.45 s, including 1.86 s inside and 1.59 s outside the solver. All timings were kept. Twenty F053 four-thread processes differed from their audited fields on both channels. The 14,440 stored complex changes were below 3.93e−14 of the corresponding dense peak. Restoring and checking all 1,026,684 timed values gave zero field decision changes.

The other 54 flags concerned a parent CPU counter flat for 1.09–2.62 s on four-thread tiles. All nine worker-positive stack probes showed waits on futures in `compressed_tiles`. The two negative controls did not. All 54 order-balanced process-tree replays had active workers, using 3.53–3.97 effective cores during the longest parent-flat interval. The longest observed flat interval for a complete tree was 0.126 s. All replays reproduced their target fields. Paired increases in sampled tree working set on R against B were 26.87 MiB on the 1 GHz tile control, 28.98 MiB on asymmetric P3 and 30.47 MiB on the 7,752-unknown coating. This explains the controlled tile waits. The historical 9.85-second airfoil pause remains unexplained.

The independent offline verifier passed the numerical checks, ordered timing comparisons and separate stack and tree evidence. Started an additional full reduction against a saved hash inventory of the result files and interactive data. The original vectors, unsuccessful jobs, and previous evidence remain local.

## 2026-12-20 23:05 UTC

The full 19-step reduction from the recorded runs reproduced all 757 pre-existing result and viewer files byte for byte. All 49 snapshot identities, 408 group requests on 168 grids, 408 timing contrasts, 258 ordered triplets and 1,026,684 clean complex values passed the consistency checks. The three original numerical limits were kept. Of the 689,982 audited solution columns and 129,698 LU columns, 17,328 and 2,888 respectively belong to diagnostic εᵣ 400 requests. All 24 such captures kept the failed quality verdict. No diagnostic request entered the clean campaign.

Ran the two short reproductions in a second isolated Windows lab. Its eight processes used the same three pins and independent LU, with the recorded F005 draws and the 64-angle nested standard-fit input. All 296 saved arrays, all four compressed per-column tables and the checked identities, version transitions, counts and outcomes of 128 batch records matched. F005 again retried all 27 angles at the version change with zero failed columns on the proposal. The reduced nested VV counts were again 27, 27 and 30. Angles 223° and 224° remained added errors at both scales. These jobs check reproducibility and are separate from the timing and main accuracy totals.

Added a SHA-256 index of 69,185 private files totaling 176,352,456,544 bytes. A full independent reread matched every indexed size and digest. The two-job subset check matched all 124 files. The portable verifier accounts for the raw excitation, solution, retained residual and dense comparison files of every one of the 6,198 captured batches. All 225 local Markdown links and the viewer interactions for all 136 labels checked out. Native test logs and source pins matched again. The baseline was clean and all three comparison trees were detached. No solver changes outside the isolated candidates, publication or merge. The portable package excludes the raw data, host paths and binaries.
