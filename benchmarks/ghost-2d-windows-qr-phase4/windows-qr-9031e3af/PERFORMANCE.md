# Windows cost and reliability

[Decision](README.md) · [Accuracy and cost](tables/joint.md) · [Full timings](tables/timing.md) · [Breakdown](tables/stages.md) · [Order sensitivity](tables/stability.md) · [Whole sweeps](tables/series.md) · [Flagged trials](tables/deviations.md) · [Measurement method](METHOD.md#timing-and-resource-accounting)

## Main result on the original 5,832-unknown coating

For this request, **weighting accounts for most of the time difference**. Changing QR while keeping the fit fixed has a small effect on solver time. Weighted support costs more than the failing standard automatic path. Compared with the other passing compressed path, tight support, it saves about ten solver seconds at one thread and five and a half at four.

### Independent matched comparisons

Each row uses eight pairs. Times are seconds, working set and process commitment are MiB. Medians before and after refer to the individual arms. Changes are medians of the eight paired percentages. Weighted support is B in all rows and uses separate processes for the different comparisons.

| Threads | A | Solver A → B | Solver change | Process A → B | Process change | CPU A → B | Peak working set A → B | Peak commit A → B |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | Standard ordinary | 14.775 → 15.332 | +3.85% | 16.231 → 16.778 | +3.53% | 15.867 → 16.430 | 595.6 → 599.5 | 633.8 → 637.3 |
| 4 | Standard ordinary | 9.819 → 10.252 | +4.44% | 11.269 → 11.714 | +3.91% | 18.758 → 19.844 | 603.6 → 606.5 | 1,022.1 → 1,025.5 |
| 1 | Tight support | 25.560 → 15.346 | −39.77% | 27.024 → 16.805 | −37.63% | 26.586 → 16.492 | 627.6 → 599.6 | 662.9 → 637.5 |
| 4 | Tight support | 15.706 → 10.247 | −34.77% | 17.145 → 11.698 | −31.75% | 30.508 → 19.656 | 767.7 → 608.3 | 1,150.9 → 1,027.0 |

Both comparisons are consistent in direction across **all 32 pairs**. Against standard ordinary, the solver changes span +3.47% to +4.14% at one thread and +4.16% to +4.84% at four. Against tight support the ranges are −40.15% to −35.74% and −35.64% to −34.32%. The first baseline fails all 722 E checks. The second passes all three limits, as does weighted support on this mesh.

The Linux claims use ratios of arithmetic means. Recomputing that statistic on **solver** seconds gives +3.86% and −39.30% at one thread on Windows, +4.45% and −34.83% at four. The corresponding Linux figures are +8.50% and −41.63% at one thread on that host. Both directions transfer. The magnitudes differ. The host, native libraries, operating system and measurement protocols preclude interpreting the absolute times as a platform ranking. [Source comparison](PRIMARY.md#independent-reading-of-the-linux-kit)

### Hold one change fixed

| Comparison on the same mesh | Median paired solver change, 1 thread | 4 threads |
|---|---:|---:|
| Ordinary to support, standard | −0.24% | +0.02% |
| Ordinary to support, tight | −0.32% | −0.42% |
| Ordinary to support, weighted | −0.33% | −0.08% |
| Standard to weighted, support held fixed | +4.11% | +4.36% |

Each fixed-fit QR range extends above and below zero. The main benefit of the support change on this input is correcting reconstruction. Cases that actually incur full retries are a separate performance question. The full [timing](tables/timing.md), [stage](tables/stages.md) and [order sensitivity](tables/stability.md) tables include all observations and separate inactive controls.

### Which stage accounts for the difference?

The stage times below are arm medians in seconds over the same eight pairs per row. A and B share the same requested thread budget.

| Threads | A → B | Assembly | Factorization | Angular stage |
|---:|---|---:|---:|---:|
| 1 | Standard ordinary → weighted support | 10.254 → 10.815 | 1.051 → 1.058 | 1.563 → 1.552 |
| 4 | Standard ordinary → weighted support | 5.951 → 6.392 | 1.065 → 1.073 | 1.086 → 1.063 |
| 1 | Tight support → weighted support | 20.843 → 10.851 | 1.088 → 1.058 | 1.616 → 1.548 |
| 4 | Tight support → weighted support | 11.700 → 6.390 | 1.089 → 1.072 | 1.101 → 1.061 |

The dominant change is in assembly. Tight, weighted and standard requested 20,863,438, 12,041,256 and 11,491,115 shared geometry coefficients respectively. Maximum operator ranks were 118, 40 and 38. The respective retained operators used 277.5, 252.2 and 248.3 MiB. All three had maximum inverse rank 77 and 115.4 MiB of inverse storage. No logical scratch bytes were observed in these main pairs. A polling result cannot exclude short-lived scratch files.

Using a compressed basis still pays here. At the weighted fit **both** direct and support pass all gates, so they can be compared on cost. Enabling support compression reduces the angular median from 3.432 to 1.547 s at one thread and from 2.314 to 1.062 s at four threads. The paired solver savings are 11.15% and 10.62%. Under tight fitting the corresponding savings are 6.93% and 7.52%. Each of these direct comparisons uses four different pairs. This benefit accrues from solving fewer right-hand sides and verifying the reconstructed angles. It is larger than the difference between the two compressed paths on this mesh.

### Loading the inactive change

At one and four threads, loading the patch with the support experiment disabled changes median paired solver time by +0.21% and −0.43% for standard, −0.38% and −0.53% for tight, and −0.05% and −0.36% for weighted. The direct controls with the flag enabled but compression off have medians from −0.30% to +0.42%. Some individual pairs vary considerably, including a +20.56% direct run in the four-thread weighted control. Their fields match. See the [identity tests](ROBUSTNESS.md) for bitwise checks and the [flagged runs](tables/deviations.md) for the full timing observations.

## How costs transfer to other inputs

### Original and additional coatings

The five smaller original coatings have much less to gain from replacing tight fitting. The following are **paired changes in solver time** over four pairs per column. All use 1 GHz and P1. A plus means B took longer. In each comparison B is weighted support. At each budget the three comparisons have separate pairs.

| Case | Standard ordinary, 1 thread | Standard ordinary, 4 threads | Tight support, 1 thread | Tight support, 4 threads | Weighted ordinary, 1 thread | Weighted ordinary, 4 threads |
|---|---:|---:|---:|---:|---:|---:|
| `coat` | +1.93% | +0.08% | −4.08% | −4.52% | +0.50% | −0.93% |
| `coatHigh` | +2.71% | +3.59% | −2.43% | −1.04% | −0.05% | +0.14% |
| `coatIBC` | +1.17% | +1.38% | −5.53% | −3.96% | +0.04% | +0.44% |
| `coatMag` | +1.47% | +1.05% | −4.64% | −4.57% | +0.34% | −0.64% |
| `coatSkew` | +1.98% | +2.40% | −4.35% | −4.93% | −0.46% | −0.56% |

Across the three added `coatMixed`, `coatOffset` and `coatSkewHigh` inputs at four threads, changing from standard ordinary to weighted support costs 0.41%, 5.20% and 0.62% respectively. Changing from tight support saves 7.21%, 7.84% and 8.24%. All three pass with either improved fit and support at 1 GHz. At 1.35 GHz the weighted skew high-contrast case fails the field comparison. The timing observation has a limited scope.

The largest relative saving in the additional six-input block is a warning against ranking fits by speed alone. On `coatHigh` P3, tight support to weighted support cuts median solver time from 10.726 to 7.462 s and working set from 545.6 to 482.7 MiB. That is a 30.42% paired time saving and **ten more failed columns**. Neither method passes. See [P3 results](COUNTEREXAMPLES.md).

### Controls for the support test

For `bodies100mm`, `bodies600` and `magnetic` all projected excitation rows are active. At four threads, switching on support QR with the weighted fit fixed changes median paired solver time by +0.88%, −0.45% and +0.24%. Their solved fields and currents are identical within each fit. These comparisons measure running the check and normal run variation. There is no smaller QR here.

Conversely, with support QR held fixed, standard to weighted changes solver time by −3.56%, −1.39% and −1.15% on those three inputs. The median paired working set increases by 1.56%, 1.30% and 0.60%. Weighting removes 713 and 722 violations on the body pairs. Both magnetic runs pass. For `nested` and `tilted60`, which do skip rows, standard support to weighted support costs 2.06% and 0.53%. Both end with clean gates. [Numerical controls](ROBUSTNESS.md#separation-from-the-fit-on-other-operators)

### Changing the angle request

With four threads, changing QR at fixed weighted fitting costs +0.65%, −0.08%, +0.61% and +0.35% for widths 128 and 192, angle offset and strided ordering respectively. For tight fitting the changes are +0.12%, −0.18%, +0.06% and −0.38%. These small changes can accompany large differences in the number of failures.

The median working sets of the weighted support arms were 527 and 569 MiB at widths 128 and 192. The original 256-wide calls typically used about 608 MiB. This comparison across blocks is descriptive. Narrower requests change the number of bases solved, the numerical behavior of ordinary QR and the peak of the active arrays. It gives no basis for changing the production memory forecast. [Exact requests and solve counts](ROBUSTNESS.md#the-same-5832-unknowns-in-different-batches)

The largest relative airfoil working-set increase in the first four-thread blocks occurs at 6 GHz. The [interaction-list trace](STORAGE.md) reconciles the retained operator increase down to individual blocks.

### Higher orders on the original large coating

The largest time savings against tight fitting coincide with **failure of the cheaper alternative**. These four-thread measurements use four matched pairs per row. P2 has 11,664 unknowns and P3 has 17,496. Misses count distinct delivered columns over any limit in the linked independent 722-column comparison. Peak working set is in MiB. All 56 timing outputs match the audited fields.

| Order | A → B | Solver seconds | Median paired change | Process seconds | Peak working set | Misses A → B |
|---|---|---:|---:|---:|---:|---:|
| P2 | Tight → weighted, support | 40.556 → 22.635 | −44.13% | 42.02 → 24.11 | 1,731 → 1,205 | 0 → 361 |
| P2 | Standard → weighted, support | 20.838 → 22.627 | +9.09% | 22.31 → 24.09 | 1,191 → 1,205 | 722 → 361 |
| P3 | Tight → weighted, support | 115.992 → 40.882 | −64.71% | 117.47 → 42.35 | 4,124 → 1,762 | 361 → 495 |
| P3 | Standard → weighted, support | 36.940 → 40.864 | +10.49% | 38.42 → 42.35 | 1,738 → 1,762 | 722 → 495 |

At P3 the tight operator reaches rank 385 and requests 205,256,099 coefficients. Weighted reaches rank 33 and requests 53,473,260. Both fail. At P2 the corresponding counts are 192 and 71,866,347 versus 37 and 29,359,688. At fixed weighted fitting, switching from ordinary to support QR changes the paired solver medians by −1.76% and −0.29% at P2 and P3. The failures persist. These observations are a reason to keep the numerical and cost outcomes together. [Joint table](tables/joint.md)

### Larger body pair and mixed sheets

With support enabled on both sides, weighting adds 2.55% to median solver time and 4.30% to peak working set on the 8,638-unknown `bodiesLarge` pair, where all 722 standard columns fail a gate and all 722 weighted columns pass. No support rows are removed. Requested coefficients rise from 16,880,558 to 19,000,926 and maximum operator rank rises from 33 to 59.

The 4,473-unknown `bridge60` and 1,571-unknown `sheet40` cases pass both fits. Their corresponding paired solver changes are −0.03% and −1.46%. Holding weighting fixed, changing only QR gives +0.13% and −0.05%. These are small differences over four pairs at four threads. All 40 timed outputs for these three geometries match their separate numerical captures.

### What carries over to the airfoil

The ten-frequency test avoids three full retries under either fit. The [isolated frequencies](AIRFOIL.md#what-the-full-matrix-of-isolated-frequencies-shows) cover 320 separate pairs across both budgets. At one thread summing the isolated timings gives a solver change of −5.13% with standard fit and −5.36% with weighting when only QR changes. Weighting at fixed support costs +2.13%. At four threads the corresponding changes are −5.29%, −4.81% and +0.90%.

In the continuous four-thread sweeps at fixed fit, enabling support QR saves 5.13% with standard and 5.63% with weighting. Pairing weighted support against the standard ordinary baseline saves 4.35% and adds about 94 MiB to median working set. At fixed support the time difference between the two fits changes sign with the run order. Use the [airfoil analysis](AIRFOIL.md) for per-frequency differences and the [storage ledger](STORAGE.md) for the 6 GHz peak increase.

### Timings on the six nearby P3 meshes

The six grids were selected from the refinement scan, then independently rebuilt. The timing comparisons below use the standard ordinary fit as A and weighted support as B. Every row has four pairs at four threads. A fails 722 of 722 on every mesh. Passing B on one mesh gives little guidance about its neighbors. [Independent numerical results](tables/boundary.md)

| Subdivisions per side | Solver seconds A → B | Paired solver change | Working set MiB A → B | Weighted support misses |
|---:|---:|---:|---:|---:|
| 44 | 2.704 → 2.763 | +2.62% | 226.0 → 227.5 | 33 |
| 50 | 2.935 → 2.974 | +0.79% | 242.5 → 242.7 | 111 |
| 51 | 2.955 → 2.968 | +0.25% | 244.9 → 246.4 | 0 |
| 54 | 3.094 → 3.209 | +3.69% | 257.5 → 255.4 | 0 |
| 55 | 3.233 → 3.245 | +0.26% | 262.9 → 264.9 | 414 |
| 56 | 3.301 → 3.228 | −2.08% | 265.8 → 268.0 | 50 |

At 50 subdivisions, weighted support saves 9.52% against passing tight support but fails 111 directions. At 55 it saves 7.02% while increasing failures from 46 to 414. Switching only QR at fixed weighting changes solver time by −0.35% and −0.27% at those two grids, respectively.

A separate set at 56 subdivisions compares ordinary and support QR with weighting at each thread budget. The one-thread change is −0.48% with 46 → 48 misses. The four-thread change is +0.39% with 45 → 50 misses. Comparing tight and weighted at fixed support saves 7.47% and 9.20% at one and four threads. Both tight controls have 28 misses. [Reference sensitivity and new failures](COUNTEREXAMPLES.md#thread-repeats-and-reference-sensitivity-at-56)

All 208 timing processes in blocks 37, 38, 40 and 42 match their audited field fingerprints. None exceeded the prespecified timing review thresholds.

## Reading the timing evidence

Each comparison has its own A and B processes. Treat positive percentages as a cost increase for B. The primary percentage is the median of the change within each pair, `100 × (B/A − 1)`. The two medians of the individual arms give typical absolute times. Their ratio can differ from the median paired change. Ratios of arithmetic means are reported separately for the Linux comparison. All recorded comparisons include interruptions, resource variation and automatic recovery.

The solver and process clocks answer different questions. The solver interval covers the numerical call including quality and condition checks. The process interval includes Python startup, initialization, input construction and exit. Neither includes an independent dense audit. CPU seconds cover all worker threads. Peak working set describes resident memory and peak commitment describes the process's pagefile charge. The [stage table](tables/stages.md) also gives retained factor sizes and structural counts. Stage timers overlap. In particular, solving and checking angular bases are inside the reported angular stage. Measurements before and during recovery require the separate instrumented runs.

### Which effect is being measured

| Comparison | A | B | Question |
|---|---|---|---|
| `default` | Standard ordinary | Weighted support | What is the net cost of both changes on this request? |
| `cost` | Tight support | Weighted support | What does weighting save relative to the tighter fit at the same QR setting? |
| `fitQR` | Standard support | Weighted support | What does weighting itself cost under the proposed QR? |
| `sQR`, `tQR`, `wQR` | Ordinary | Support | How does QR affect the indicated fixed fit? |
| `fitOff`, `costOff` | Standard or tight direct | Weighted direct | What is the cost of fitting with compression off? |
| `fitAuto`, `costAuto` | Standard or tight ordinary | Weighted ordinary | What does fitting cost with the current QR? |
| `sRhs`, `tRhs`, `wRhs` | Direct | Ordinary for standard, support for tight or weighted | Does compression pay at fixed fit? |
| `disabled`, `sDisable`, `tDisable` | Unpatched ordinary | Patch disabled | Does loading the inactive code affect cost? |
| `activate`, `sEnable`, `tEnable` | Patch disabled | Patch enabled | What changes inside the same executable source? |
| `sNoRHS`, `tNoRHS`, `wNoRHS` | Unpatched direct | Patch enabled with compression off | Does an unreachable QR branch affect direct solves? |
| `offDisable` | Unpatched weighted direct | Patched disabled weighted direct | Is the inactive direct control reproducible? |
| `extraTight` | Standard support | Tight support | What does the tighter operator cost at fixed support QR? |

The shorthand `default` means the study’s pinned standard fit and ordinary angular method with all other experimental controls fixed. It makes no claim about a separate graphical interface or a future product configuration. For a given input the support switch can execute no reduced QR at all. Interpret those cases as negative controls. Consult [execution counters](results/runs.csv), [identities](results/identity.csv) and [angular decisions](results/batches.csv) for the actual paths.

### Study blocks

The original 1 GHz `coatLarge` comparison uses eight pairs per budget for the combined change, weighted versus tight, weighted versus standard with support held fixed, and QR changes at each fit. Other comparisons use four pairs unless explicitly indicated. Block numbers refer to [the input plans](plans).

| Blocks | Scope | Pairs in the design |
|---|---|---:|
| 20 | Primary fit matrix and QR changes, both thread budgets | 176 |
| 21 | Other five original coatings at both budgets | 160 |
| 22 | Additional coatings, including high contrast, asymmetry and higher orders | 96 |
| 23 | Three full-support and two partial-support controls | 60 |
| 24 | Width 128 or 192, offset or strided order | 32 |
| 25 | 9 GHz airfoil at one and four threads | 32 |
| 26–27 | 8 and 10 GHz, plus 1–7 GHz airfoil at four threads | 80 |
| 28–29 | Disabled and direct controls on `coatLarge` and 9 GHz airfoil | 72 |
| 32 | Skew P3 and high-contrast P2 | 40 |
| 35 | Fresh, separately reported repeats of 11 flagged comparisons in 20, 28 and 32 | 48 |
| 37–38 | Original higher-order mesh, larger bodies and mixed sheet cases | 48 |
| 40 | Coarse high-contrast P3, both budgets | 16 |
| 42 | Six P3 mesh repeats against standard ordinary, plus fixed-fit QR and fixed-QR fit checks on two of the six at four threads | 40 |
| 44–45 | Remaining one-thread airfoil frequencies and four-thread fit and QR comparisons | 208 |
| 46 | Repeats of nine airfoil comparisons after review of the original 120 pairs | 36 |
| Whole sweep | Four independent contrasts over 1–10 GHz, four threads | 16 |
| Follow-up sweep | Repeat the fit comparison on support, then compare fits on ordinary QR, four threads | 8 |
| One-thread sweep | Five independent contrasts over 1–10 GHz | 20 |
| Four-thread QR retest | Two fixed-fit QR changes after reviewing CPU and stage alerts | 8 |
| Conditional | Repeat two recorded sample draws on the skewed P3 input, [reported separately](REBUILD.md#measured-cost-of-rebuilding-after-the-sampled-violation) | 40 |
| Conditional repeat | Recheck one CPU alert under the original omission draw, four threads | 4 |

The ten-frequency test uses a fresh process per arm and keeps it alive through ten calls. Its process peak is the highest level reached anywhere in that arm. Per-frequency peaks in a continuing process are cumulative high-water marks. A fresh isolated process at the same frequency can give a different measurement. The short pilot, raw investigator replays and extra dense comparisons do not contribute to the timing medians.

## Which unusual results repeated?

[All twenty comparisons](tables/retests.md) · [Individual clock changes and flags](results/review/retests.csv) · [Timing deviations](tables/deviations.md) · [Order and influence](tables/stability.md)

The 2,288 single-frequency timing arms form 1,144 matched pairs across 273 comparison groups. Twenty-six processes crossed at least one review threshold. Five had average background activity above 25%. None had a controller sampling gap or CPU plateau of 0.5 s. The sole field change among these 2,288 arms was the independently reproduced [sampled rebuild](REBUILD.md). Its angular time rose 668% relative to its arm median. No timer, pause or changed field was discarded. [All single-frequency alerts](results/anomalies.csv) · [Controller samples](results/anomaly_samples.csv.gz)

On the primary input, `T20-main1-cost-r07B` spent 21.483 s in the process against its eight-arm median of 16.805 s, a 27.84% increase. Setup took 4.646 s against 1.411 s. Solver time was 16.792 s against 15.346 s. CPU was 16.688 s against 16.492 s. Thus, much of the wall-time increase occurred outside the numerical call. These data do not isolate the reason for the longer setup. In four new weighted arms of that comparison the longest setup was 1.496 s and the longest process time 17.136 s.

I repeated eleven coating comparisons and nine airfoil comparisons with fresh draws and processes. Each change has four new pairs, except the skew P3 weighted QR change, which has eight. The repeat block contributes 84 additional pairs. **All 168 fields reproduced the instrumented captures.** None of these processes triggered the timing alarms. Fifteen of the twenty solver medians moved in the same direction as in the original measurement. I retain and report both results separately.

| Change | Original solver | Repeat solver | What persisted |
|---|---:|---:|---|
| `coatLarge`, one thread, tight → weighted with support | −39.77% | −39.73% | The large cost reduction |
| Skew P3, ordinary → support with weighting | +0.82% | +0.39% | Small difference. The earlier sampled rebuild did not recur in these 16 arms. |
| 8 GHz, ordinary → support with standard fit | −7.97% | −10.11% | Both avoid the first HH retry with support |
| 8 GHz, standard ordinary → weighted support | −9.76% | −9.44% | Faster with the combined change |
| 10 GHz, standard ordinary → weighted support | −5.70% | −5.62% | Faster with the combined change |
| 3 GHz, standard ordinary → weighted support | +2.72% | +4.25% | Regression |
| 4 GHz, standard ordinary → weighted support | +2.45% | +3.71% | Regression |
| 7 GHz, standard ordinary → weighted support | −2.22% | +0.53% | No consistent direction |
| 9 GHz, load the patch with its switch off, standard ordinary | −3.23% | +0.53% | No reproducible saving |

The other three sign reversals are the 1 GHz standard airfoil QR comparison, the inactive switch on the primary weighted direct solve and the primary tight activation. Each of those six medians lies within 0.65% of zero. The matching fields on the inactive path are stronger evidence for reproducibility than a single timing difference.

### Check for an interaction between QR and fitting

For `coatLarge`, dividing the weighted support-to-ordinary solver ratio by the corresponding standard ratio gives a change of −0.094% at one thread and −0.092% at four threads. Computing the interaction independently with weighted-to-standard ratios on the two QR paths gives +0.302% and −0.061%. The observed interaction is small relative to the roughly 4% cost of weighting on this case. [Separate measurements and run-order checks](tables/cost-interaction.md)

### Continuous sweeps and the independent QR retest

The 104 ten-frequency timing processes add 1,040 calls. Two process observations and 36 calls crossed a review threshold, all in the first four-thread block. The 36 calls occurred in eight processes and 30 raised only the solver CPU alert. The process and call counts overlap. Together with the isolated trials this gives 64 flagged observations among 3,432 timing records. These are diagnostic counts, not independent observations of failure. All flags have same-arm comparisons with separate repeats in the [sweep review](tables/sweep-review.md) or the [single-frequency review](tables/retests.md).

* In `whole-sQR-2B` process CPU was 853.81 s, 14.62% above its original arm median. Solver wall time rose 6.29% and assembly added 20.48 s. Nine calls raised CPU alerts. Other host work averaged an estimated 2.00%. The four new processes in the same arm had a median of 719.41 CPU seconds and 409.69 solver seconds.
* In `whole-wQR-1A` the 2 and 3 GHz calls took 41.37% and 43.17% longer than their same-arm medians. Other work consumed an estimated 55.78% and 49.67% of host capacity during the sampled intervals. The 6 GHz stage alert in `whole-sQR-1A` coincided with an estimated 31.35%. The 8–10 GHz solver alerts in `whole-fitQR-1A` coincided with estimates between 5.04% and 16.32%. The estimates alone cannot explain the variations or identify a competing process.
* The `whole-fitQR-3A` timing alarm was a [single gap between controller readings](AIRFOIL.md#a-low-cpu-observation-at-6-ghz). It did not recur during either monitored replay.

The [aligned observations](results/series/context/windows.csv) contain 472,949 in-call controller readings. The interval between the first and last reading covered at least 95.8% of every timed frequency. Gaps between observations can hide changes within that span. Neither the follow-up fit measurements nor the separate [four-thread QR retest](AIRFOIL.md#four-thread-qr-retest-after-the-timing-alerts) triggered any of the process or call alarms. Support QR again reduced solver time in all eight repeated pairs. The paired medians were −4.84% under standard fitting and −5.35% under weighting. The effect survived fresh measurements with lower host activity.

## Investigating the Windows pauses

### A directly observed dense-reference wait

The strongest localization is from the **separate** four-thread 9 GHz mapped LU repeat. The counter series is for the actual solver process. The Windows observer reads that process’s thread states independently. The Python stacks are recorded inside the child. These clocks share a performance counter, with zero at entry to the numerical call.

| Measurement | Observation |
|---|---|
| Flat CPU interval | 45.638 to 55.291 s from solver entry, duration 9.653403 s |
| Cumulative worker CPU | No recorded increase across 90 counter readings. Maximum poll gap 0.111 s |
| Main thread | 62 of 62 independent samples showed `Wait/Executive`. Maximum state sample gap 0.171 s |
| Python stacks | Three snapshots, all in the file write at `residual_spool.py:61` within dense factorization. First snapshot 8.450 s into the interval |
| Memory and I/O | No net change in working set or private bytes. 789 page faults, zero read bytes and 6,732 process write bytes |
| Next observation | After 0.109 s the process write count advanced 26,226,688 bytes, exactly 64 rows × 25,612 complex numbers × 16 bytes |

The main thread was observed waiting at a synchronous residual-file write. The Python sampler has a substantial gap. Three matching stack snapshots near the end do not identify every instant in the interval. The independent state trace, static CPU and the following block-sized write strongly support a file I/O wait here. The small number of bytes inside the interval includes other process activity such as telemetry. Page faults include soft faults. Windows did not identify a specific storage device, filesystem filter, disk queue or paging operation. No system setting was changed.

The worker’s separate, resetting low-CPU counter also found a **different** 7.363 s interval beginning at 102.378 s. It measured 31.25 ms of process CPU and zero main-thread CPU growth. All five Python observations were in the residual write. All 47 Windows samples indicated `Wait/Executive`. The Python gap reached 5.229 s. This illustrates why a single source of samples would under-describe the wait.

[Event boundaries](results/latency/events.csv) · [Worker windows](tables/windows-waits.md) · [Frame index](results/latency/frames.csv.gz) · [Process counters](results/latency/counters.csv.gz) · [Windows states](results/latency/threads.csv.gz)

The original mapped 9 GHz LU audit had an earlier 4.546 s flat interval. A time match to a separate repeat cannot establish that the original waited at the same call. The 1.194 s interval on the original single-thread compressed 9 GHz run did not recur in the monitored repeat. **The historical 9.85 s pause during a different compressed-solver study has no proven attribution from these data.** The complete original-matrix file used by dense LU belongs to the validation path.

### Repeat coverage

The eight accepted repeats provide 15,110 independent counter samples, 6,085 Python stack snapshots and 10,416 Windows thread samples. The [PID/observer validation](results/latency/pid_check.csv) includes the separate rejected pilot. Here a plateau is an interval spanning at least 0.5 s with unchanged cumulative worker CPU readings. Zero signifies no such interval observed.

| Worker | Original longest, s | Repeat longest, s | Repeat plateaus | Total flat time, s |
|---|---:|---:|---:|---:|
| 1 GHz storage control | 0 | 0 | 0 | 0 |
| 9 GHz one-thread standard auto | 1.194 | 0 | 0 | 0 |
| 8, 9 and 10 GHz four-thread standard auto, each | 0 | 0 | 0 | 0 |
| 8 GHz four-thread mapped LU | 0 | 0 | 0 | 0 |
| 9 GHz four-thread mapped LU | 4.546 | 9.653 | 19 | 41.153 |
| 10 GHz four-thread mapped LU | 2.919 | 7.512 | 7 | 12.188 |

Of 26 plateaus in the repeats, 22 have simultaneous Python samples inside residual writes. Two show the mapped matrix file being resized at `mapped.py:59` and two have no Python samples. At 10 GHz the longest plateau includes 21 observations at the residual write and all 48 Windows thread records show `Wait/Executive`. The independent watchdog also produces 26 low-CPU windows, using another definition. The two sets cannot be added together.

File activity is a material cost of these large dense references. The three repeat LU workers reviewed discarded vectors, so their read and computation patterns differ from the original LU checks. The plateau totals quantify these diagnostics only. The study keeps the large references separate from the compressed-solver cost comparisons and leaves the original memory forecasts and scratch-space checks intact.
