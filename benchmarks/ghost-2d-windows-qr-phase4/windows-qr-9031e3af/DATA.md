# Evidence guide

Start with the [engineering report](README.md), [channel tables](tables/channels.md) or [per-angle comparison](ANGLE-INSPECTOR.html). The latter embeds the original four-thread public `coatLarge` data and works offline. Rebuild commands are in [REPRODUCE.md](REPRODUCE.md). [METHOD.md](METHOD.md) defines the measures and their limits. The [research log](LOG.md) retains pilot observations and unsuccessful work.

## Join keys

* `plans/*.json` defines every ordinary child job before execution. `label` in a plan becomes `run` in the result tables. The number at the start of a block is an identifier. UTC start and end times in the run table establish actual order.
* Use `run` + `pol` (VV or HH) for one channel. Within a run, `index` or `batch` is the zero-based sweep call section. `position` is the zero-based ordinal in the supplied angle list. Use `angle` for the actual degree value, especially for permuted or offset inputs.
* `case`, `freq` in GHz, `degree`, `order`, `width` and `threads` describe a workload. `key` distinguishes trials. For example `main4` identifies unmodified four-thread coatLarge. `switch4` is the matching patched job family. `variant` identifies the fit and RHS scheme. A case with a different key can be an independent repetition.
* Every captured solution links to one `lu` in `accuracy.csv`. Join that reference to `results/columns/<lu>.csv.gz` by run, channel and position. This table contains every vector's results and the returned complex field. `results/dense/<lu>.csv.gz` has the independent reference at the same channel and position. The `columns` directory contains scalar column records, not the full coefficient matrices.
* `settings` indexes `settings.json`. `input` indexes `inputs.json`. Each input describes the source, material arrays, segment counts, frequency, basis, angle order and snapshot hash. The mesh fingerprint independently covers the discretization and orientation used for the solve.
* In the timed records, `capture` and `ref` identify the matching numerical audit and LU, `pair` identifies a matched trial, `sequence` is its chronological order, and `phase` + `group` define the comparison. `side` A is the control in that contrast. B is the comparison arm. The name of a control alone does not imply numerical qualification.

## Numerical records

All paths in this section are relative to `results/`.

| File | Contents |
|---|---|
| `audit_summary.csv` | One row per captured solution, separate counts by metric, union of misses, channel peaks, actual backend and structural counters |
| `accuracy.csv` | One row per channel with peak values and locations, E decomposition at the worst column, coefficient L₂ and reference maxima |
| `sections.csv` | Counts, intervals and maxima for each physical delivery section |
| `columns/*.csv.gz` | P, E, F, independent P and E numerator/denominator pairs, retained and operator terms, coefficient error and the complex field components |
| `dense/*.csv.gz` | Dense P, E and field components by channel and position, plus channel reference peak |
| `batches.csv` | Matrix dimension, mesh, input, coefficient and retained-residual fingerprints, cumulative basis size, attempt and retry observations |
| `native/*.csv.gz` | Every checked reconstruction column, including attempts later rejected. `checked` is the maximum returned by the solver, `sampled` its exact sampled-row contribution |
| `proposals.csv.gz` | Per-proposal rank limits, returned ranks, full and active dimensions and proposal time inside the existing QR routine |
| `qr.csv.gz` | Actual LAPACK call sizes and durations, including sampled proposals that lead to a full QR |
| `calls.csv.gz` | Timed factor calls in observed batches, with width, before/after state and position relative to reconstruction checking |
| `identity.csv` | Mesh, RHS, X, residual and field equality across matching worktrees. Also flags native event differences |
| `attribution/` | Replayed decomposition into excitation representation, basis-solve transport and finite-arithmetic closure, plus lifted-basis support checks |
| `field_interactions.csv` and `field_crossings.csv.gz` | Cases with a direct control, measurements of angular increments and individual field-limit crossings |
| `groups.csv` | By block, variant and thread count. Repetitions are repeated observations, not independent geometries |
| `history/` | Old harness replay at 1d5501c and at 9031e3af, exported before applying the patch |
| `kit/` | Independent reduction of the received Linux evidence, including cross-platform comparisons. The Linux raw files remain available at the kit commit |
| `physics/` | Coated-circle series, polygon errors and square mesh convergence |
| `population.csv`, `population_keys.csv` | [Aggregate counts](tables/population.md) for all comparisons, once per distinct request, or for those with at least one active support reduction in the second arm. The key file identifies each original trial and its representative. No timing observation is removed |
| `boundary.csv`, `boundary_repeat.csv` | Repeats selected from the first P3 mesh studies. The [six-grid comparison](tables/boundary.md) includes all fits and angular paths and uses another dense reference at each budget. Batch counts in the repeat file indicate matching fingerprints out of four. No retained H residual is defined for LU |
| `witnesses.csv` | Shortest confirmed request per case, channel and gate. The active counterpart binds the angle to its own accepted QR batch. Position and start are zero-based. Width is the actual batch length. Rows and rank refer to the reduced QR input and result. Checked is the solver’s live error at that position. Measured is the independent metric from the short reference |
| `subsets/` | Shorter reproducers with local and parent peak fields. `subsets/*.json` in the package root contains their separate plans |
| `tests/` | Repository tests, exact support, synthetic version/cancellation/recovery cases, prefix prescreen and reference-storage comparisons |

