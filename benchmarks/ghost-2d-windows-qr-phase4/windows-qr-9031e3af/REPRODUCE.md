# Reproducing Phase 4 on Windows

## Verify the evidence without a solver

Check the SHA-256 sidecar next to the ZIP before extracting it. Use a new folder. From the directory that contains this file run

```powershell
python -B .\scripts\verify.py
```

The offline verifier needs only Python 3.10 or later and its standard library. It checks the inventory, historical replay, pins, manifests, column coverage, complex-field hashes, ratios, misses, peaks, angular decisions, matched results and count consistency. It recomputes the three column decisions using stored residual terms and complex fields. For each continuous sweep, the [series checker](scripts/series_proof.py) reconstructs the complete field hash from all archived complex sample pairs in call order. It verifies the recorded backend, ranks, storage, joint request counts, recovery counts and actual support reductions from both polarization records. Independent recomputation of the residual vectors themselves requires running the solver again or using the private raw files.

## Native environment

The live test used 64-bit CPython 3.13.18, NumPy 2.4.6, SciPy 1.17.1, psutil 7.2.2, Git for Windows 2.50.1 and PowerShell 7.6.9. Use the 64-bit release build of Python with headers and libraries. The mapped large reference requires MSVC x64 and the Windows SDK. The actual versions, SHA-256 values, loaded BLAS libraries and native binary appear in [platform.json](results/platform.json). The Windows host and power plan are in [host.json](results/host.json). No machine-wide configuration is needed.

Use local SSD storage and sufficient free memory for the unmodified preflight. The solution matrices and sweep captures are deliberately large. Keep the raw directory separate from every checkout. Run clean timings in isolation. Do not run compilation, diagnostics or a second benchmark beside them. The parent uses a Windows file lock and launches each comparison as a fresh process. No GPU or Linux shell is involved.