The digest prefix `C-` or `F-` specifies the array layout used when hashing a complex matrix. The field SHA-256 uses contiguous complex128 values in input order, interleaving VV and HH. `hash_x` and `hash_b` summarize the ordered lists of batch digests. A blank field means unavailable or inapplicable. Numeric zeros are measurements. The `hidden_e` count identifies dense E misses that would escape a same-denominator retained E check. Physical and field results have separate acceptance limits. The sum of per-metric misses can exceed the number of failing columns.

### Trial decisions, paired changes and replay evidence

| File in `results/` | Contents |
|---|---|
| `p3_grid.csv` | Matched high-contrast and skew coatings in the coarsening study at P3. Each row includes the exact requested per-contour setting, realized unknown count, observed backend and individual status changes |
| `fit_limits.csv`, `fit_limits_summary.csv` | Failure intersections per complete weighted and tight comparison. `weighted_only` and `tight_only` identify misses unique to each fit. `minimum_one_fit` counts misses after taking the lower of two totals within a request. The grouping table includes overlapping subsets and records both passes and failures |
| `transitions.csv.gz` | Exact changes in the sets of failing angles per matched channel and per metric, including their union. The main and switch groups are joined only after their LU field hashes agree |
| `new_misses.csv` | First and worst newly failing positions by contrast, channel and metric. The same angle can already fail another gate |
| `routing.csv.gz` | Logical batch history across all full-grid numerical trials. Includes proposal widths, retained and new ranks, check and fallback paths, times and final end-to-end misses |
| `recovery.csv` | Subset with unsuccessful basis or solution trials. Angle lists use inclusive ranges in input order |
| `history/high_band.csv` and `history/high_band_angles.csv.gz` | Prior `diag-control` versus fresh HH first-batch data at 8–10 GHz. Includes field hashes, failed-angle alignment and dynamic samples |
| `attempts/replays.csv` | Fingerprints, process resources and durations for the separate high-band inspections. The small 1 GHz pilot qualifies the probe |
| `attempts/batches.csv` | Attempted states, actual ranks, support and numerator diagnostics. Fields ending in `_s` for recovery reflect the corresponding initial instrumented capture. The cost of saving rejected vectors is excluded from these fields |
| `attempts/checks.csv.gz` | Product decision and normalized pre-retry contribution vectors including coarse physical and scaled error tests, samples, residual and closure terms |
| `attempts/projection.csv`, `attempts/projected_fields.csv.gz`, `attempts/offline_audit.csv` | Offline projection of the saved first-batch rejected HH vectors. The comparison uses the complete dense HH reference peak, checksums for both solutions, a bitwise recheck against the delivered field and the independent residual audit |
| `attempts/discarded.csv.gz` | Independent all-row dense audits of the actual discarded vectors (every column of each rejected batch). The solver never projects a rejected vector for delivery. A separate offline check is described below |

### Physical error witness

The directory `row_check/` preserves the P3 HH skewed-coating row at 205° for each weighted path. `identity.csv` binds the selected angles, matrix rows, denominator and digests. The three angle-specific gzip tables contain the dense matrix row, the row determining its infinity norm, X and B. `decimal.csv` records the independent sums from those stored binary64 values. `sampled.csv` reconstructs each original sample using the historical seed and a fresh tree replay with live-index verification. `angles.csv` covers the entire 256-column HH first batch and lists all rows exceeding the physical limit. Array indices start at zero.

### Local block and field decompositions

| File under `results/` | Meaning |
|---|---|
| `thread_pairs.csv` | Matched one-thread and four-thread captures. Records equation, solution and residual identities, changes of reference, pass counts and routing. See [thread agreement](tables/threads.md) |
| `sheet_checks.csv.gz` | Calls to the existing sheet correction checker within a solve. The `incident` kind carries an azimuth. `basis` carries a basis-column index. Both are excluded from reconstructed-incident counts |
| `tests/tile_guard.csv`, `tests/tile_interruptions.csv` | Return identity tests and both interrupted measurement attempts. Incomplete output cannot enter any comparison |
| `tests/e_screen.csv`, `tests/e_terms.csv.gz`, `tests/e_trials.csv` | Fixed-denominator estimates for the 237° HH E change at 54 subdivisions. Per-row direct residual, row scale and angular defect for the selected window. Both selected windows are rerun with the public solver and independent LU |
| `tests/window_screen.csv` | Preliminary estimates for short P2/P3 windows. The estimate uses the dense response to angular representation error and the full support discrepancy. Rank and representation failures have separate states |
| `tests/window_trials.csv` | Independent short HH comparisons with a corresponding ordinary QR estimate. The confirmation requires both local and original peak tests |
| `refinement/probes.csv` | Original and compensated E for selected HH directions on the 7,752-unknown mesh, with retained and approximation terms, contributions on inactive rows and number of rows accounting for half of E |
| `refinement/<tag>.csv.gz` | Full scaling vectors, one selected dense row, incident and solution vectors, compensated dense residual and retained residual, all at the original precision |
| `roundoff/reference.csv` | Actual dense field, compensated projection, residual response and estimated reference. Hashes of matrix, RHS, functional and LU solution |
| `roundoff/fields.csv` | Delivered field, original F test, separate sensitivity estimate and signed difference on selected angles |
| `roundoff/delta.csv` | One-thread minus four-thread dense fields. Separate signed terms for assembly, solve residuals, transpose residual, projection and remaining closure. All magnitudes use the four-thread peak |
| `roundoff/delta-<case>.csv.gz` | Vectors `d = (A₄ − A₁)Y₄` and `q = l − A₁ᵀz₁`, plus both matched dense rows giving the largest `abs(z₁ᵢdᵢ)` |
| `roundoff56/*` | Same sensitivity and matrix difference records for eight HH angles on the 56-subdivision high-contrast P3 case. Identifiers include thread budgets in the source key. No estimate replaces the original LU reference |
| `roundoff/<tag>.csv.gz` | Selected physical row `a`, full RHS `b`, LU solution `y`, complex field functional `l`, dual vector `z` and compensated residual `r`. Each has real and imaginary parts |
| `row_check/by_fit.csv` | Independent exact replay of three support runs at the failed row, its error shares and sample geometry |
| `row_check/slices.csv` | Block membership statistics and normalized actions. The signed action components themselves are unnormalized |
| `row_check/blocks-*.csv.gz` | Zero-based system index, block assignment, complete retained and physical row and corresponding solution coefficients |
| `row_check/fixed_norm_probe.csv.gz` | The contribution of the physical row to a diagnostic sample check at fixed norms on the entire first batch |
| `field_trace/functionals.csv` | Peak, reference complex value, functional sensitivity and transpose solve error by selected channel and angle |
| `field_trace/operators.csv` | Delivered, projected, LU, retained and operator field contributions, closure and maximum contributing row. Every term has magnitude, real and imaginary columns |

## Solvers, resources and timing