The commands below run in the **same PowerShell session** from the extracted package. Assign `$Repo` to a local clone of 14cole/20261028_GRIM. Change the example work locations to new local paths. The archival replay alone requires the previous `windows-fit-1d5501c.zip`, whose SHA-256 is `1d16065a8d7c876f227628852ab201081c05778705751f42ff050f08a850db56`. Set `$Previous` to the extracted directory containing that package's `SHA256SUMS.txt`. Use a blank string to skip the archival replay.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$Repo = 'D:\repo\20261028_GRIM'
$Folder = 'D:\lab\qr-run-01'
$Previous = 'D:\lab\windows-fit-1d5501c'
$Python = 'D:\lab\venv\Scripts\python.exe'
& $Python -B -m pip install -r .\requirements.txt
& $Python -B -c "import sys; print(sys.version)"
```

If a pinned commit is absent locally, fetch just its objects first. These requests require normal read access to the repository and use its configured remote. None writes a tracking or product branch.

```powershell
foreach ($rev in @(
 '9031e3af37857db4cd78c330b57722d0f03885a4',
 '62c42d35bae5956856ecae67f4eb566c18cd4758',
 '9253e580a9db8fccbd4b1fd1bb369d9631de5c24',
 '1d5501c38f8ac1cfdad332112dba51587b389874')) {
    git -C $Repo fetch --no-tags --no-write-fetch-head --no-auto-maintenance origin $rev
}
```

### Run the preset sequence

The [PowerShell entry point](scripts/run-validation.ps1) combines setup, solves and reduction into one invocation. It requires the preinstalled environment and locally present commit objects. Start with a read-only preflight. The three forms below are alternatives. Run the preflight first, then one of the live forms. Use a fresh tag and destination for a second live study.

```powershell
& .\scripts\run-validation.ps1 -Repository $Repo -Python $Python -Destination $Folder -Previous $Previous -Tag qr-replay-01 -PlanOnly
& .\scripts\run-validation.ps1 -Repository $Repo -Python $Python -Destination $Folder -Previous $Previous -Tag qr-replay-01 -PrimaryOnly
& .\scripts\run-validation.ps1 -Repository $Repo -Python $Python -Destination $Folder -Previous $Previous -Tag qr-replay-01
```

The preflight checks commit availability and dependency versions, then reports the manifest sizes. The primary option runs the 72 baseline, mesh and switch jobs, including independent LU, and exports their comparison data. The full option adds all remaining tests, individual and continuous timings and result tables. Allow for a lengthy run with substantial local storage. A different numerical path, missing dependency or failure of a verification assertion stops the driver. Keep its partial records and inspect the first discrepancy before proceeding. To run individual steps, use the following blocks in place of the combined invocation.

### Set up and run the main controls

The setup helper verifies the distribution, copies the research harness into a new study directory and uses `git worktree add --detach` under `$HOME\.codex\worktrees\<tag>-<role>\20261028_GRIM`. It refuses existing paths. Use a new tag for a new replication. The revision of the historical evidence is read-only. No push, merge, branch switch or global configuration is performed.

```powershell
& .\scripts\new-study.ps1 -Repository $Repo -Python $Python -Destination $Folder -Previous $Previous -Tag 'qr-replay-01'
$S = Join-Path $env:QR_ROOT 'scripts'
$Plans = Join-Path $env:QR_ROOT 'plans'
$Lab = Join-Path $env:QR_RAW 'lab\scripts'
$Allocator = Join-Path $env:FIT_EVIDENCE 'benchmarks\ghost-2d-windows-reconstruction\scripts'
$Sequence = Join-Path $env:QR_RAW 'sequence_driver\scripts'
$Ladder = Join-Path $env:QR_RAW 'ladder\scripts'
$P = $env:QR_PYTHON
& "$S\host.ps1"
if ($Previous) { & $P -B "$S\history.py" }
& $P -B "$S\runner.py" "$Plans\01-control.json"
& $P -B "$S\runner.py" "$Plans\02-mesh.json"
& "$S\enable-candidate.ps1"
& $P -B "$S\runner.py" "$Plans\04-switch.json"
& $P -B "$S\identity.py"
```

These commands reproduce the primary before/after study. The evidence source is `benchmarks/ghost-2d-windows-fit-9031e3af` commit `9253e580a9db8fccbd4b1fd1bb369d9631de5c24`. The standalone patch is already in this package. The helper applies only that patch using `core.whitespace=cr-at-eol` and a reverse-apply check. `post.provenance` validates the source and the ignored test by hash. The supplied archive contains another experimental patch, which is outside this comparison.

To export only the primary current controls and candidate immediately, use `& $P -B "$S\post.py" 01-control 02-mesh 04-switch`. The full reduction later reads all plans. `post.py --partial` writes a preview below the private raw directory. Neither reduction affects the captured data.

## Replay one finding

After the study setup and candidate check above, these optional commands run just the named cases. Each case includes its comparison variants and one independent LU. The first test runs both direct solves and both QR methods on a 28 + 4 split. The second isolates the single 205° physical failure. The third is the 32-angle standard-fit field regression.

```powershell
& $P -B "$S\replay.py" smallQR4 onecoatSkewP3d205 coatHighShort246
& $P -B "$S\replay.py" --list
```

Pass the run name from [the minimized examples](tables/witnesses.md), the parent key or any captured label. The output is under `QR_RAW/replay/<key>/`. Existing matching jobs are reused. To start all processes afresh choose a new study folder and worktrees. Use `--read-only` to export only existing records. Absolute field error at an isolated incidence is normalized by that short sweep's peak. If the full parent has been run, the tool also reports the count using its 361-angle peak. For an explicit two-peak test run `& $P -B "$S\replay.py" coatSkewHighf1350 check4f1350256`. Mapped airfoil cells require the allocator build below.

## Independent audits

```powershell
& $P -B "$S\review_kit.py" --repo $Repo
& $P -B "$S\prepare_lab.py"
& $P -B "$S\edge.py"
& $P -B "$S\regression.py"
foreach ($id in '05-coats','06-width','07-orders','08-materials','09-degree','10-frequency') {
    & $P -B "$S\runner.py" "$Plans\$id.json"
}
& $P -B "$Lab\runner.py" "$Plans\11-body.json"
& $P -B "$S\forensic.py"
& $P -B "$S\prefix_probe.py"
& $P -B "$S\witnesses.py"
& $P -B "$S\counterexamples.py"
& $P -B "$S\frequency_check.py"
& $P -B "$S\active_minimum.py"
& $P -B "$S\replicate_small.py"
& $P -B "$S\short_edges.py"
& $P -B "$S\runner.py" "$Plans\31-confirm.json" "$Plans\34-field.json"
& $P -B "$S\row_proof.py"
& $P -B "$S\decimal_row.py"
& $P -B "$S\row_modes.py"
& $P -B "$S\field_balance.py"
& $P -B "$S\compensated.py"
& $P -B "$S\reference_probe.py"
& $P -B "$S\reference_delta.py"
& $P -B "$S\window_probe.py"
& $P -B "$S\confirm_windows.py"
& $P -B "$S\runner.py" "$env:QR_ROOT\subsets\first.json" "$env:QR_ROOT\subsets\windows.json" "$env:QR_ROOT\subsets\material.json" "$env:QR_ROOT\subsets\highorder.json" "$env:QR_ROOT\subsets\field.json" "$env:QR_ROOT\subsets\active.json" "$env:QR_ROOT\subsets\repeat.json" "$env:QR_ROOT\subsets\edges.json"
```

The native reference allocator was reused on this host after checking its digest and the Phase 2 allocator tests. Compile it locally from the pinned C source on another Windows installation. A new binary can have a different hash. The measurement harness checks it against its own build record. The first three storage paths are tested on an identical smaller case before high frequency work.

```powershell
& $P -B "$Allocator\build_storage.py"
& $P -B "$S\runner.py" "$Plans\00-storage.json"
& $P -B "$S\storage_validation.py"
& $P -B "$S\attempt.py" --pilot
foreach ($id in '03-foil-control','12-foil9','13-foil','14-foil1t','15-refinement') {
    & $P -B "$S\runner.py" "$Plans\$id.json"
}
& $P -B "$Lab\runner.py" "$Plans\16-transfer.json"
& $P -B "$S\tiled.py" 17-circle
& $P -B "$S\runner.py" "$Plans\18-pstress.json" "$Plans\19-contrast.json"
& $P -B "$S\large_order.py"
& $P -B "$S\runner.py" "$Plans\30-ordermain.json"
& $P -B "$S\ladder.py"
& $P -B "$S\tiled.py" 33-coarsen
& $P -B "$S\tile_tests.py"
& $P -B "$S\latency.py" --pilot
& $P -B "$S\mesh_precision.py"
& $P -B "$S\runner.py" "$env:QR_ROOT\subsets\prospective.json"
& $P -B "$S\mesh_neighbors.py"
& $P -B "$S\runner.py" "$Plans\36-neighbors.json"
& $P -B "$S\latency.py"
& $P -B "$S\latency_report.py"
& $P -B "$S\wait_windows.py"
& $P -B "$S\attempt.py" 9 8 10 1 2 3 4 5 6 7
& $P -B "$S\coarse_check.py"
& $P -B "$S\tiled.py" 39-fine
& $P -B "$S\field_balance.py" --coarse
& $P -B "$S\discarded_fields.py" --pilot
& $P -B "$S\discarded_fields.py"
& $P -B "$S\reference_probe.py" --coarse
& $P -B "$S\reference_delta.py" --coarse
& $P -B "$S\window_probe.py" --coarse
& $P -B "$S\tiled.py" coarseWindows
& $P -B "$S\runner.py" "$env:QR_ROOT\subsets\smaller.json"
& $P -B "$S\tiled.py" smallerLadder
& $P -B "$S\boundary.py"
& $P -B "$S\tiled.py" 41-boundary
& $P -B "$S\equilibrium_window.py"
& $P -B "$S\tiled.py" smallerE
& $P -B "$S\window_probe.py" --boundary
& $P -B "$S\tiled.py" boundaryWindows smallerBoundary
& $P -B "$S\physical.py"
& $P -B "$S\physical_tables.py"
```

The supplemental short cases are supplied as fixed manifests. The coarse probe list identifies an original geometry and a fit separately because two fits on the same grid can expose different directions. To regenerate those choices from this machine's full measurements, first run `post.py` with the completed non-timing block names, then `reduce_case.py` on the initial subsets and `smallest.py`. Run `additional_cases.py` for the late one- and 32-angle cases. Use `coarse_windows.py --select` before `window_probe.py --coarse` and `coarse_windows.py` after it to regenerate the projected proposals. Repeat the selection commands with `--boundary` for block 41, using the second supplied probe list and the updated all-angle tables. For comparisons across machines, keep the supplied manifests fixed even if the new results differ.

The circular suite and coarse P3 study include tiled factors that return no sampled H-matrix vector. Use `tiled.py` for both blocks. It prepares the observer under its own fingerprint and preserves the solver return values. The first two circle sizes and the first direct job in the P3 study retain the initial recorder. The package includes a record of both interrupted observations and separate tests of both metadata paths. No deliberate interruption is needed to reproduce the measurements.

The supplementary blocks 31–34 confirm unexpected failures, time a repeat, vary the P3 contour counts and test a frequency neighborhood. The row witness is specific to the physical exceedance on the four-thread `coatSkewP3` trial at 205° HH. The short sweeps keep the original public solver. The matching logic requires the same original result on a replay. If a different platform or random validation sample changes a decision, keep that run as a distinct observation and do not transfer the original residual audit to it.

The targeted `latency.py` repeats use the pinned Phase 2 `watch.py`, `native_watch.py` and `thread-state.ps1` for child stacks and .NET thread states on the measured PID. This requires Windows PowerShell and access to the current user’s own processes. The pilot is a short observation of the storage control. The full diagnostic repeats the one-thread 9 GHz compressed solve, runs the high-band four-thread replays with stage monitoring on standard automatic and discarded-trial LU, and leaves other paths unmonitored. Keep these runs out of the clean cost comparisons. The subsequent command reuses those completed traces and adds the remaining frequencies.

The supplemental `attempt.py` run launches instrumented replays with the real error checks. It requires the corresponding 4-thread captures, mapped allocator and references. It repeats independent LU wherever a checked attempt was discarded. To repack completed replays without solving, use `attempt.py --export`.

Every manifest is included verbatim. `design.py`, `campaign.py`, `more.py`, `large_order.py`, `witnesses.py`, `storage_validation.py`, `timing.py`, `disabled_timing.py`, `extension_cost.py`, `sequence.py`, `additional_sweeps.py` and `reduce_case.py --make` generate the initial plans from code or compare them with existing plans. To repeat only selected jobs, give a single plan to `runner.py` followed by `--jobs` and exact labels. A reference requires every named source to have completed. A timing needs its numerical capture and dense reference. The 361 stress depends on `main4-s-off` or `main1-s-off`. Completed records are skipped only when their job and frozen inputs still match. On a failure, keep the whole job directory and error output. Use a new run name for an independent repeat. No partially written result counts as a pass.

## Matched timing

```powershell
foreach ($id in '20-principal','21-coatings','22-heldout') {
    & $P -B "$S\runner.py" "$Plans\$id.json"
}
& $P -B "$Lab\runner.py" "$Plans\23-full.json"
foreach ($id in '24-angles','28-switches','32-issuecost','25-nine','26-high','27-low','29-nineidle') {
    & $P -B "$S\runner.py" "$Plans\$id.json"
}
& $P -B "$S\seed_sampling.py" accuracy
& $P -B "$S\late_sampling.py"
& $P -B "$S\seed_tables.py" --accuracy --late
& $P -B "$S\verify_sampling.py" --preliminary
& $P -B "$S\interaction_lists.py"
& $P -B "$S\airfoil_budget.py"
& $P -B "$S\runner.py" "$Plans\43-airbudget.json"
& $P -B "$S\runner.py" "$env:QR_ROOT\subsets\footprint.json"
& $P -B "$S\air_integrity.py"
& $P -B "$S\sample_windows.py"
& $P -B "$S\sequence.py"
& $P -B "$Sequence\runner.py" "$env:QR_ROOT\sequences\pilot.json"
& $P -B "$S\sequence_results.py" --pilot
& $P -B "$Sequence\runner.py" "$env:QR_ROOT\sequences\whole.json"
& $P -B "$S\sequence_results.py"
& $P -B "$S\series_tables.py"
& $P -B "$S\runner.py" "$Plans\37-ordercost.json"
& $P -B "$Lab\runner.py" "$Plans\38-transfercost.json"
& $P -B "$S\tiled.py" 40-finecost
& $P -B "$S\tiled.py" 42-boundarycost
& $P -B "$S\sweep_watch.py"
& $P -B "$S\repeat_flagged.py"
& $P -B "$S\runner.py" "$Plans\35-retest.json" "$Plans\46-reair.json"
& $P -B "$S\runner.py" "$Plans\45-airfits.json"
& $P -B "$S\additional_sweeps.py"
& $P -B "$Sequence\runner.py" "$env:QR_ROOT\sequences\follow.json"
& $P -B "$S\sequence_results.py" --follow
& $P -B "$S\runner.py" "$Plans\44-airtime.json"
& $P -B "$S\seed_sampling.py" cost
& $P -B "$S\seed_tables.py"
& $P -B "$S\cpu_repeat.py"
& $P -B "$Sequence\runner.py" "$env:QR_ROOT\sequences\one.json"
& $P -B "$S\sequence_results.py" --one
& $P -B "$Sequence\runner.py" "$env:QR_ROOT\sequences\recheck.json"
& $P -B "$S\sequence_results.py" --recheck
& $P -B "$S\series_tables.py"
```

### Choice of reference at 10 GHz

I preserved the original two plans at [plans/reference](plans/reference). The active 43 omits only the unsuccessful one-thread `air10t1-lu`. The active 44 points the same 32 timing arms at `air10t4-lu`. All solver settings, captured vectors and thread budgets of the timed calls are unchanged. The source identity checks in [reference_links.py](scripts/reference_links.py) and the streaming comparison in [air_integrity.py](scripts/air_integrity.py) guard the connection. The reported LU identifier is the actual one. The `identical_to` column identifies the source of each linked residual comparison. A difference in any required solution digest fails the reduction.

To require a separate native one-thread dense LU, use the step-by-step commands above and insert `& $P -B "$S\separate_ten.py"` **immediately after** `$P = $env:QR_PYTHON`, before the host inventory or any jobs. It applies only to a new private study with an empty raw directory. It restores the original plans and points the additional one-thread continuous sweeps to their own reference. Use a system with enough free commit capacity for the solver's unmodified memory checks. This is also the replication option if the one- and four-thread solutions differ on the test machine.

### If Windows declines the reference solve

The dense reference at 10 GHz uses 28,402 unknowns and two separately assembled channels. Its estimated cost can exceed live Windows commit headroom even when physical memory is available. Respect the solver's admission decision. If this happens, preserve the error, samples and process record. When sufficient memory is available, use a fresh study or preserve the incomplete private run under a different name in the same private directory, then repeat the same manifest. The controller checks completed jobs and resumes incomplete work. It never treats failed runs as solved. The initial controls were neither resampled nor remeshed on retry.

A read-only check is available with `& $P -B "$S\headroom.py"`. The [pre-launch readings](results/review/headroom.csv) compare available physical memory and free commitment in GiB with a scheduling estimate for a convenient retry window. These observations precede worker startup. They do not set the operating system limit or the solver limit. A reattempt still uses the native admission code and its own angle batch recovery. The worker can reject it.

The [unsuccessful attempts](results/review/unaccepted.csv) include observer development and the first declined memory check. `unaccepted.py` reads the original archive convention for retained failed workers (`failed-tile-*`, `declined-*` and `interactions/empty-frames` within `QR_RAW`). It never launches a solve. A fresh run need not reproduce an observer error or a transient shortage. No changes to memory settings or solver forecasts are required.

### Diagnostic and timing blocks

The two `sweep_watch.py` replays stop after the first six calls of the original fit-only third and fourth standard arms. They record simultaneous interpreter stacks, Windows thread states and process counters in fresh diagnostic processes. The observer scripts come from the verified Phase 2 worktree. The two replays are outside the cost tables.

The interaction-list observer runs in 26 separate diagnostic processes. It checks new assembly decisions against the solver's own choices and requires identical previously audited solutions and fields. To inspect only the 6 GHz memory change, use `& $P -B "$S\interaction_lists.py" --runs air6t4-s-qr air6t4-w-qr` after both captures are available. Running the full command afterwards completes the remaining cases. Its reduction depends on `post.py`.

`air_integrity.py` streams the private coefficient, excitation, residual and complex-field payloads in small blocks, compares them byte for byte across thread budgets and checks both original digests without loading the solver. This is separate from dense validation and may be run as soon as all four compressed captures at each frequency and thread count exist. The portable check verifies their links to the stored run and batch records.

Block 43 adds the remaining one-thread captures and independent single-thread reference solves for 1–8 GHz. The four one-thread 10 GHz captures use the verified four-thread dense reference. Blocks 44 and 45 complete the four fresh-process contrasts for every frequency and both budgets. They reuse the original design cells where already available. The linked 9 GHz single-thread reference is block 14. The full set contains 320 isolated pairs across 80 comparisons, with four different pairs per comparison. The six jobs in `subsets/footprint.json` take only the 0° incidence at 6 GHz to test whether the storage increase requires any angular compression. They include their own LU at both budgets.

Block 35 repeats the 11 comparisons flagged in the first Windows timing group. Block 46 repeats all eight flagged airfoil comparisons from the first 120 pairs and one additional high-band comparison where faster angular work still accompanied a higher solver time. Both blocks use fresh, independent native validation draws. Their selections reflect the observations on the first pass and are unchanged on rerun.

The `seed_sampling.py` commands replay two **recorded** validation draws in a separate private worker. The first uses the initial 63-bit draw from `coatSkewP3-w-auto`. The second uses both actual draws from `T32-coatSkewP3-wQR-r03A` if a second assembly is requested. The 24 initial and 40 follow-up delayed-rebuild jobs in `late_sampling.py` vary the batch and ordering using the observed inclusion seed. The extension follows a capacity restart at width 32. It keeps every result. The 36 jobs in `sample_windows.py` isolate the physical row and the seven-direction transition using shorter requests. They use their own dense references. The native sampler chooses the rows and the solver decides whether to rebuild. The driver never sets a row or an error. Only the diagnostic workers intercept the validation draw. Their measurements are conditional on those samples and excluded from the original timing summaries. A new unmodified run can get different draws. For the 26 numerical requests alone, use `seed_sampling.py accuracy`, `seed_tables.py --accuracy` and `verify_sampling.py --preliminary`.

The whole sequence uses one fresh process per arm, making the ten ordered per-frequency public solver calls in that process. It uses full condition estimates and strict gates. It omits CLI project export. Each actual frequency has an independent dense-audited reference. Inspect `results/series/whole/linked.csv` to see whether the instrumented sweep's solution batches match single-frequency captures. `steps.csv` records field comparisons of all timed sweeps. The short pilot is a functional check and is excluded from estimates.

The `cpu_repeat.py` measurement repeats only the four-thread omission comparison that triggered the process CPU alert in the original conditional study. It loads the same worker with a separate eight-process manifest. It preserves both sets of process counters and verifies them without pooling the results. These pairs stay out of the primary and conditional medians.

The `follow` series reuses the four-thread whole-series numerical captures. It makes four consecutive alternating pairs for the standard-to-weighted change at fixed support QR, then four pairs at fixed ordinary QR. The `one` series makes a new set of four instrumented one-thread sweeps, then repeats the 16 interleaved pairs in the original order at one thread and adds four pairs at fixed ordinary QR. The three series have 44 timing pairs in distinct processes. The first and second support fit comparisons at four threads stay separate. A fourth series, `recheck`, adds eight separate pairs to investigate the process CPU and within-frequency stage alerts in the original four-thread QR comparisons. It preserves the selected pairs' relative order and the original four-thread captures. No trial replaces an earlier observation. The [counter reduction](scripts/sweep_context.py) aligns each controller’s samples to each worker call using the Windows performance counter, then compares flagged and repeat cohorts separately.

## Reduction

```powershell
& $P -B "$S\post.py"
& $P -B "$S\verify_projection.py"
& $P -B "$S\verify_reference.py"
& $P -B "$S\verify_physics.py"
& $P -B "$S\verify_precision.py"
& $P -B "$S\verify_latency.py"
& $P -B "$S\reduce_case.py"
& $P -B "$S\window_scores.py"
& $P -B "$S\platform_data.py"
& $P -B "$S\identity.py"
& $P -B "$S\interactions.py"
& $P -B "$S\transitions.py"
& $P -B "$S\population.py"
& $P -B "$S\limits.py"
& $P -B "$S\thread_pairs.py"
& $P -B "$S\recovery.py"
& $P -B "$S\smallest.py"
& $P -B "$S\bands.py"
& $P -B "$S\foil_response.py"
& $P -B "$S\attempt_tables.py"
& $P -B "$S\paired.py"
& $P -B "$S\air_costs.py"
& $P -B "$S\verify_lists.py" --create
& $P -B "$S\list_ledger.py"
& $P -B "$S\joint.py"
& $P -B "$S\stability.py"
& $P -B "$S\cost_interaction.py"
& $P -B "$S\events.py"
& $P -B "$S\deviations.py"
& $P -B "$S\sweep_context.py"
& $P -B "$S\explorer.py"
& $P -B "$S\rollup.py"
& $P -B "$S\grid_table.py"
& $P -B "$S\boundary_table.py"
& $P -B "$S\trace_checks.py"
& $P -B "$S\verify_short.py"
& $P -B "$S\verify_equilibrium.py"
& $P -B "$S\verify_outputs.py"
& $P -B "$S\verify_sampling.py"
& $P -B "$S\conditional_cost.py"
& $P -B "$S\rebuild_paths.py"
& $P -B "$S\verify_windows.py" --create
& $P -B "$S\threshold_129.py"
```

The archived verification command is for this distribution. A new run will have new timing, seeds, raw digests and possibly different numerical outcomes. Do not copy the old checksums onto it. For a fresh review, use the exact pinned inputs, preserved gates, new run tables and the local dense references. The portable record checks can be called independently with `from verify import audit` inside the script directory. Additional machine results should be retained as separate studies.

### Independent replay of the primary commands

After reduction, run `& $P -B "$S\delivery_check.py" --run` once to repeat the primary, mesh and switch studies together with the three short cases advertised above. The [driver](scripts/delivery_check.py) uses a new study and empty raw directory under `QR_RAW/delivery-check`. It reuses the checked source worktrees and copies only input files and scripts. It removes the inherited module search path for the replay. This tests the public replay command independently of the previous worker output. The additional calls are outside all primary counts and timings.

The driver compares the decompressed numerical tables with the study being replicated, including the original independent dense LU fields, physical and equilibrated errors and every angle’s complex output. A changed table is saved separately before the identity check. Investigate a mismatch before asserting reproducibility. A different natural draw or machine can lead to a different outcome. Use `--export` to inspect completed raw records again and `--check` to verify an archive offline.