| File under `results/` | Contents |
|---|---|
| `host.json` and `platform.json` | Hardware, OS, loaded libraries, thread implementation, source hashes and allocator build details |
| `frozen.json` | Normalized SHA-256 of the locked benchmark inputs. `lab/cases.py` identifies the expanded input adapter |
| `runs.csv` | Complete process and solver metrics. Filter `profile=plain` to measure time. `capture` includes diagnostics and dumps, `lu` includes full independent audits |
| `factors.csv` | Live per-channel backend, acceptance thresholds, tolerance, storage, requests, inverse, QR counters, sampling seed and refinement/recovery history |
| `split_channels.csv` | Per-channel split LU memory ledger, precision and stage totals |
| `mappings.csv` | Original full forecast, temporary storage and release records for every mapped channel |
| `tests/storage.csv` | Direct comparison of all three storage paths on the 1 GHz control |
| `stages.csv.gz` | All native stage clocks, in seconds. Some clocks contain others |
| `plans.csv.gz` and `forecast_observations.csv.gz` | Admission estimates and measured operator construction records, including explicit forecast-discount checks |
| `private_inventory.csv.gz` | SHA-256 catalog for the small machine-local job records. Large numerical arrays use the per-batch digests |
| `timed_fields.csv` | Per-channel errors and equality of plain returned fields against instrumented and dense runs |
| `joint.csv` | [Numerical and performance results](tables/joint.md) joined by each matched pair’s original capture, reference and settings. Exact counts field fingerprints, new and cleared count changes to the union across all limits at matched positions |
| `pairs.csv` | All paired levels, differences and signed percentages |
| `contrasts.csv` | Medians, wins, order sensitivity, range and ratios of means |
| `stability.csv` | [Order and influence](tables/stability.md) for eight measures per contrast, combining isolated and whole-series comparisons |
| `airfoil/solution_change.csv.gz` and `airfoil/channels.csv` | Same-fit ordinary → support effects on the original airfoil, including relative coefficient and complex field changes. The former uses the ordinary solution norm by angle and the latter the corresponding dense field peak |
| `events/intervals.csv` and `events/samples.csv.gz` | Passive process counters for all anomalous flat and low-CPU intervals and individual long polling gaps, with surrounding readings. These include diagnostics |
| `latency/pid_check.csv` | Child identity checks, rejected launcher pilot and aggregate resource comparison. Only accepted solver traces contribute to event analysis |
| `latency/summary.csv` | Paired prior and separate diagnostic counts, budgets, backend, identity and longest sampled interval with no change of process CPU time |
| `latency/events.csv` | Actual or replayed plateaus, sampling gaps, near-flat intervals, associated resources and stack markers. On source `prior` all stage and thread associations are **time-matched to the separate repeat**. Only source `replay` has simultaneous stacks |
| `latency/stages.csv.gz`, `frames.csv.gz` | Stack identifiers, interpreter frames and solver stages by replay. Stack indices are local to one process. Links use the run name and stack number |
| `latency/slow_windows.csv` | Independent reconstruction of worker windows with ≤31.25 ms process CPU over at least one second. Frame, state and parent sample gaps describe coverage. The adjacent-sample I/O totals include the nearest observation outside either boundary if available |
| `latency/threads.csv.gz`, `counters.csv.gz` | Read-only .NET thread states and independent CPU, process memory, I/O and page fault samples. Time zero is solver entry. CPU seconds are cumulative from process launch |
| [Unsuccessful attempts](results/review/unaccepted.csv) | Earlier diagnostics with incomplete coverage and memory refusals. Exit counters and raw log hashes are kept where available. These are separate from completed numerical trials and all matched timing arms. |
| `review/retests.csv` | [Original comparisons and fresh follow-ups](tables/retests.md) for the 20 selected groups. Links the contributing identifiers and repeats the paired calculation from measured times, CPU, working set and commitment. The two groups stay separate. |
| `review/timing.csv.gz` | Per-arm clock and memory deviations for every isolated timing, full series and frequency step. Flagged entries are listed in [the timing review](tables/deviations.md) |
| `series/whole/by_frequency.csv` and `frequency_pairs.csv` | Within-process stage times, matched cost changes at each frequency, cumulative peak working set and retry counts |
| `series/whole/` | Separate continuous 1–10 GHz runs, each containing ten successive calls. Per-frequency linking and aggregate timing live here |
| [Sweep diagnostics](results/series/latency) | Two independent replays of the first six calls in the four-thread standard support arm. Original and replay clocks are local to each run. Summary intervals count only observations within a call. Simultaneous stacks, stages and .NET thread states exist for replay only. No timed measurement is replaced by a monitored process. |
| [Budget integrity](results/airfoil/budget_integrity.csv) | Read the three arrays by angular batch. Each file was streamed and compared against the matching budget in layout and payload. The field hash covers both channels of the entire frequency and repeats on the four corresponding rows. |
| `series/follow/` | Four-thread fit comparisons at fixed support and fixed ordinary QR. The support comparison is an independent repeat. Both comparisons link to the four-thread captures. |
| `series/one/` | Full one-thread sweeps, including the additional ordinary fit comparison. The continuous numerical captures have their own batch records in `linked.csv`. |
| [Four-thread QR repeats](results/series/recheck) | Eight fresh alternating pairs at fixed fit after inspection of the original series. No pooling with the original series. |
| [Time-aligned process counters](results/series/context) | `boundaries.csv` locates each solver call inside its process. `samples.csv.gz` retains the selected controller counters for all full, clean series. `windows.csv` uses only samples within each call. `alerts.csv` compares each flagged series or step with all four in its own cohort and the corresponding independent cohort. [Interpretation](tables/sweep-review.md) |
| [Delivery check](results/replication) | `jobs.csv` gives start, preceding finish, run and field hashes and both sets of native validation seeds for a second execution of the replay command. `batches.csv` contains every repeated solution, mesh, RHS and retained residual fingerprint. `tables.csv` identifies the original and replayed uncompressed numerical CSVs by SHA-256. |
| [CPU retest](results/replay/cpu) | A separate four-pair check of the four-thread omission draw. `context.csv` contains both original and rerun observations against their own arm medians. `samples.csv.gz` gives the actual process readings for both groups. |
| [Conditional costs](tables/conditional-cost.md) | `replay/conditional_cost.csv` joins the 40 separate draw-conditioned pairs to their numerical captures. Joint and replacement assembly counts are checked against the actual factors and solver results. |
| [Cost interaction](tables/cost-interaction.md) | `cost_interaction.csv` reports the five separately measured effects and the ratios between them. `run_order.csv` separates AB and BA and compares second with first for each metric. |
| [Reference map](plans/reference/linked.json) | For four 10 GHz single-thread captures the `lu` field points to the actual four-thread LU. `identical_to` identifies the byte-identical source. The [comparison file](results/columns/air10t4-lu.csv.gz) contains both sets of 2,888 audited columns. These are two solver budgets and one reference. |
| [Pre-launch headroom](results/review/headroom.csv) | Spare physical and commit capacity measured between benchmark blocks after the one-thread dense refusal. [Reader](scripts/headroom.py) uses the baseline Windows probes. The recorded scheduling check only controls when a separate worker is considered for launch. |
| `series/pilot/` | Two-frequency harness check, excluded from timing conclusions |

When needed, `timed_differences.csv.gz` contains the measured fields for nonidentical plain runs, `anomalies.csv` the flagged process list, and `anomaly_samples.csv.gz` the full time series for those flags. The threshold for investigation is a sampling gap or flat CPU interval of at least 0.5 s, average background utilization of 25% or above, a changed output or angular path, or a level deviation exceeding both four within-arm median absolute deviations and a relative floor of 10% for total wall, solver, CPU and peaks or 25% for stage times. These are investigation triggers only. No observation is removed by them. RSS includes file-backed resident pages. Process commit is the Windows peak pagefile counter, unrelated to a Git revision. Scratch sampling is logical temporary-file size under the per-process scratch root. Reference-only matrix mappings are accounted separately.

Three labels distinguish passive events. `flat` is an entire contiguous interval of at least 0.5 seconds without a recorded change in the sum of kernel and user CPU seconds. `sample_gap` identifies an interval of at least 0.5 seconds between consecutive readings. The longest interval of at least one second with positive CPU progress of at most 31.25 ms is also recorded as `longest_low` when the longest low-CPU window advances the CPU counter. These labels may overlap. Time uses the same Windows performance counter in the launcher and child. The phase indicates overlap with a solver call. Reads are sequential, so large polling gaps or I/O events do not identify the waiting thread or establish why it paused. I/O counts measure process transfers and do not establish physical disk throughput.

For a measure X, `X_A` and `X_B` are medians within arms. `X_delta` is the median of B minus A. `X_pct` is the median of `100 × (B/A − 1)` over matched trials. `X_pct_means` instead divides the two arithmetic means, as in the supplied Linux timing comparison. `X_min` and `X_max` bracket observed pair percentages, without a confidence interpretation. The median of differences need not equal the difference of medians.

For the high-band study, [the checked trials](tables/attempts.md) and [delivered vector differences](tables/airfoil.md) provide separate views. `attempts/peaks.csv` records per-batch peaks plus all contributions at the worst checked column. `attempts/decisions.csv` compares native and fresh dense decisions on discarded trials. `attempts/worst_coefficients.csv` joins the angle of the maximum relative coefficient error with the representation and transport terms only when that reconstruction was actually delivered.

## Recorded validation draws and assembly decisions

The diagnostic replay has a separate [results folder](results/replay). The captured solver and reference outputs have the same schema as the main results. `plans/replay/observed.json` holds the two initial draws at both budgets. `plans/replay/late.json` and `plans/replay/more.json` vary width and order and use the inclusion draw. `plans/replay/conditional.json` contains a separate timing experiment. None of these controls are pooled with fresh random draws.

| Record | How to interpret it |
|---|---|
| [Seed sources](results/replay/sources.csv) | Links the replay to the two originating runs. A blank coefficient match means the natural timing process did not save coefficients. Compare the full field digests instead. |
| [Digests](results/replay/digests.csv) | Actual 63-bit seed sequence, diagnostic code hash and checksum of the private event record. Parse seeds as integers. A spreadsheet number or a JavaScript Number can silently round them. |
| [Draws](results/replay/draws.csv) | All 64 original-system row numbers used at each assembly. Join on `run` and zero-based `event`. |
| [Assembly events](results/replay/assemblies.csv) | One entry per shared or single operator construction. The measured seconds include the observer. `targets` identifies the assembled operators. Slot zero is VV and slot one is HH in this fixture. Coefficients are counted once for a joint assembly. |
| [Exact-row checks](results/replay/traces.csv) | The check role, actual sampled error, physical and dimensionless components, responsible system row, zero-based `local` column, width, active operator tolerance, prior version, retained vectors and stack function names. Local indices of basis and probe solves have no azimuth. `would_rebuild` compares the inverse check with the limit active on that call. The separate factor and assembly events confirm whether rebuilding occurred. |
| [Batch versions](results/replay/version_path.csv) | Operator tolerances before and after each batch, the responsible solve and row, retained count at the change, whole retries and the direct-control match when available. A direct solve and an accepted compressed solve can both pass with different coefficient digests. |
| [Released results](results/replay/released.csv) | Phase within a channel, actual assembly event at release and checksums linked by run, polarization and batch start to the versions table. Includes the original and replacement sample identifiers, P, E and F peaks and miss counts and the retained and operator terms on E failures. Unchanged means no rebuild during that channel. |
| [Short recorded draws](results/replay/windows/outcome.csv) | Dense checks on one- and many-direction requests under the same recorded draws. The two field counts use the short-request and full-grid LU peaks, respectively. |
| [Conditional timing](results/replay/contrasts.csv) | `ordinary`, `support` and `direct` compare omission with inclusion at fixed angular settings. `hitQR` and `missQR` compare ordinary with support at fixed draws. These specialized runs include the cost of the native rebuild when triggered. The intercepted draw itself is deterministic. |

The [interaction-list records](results/interaction_lists) isolate far-operator storage. `waves.csv.gz` contains one polarization of one row cluster per record, including its actual row extent, column digest, pilot flag, rank guess, measured calibration rank, route, shape and retained bytes. Read shared coefficient and query counts once per list. A blank calibration rank means direct evaluation. A stored rank of zero denotes an exact dense row block when `dense` is true. `direct_cap` means the size cap excluded local SVD after direct evaluation. `direct_exact` retained an eligible exact list. `cross_exact` retained exact entries after cross approximation gave no storage advantage.

[Level summaries](results/interaction_lists/levels.csv) recompute pilot selection and the subsequent rank guesses. [Storage](results/interaction_lists/storage.csv) separates truly near blocks, dense far lists, factored far lists and other operator allocations. The solver's reported `near_bytes` combines the first two. [Changes](results/interaction_lists/changes.csv) joins lists by target identity, row extent and ordered source IDs before grouping by routing change.

The [isolated airfoil summaries](results/airfoil/isolated.csv) use four paired observations per fit or QR change per frequency at each thread count. `individual_sums.csv` preserves one sum per repetition index over the ten frequencies with the maximum of the ten single-process peaks. `aggregates.csv` takes medians over those four sums. The [whole sweep](results/series/whole) measures separate ten-call processes at four threads. The same convention applies to [one thread](results/series/one) and the [four-thread follow-up](results/series/follow).

## What stays local

The research controller uses `QR_RAW/<run>/` for native job settings, raw metadata, process samples, worker summaries, full fields and detailed arrays. A capture writes `<index>-b.npy`, `<index>-x.npy` and `<index>-r.npy`. The reference job writes `lu-<index>.npz` and `comparison-<run>-<index>.npz`. Numerical arrays are NumPy files with no pickled objects. The evidence package excludes machine-specific paths, credentials, executables, scratch files and large generated solution arrays. Recreate these arrays with the scripts or request the existing records from the owner.
