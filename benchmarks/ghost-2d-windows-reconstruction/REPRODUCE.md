# Reproducing the Phase 2 evidence

[Engineering report](README.md) · [Methods](METHODS.md) · [Experiment log](LOG.md) · [Data dictionary](DATA.md)

## Inspect without a solver installation

From the root of the evidence branch, Python 3.11+ and the standard library suffice to verify the compact records. This does not rerun simulations or reconstruct phase from summary statistics.

```sh
python -B benchmarks/ghost-2d-windows-reconstruction/scripts/review.py
```

The default command checks the LF-normalized [file inventory](SHA256SUMS.txt) and the internal consistency of the observations, including recorded failures. It prints matched results for both bands and lists the numerical exceptions separately. Use `--show-blocks` to include the individual timing blocks. Add `--require-dense-pass` to make any miss against the dense reference produce a nonzero exit status. That stricter command is expected to fail on this evidence.

### Follow a result back to code

1. Start with [the offline verifier](scripts/review.py) and [paired estimates](scripts/aggregate.py). For a specific case find the pair in [the run manifest](manifest.json), then join each process label with the matching case in [the frequency records](results/frequencies.csv). A process can contain several frequencies.
2. [The replay driver](scripts/replay.py) passes each manifest entry to [the parent](scripts/measure.py). [Shared checks](scripts/common.py) verify Git state, geometry, interpreter, solver library and thread settings. [The child](scripts/worker.py) selects the product path or the isolated experiment. [The solver tests](scripts/verify.py) run in processes of their own.
3. To locate per-column outcomes, follow [batch accounting](scripts/batches.py), [the diagnostic decomposition](scripts/breakdown.py) and [the HH disposition join](scripts/angle_report.py). Use the run, case, polarization, batch start and angle together. Coefficient comparisons refer to the named capture and independent dense reference.
4. To locate pause evidence, follow [the sampler](scripts/telemetry.py), [the B2 extraction](scripts/historic.py), [stage matching](scripts/alignment.py) and the read-only Windows queries for [the original event](scripts/event-review.ps1) and [subsequent events](scripts/event-window.ps1). A low-CPU window and an exactly flat window can overlap.
5. [Collection](scripts/collect.py) produces the portable tables. [Environment extraction](scripts/environment.py) uses the selected [host fields](scripts/host.ps1). [Test indexing](scripts/test_ids.py) checks every suite's identifiers. The four SVGs are drawn locally from the [HH diagnostic](scripts/figure.py), [paired timings](scripts/paired_plot.py), [dense margins](scripts/margins.py) and [B2 timeline](scripts/timeline.py).

## Prepare native Windows x64

Use a full Git clone of 14cole/20261028_GRIM containing the evidence branch. Run PowerShell 7.3+ in its root. Use a new, short, writable path outside all checkouts for raw output. The following example creates a unique directory. For a long campaign choose persistent storage with space for private dense-audit vectors and temporary LU files. The solver's existing admission checks decide whether a problem fits. Never bypass a RAM or scratch refusal.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$repo = git rev-parse --show-toplevel
$paper = Join-Path $repo 'benchmarks/ghost-2d-windows-reconstruction'
$scripts = Join-Path $paper 'scripts'
$plan = Join-Path $paper 'manifest.json'
$main = '1e208f417a5cfd4f0b3f2d295d0ca1ebbe81eee5'
$head = 'cbc136f06309194a1c2d9ae699460232b82f7b63'
$work = Join-Path $env:TEMP ("ghost2-" + [guid]::NewGuid().ToString('N').Substring(0,8))
$env:PHASE2_CONTROL = Join-Path $work 'stock'
$env:PHASE2_EXPERIMENT = Join-Path $work 'experiment'
$env:PHASE2_OUT = Join-Path $work 'raw'
$tables = Join-Path $work 'tables'
New-Item -ItemType Directory -Path $env:PHASE2_OUT,$tables | Out-Null

# Omit the fetch if the pinned objects are already present.
git -C $repo fetch --no-tags origin $main $head
if ((git -C $repo show -s --format=%P $head) -ne $main) { throw 'Unexpected parent' }
git -C $repo worktree add --detach $env:PHASE2_CONTROL $head
git -C $repo worktree add --detach $env:PHASE2_EXPERIMENT $head

uv venv (Join-Path $work 'venv') --managed-python --python 3.13.18
$py = Join-Path $work 'venv/Scripts/python.exe'
uv pip install --python $py numpy==2.4.6 scipy==1.17.1 psutil==7.2.2
& (Join-Path $scripts 'host.ps1')
```

An existing native CPython 3.13 x64 environment with the same package pins can also be used. The worker verifies the checkout and loaded native DLL, checks its manifest and symbols, inspects the numerical thread pools and asserts the stock setup. Keep Python assertions enabled. The two pinned copies of `airfoil.geo` contain CRLF in the Git objects and in the tested checkout. Their byte hash is checked without newline conversion. If this check fails, compare `git ls-files --eol` and the checkout hash to [the environment record](results/environment.json) before running. The script inventory uses LF-normalized hashes so that Windows and Linux reviewers can verify the evidence. The Windows host script reads CPU, RAM, build and power scheme. Worktree isolation keeps both the experiments and the reference away from product branches.

## Short discriminating test

Each invocation below starts a new child. The output names must be new. For 9 GHz compare the two HH batches in the private `batches.json` and `diagnosis-*.json` files. The first batch always starts at column 0. The second starts at 256. Without an accepted first reconstruction, the automatic policy can suspend subsequent compression. The diagnostic instrumentation deliberately incurs extra work.

```powershell
& $py -B "$scripts/measure.py" quick-stock stock 9 diagnose
& $py -B "$scripts/measure.py" quick-refine refine 9 diagnose
& $py -B "$scripts/measure.py" quick-compact compact 9 diagnose
```

## Reproduce the campaign

**Budget for a full replay.** The 821 measured solver jobs used 16.22 hours of summed process wall time here, excluding test suites, manual investigation, failed attempts and gaps between processes. The private output from those jobs and the two monitor controls totaled 55.83 GiB, of which 54.65 GiB came from captures. The last 10 GHz LU also needed **two temporary files of 12,906,777,664 bytes each** at the same time, about 24.04 GiB together. These hold the writable matrix and the original residual data for one polarization. Provide additional free space for the environment, worktrees, logs, operating system and solver reserves. The largest reference working set observed was 13,458.83 MiB. This is separate from the timed compressed solver peak. These figures describe this run and do not replace live capacity checks. [Storage accounting](results/mapped.csv) · [Memory plans](results/plans.csv)

Use [manifest.json](manifest.json) to preserve pair membership, process order, geometry definitions and profiles. Jobs are arrays of label, mode, workload and profile. Do not run a second job in parallel. A byte lock on the private output folder serializes the suite. Use a new output folder when changing code, configuration or host. A completed matching job is skipped on resume. Incomplete directories are preserved. Move one aside only after inspecting it if you need to repeat it with the same label.

The file-backed dense reference profiles (`audit-mapped-` and `audit-calibration-`) alone need a local x64 Microsoft C++ toolchain. This study used Visual Studio 2022, MSVC 14.44.35207 and the CPython 3.13 headers and import library. [Build and test](scripts/build_storage.py) uses vswhere and vcvars64 in a compiler child. It places the extension and build log under the private output folder. Skip the build for the short tests or for timing-only runs. Do not share a built module across environments. Each mapped job checks its local build digest against the source and binary.

```powershell
& $py -B "$scripts/build_storage.py"
& $py -B "$scripts/replay.py" $plan
& $py -B "$scripts/measure.py" batch "$paper/lock-controls.json"
& $py -B "$scripts/lock_control.py" $tables
& $py -B "$scripts/measure.py" batch "$paper/metric-checks.json"
& $py -B "$scripts/norm_check.py" $tables
& $py -B "$scripts/test_ids.py" $tables --fixtures
& $py -B "$scripts/verify.py" injection stock refine compact balance orthogonal probe twice-refine
& $py -B "$scripts/test_ids.py" $tables
& $py -B "$scripts/collect.py" $plan $tables
& $py -B "$scripts/aggregate.py" $tables
& $py -B "$scripts/paired_plot.py" $tables
& $py -B "$scripts/blocking.py" $tables
& $py -B "$scripts/breakdown.py" $plan $tables
& $py -B "$scripts/peak.py" $plan $tables
& $py -B "$scripts/alignment.py" $plan $tables "$paper/results/historic-b2.csv"
Copy-Item -LiteralPath "$env:PHASE2_OUT/storage/build.json" -Destination "$tables/build.json"
Copy-Item -LiteralPath "$env:PHASE2_OUT/tests.json" -Destination "$tables/tests.json"
& $py -B "$scripts/environment.py" $tables
& $py -B "$scripts/figure.py" $tables --prepare
& $py -B "$scripts/margins.py" $tables
& $py -B "$scripts/timeline.py" "$paper/results" $tables
```

The offline reviewer checks the **published** observations, including the precise failure counts on this host. On a new host, inspect the regenerated tables in `$tables`. Timings, sampled rows and exact ranks can vary. `alignment.py` uses the earlier Windows B2 markers to locate comparable progress in stock runs. It requires all full and high-band primary controls. The earlier event correlation belongs to the original machine.

For a subset, `replay.py` accepts `--profile diagnose`, `--profile memory`, `--group sweep` or `--jobs` followed by labels. Group `repeat` contains the later two nonzero-row sweep pairs. High-band pairs are split across `band` and `repband`. The nine primary geometry comparisons are in `other`. Supplementary groups use the workload name, including `curved9`, `air9w128` and `air9w192`. Screening and sensitivity pairs are in `triage` and `options`. The later full sweeps use `secondary` for the two additional methods and `validation` for independent confirmation of the first two. The bounded second-correction comparisons use `second-sweep`, `second-band` and the individual geometry names. The `width-repeat` block retains the 128-column mesh and repeats the three methods with a delayed launch in their earlier pairs. It is separate from the first estimates. The independent high-band single-column screen uses `probe-band`. `rescreen` is a separate AB/BA check of all three screening methods after an assembly-time shift. [perf-state.ps1](scripts/perf-state.ps1) reads CPU performance and processor queue counters for supplementary context. Such samples are instantaneous. For example, the following two commands run the 9 GHz dense check after the necessary captures.

```powershell
& $py -B "$scripts/replay.py" $plan --jobs capture-air9-stock capture-air9-refine capture-air9-compact capture-air9-balance
& $py -B "$scripts/replay.py" $plan --jobs audit-mapped-air9
```

For a targeted test of the failed recheck on the cambered foil, use the following labels. They run the original control, one correction, support-restricted QR and the bounded second correction. Diagnostic products add overhead. Use the reversed pairs to compare times.

```powershell
& $py -B "$scripts/replay.py" $plan --jobs diag-curved9-stock diag-curved9-refine diag-curved9-compact diag-curved9-twice-refine
& $py -B "$scripts/replay.py" $plan --group curved9
```

Each audit profile lists the capture modes required for that comparison. A `+` before a mode in a profile denotes an independent recheck of an existing capture using this fresh dense LU. These jobs also report HH residuals and field discrepancies for each azimuth. The seven `audit-rows-` runs reuse only a previously captured direct solution and independently assemble and solve each dense reference. Their `audit-+direct` profile enables [the residual concentration diagnostic](scripts/row_profile.py). Use `collect.py ... --partial` for exploratory readback of a subset, with a new table directory to avoid retaining old files. The full campaign uses the strict path. The stock driver writes full GRIM archives. Additional geometries use the solver API and retain the raw complex arrays in the private directory. A capture writes per-channel complex solutions and RHS to allow a single same-mesh dense factorization to audit multiple variants. All captures, dense validation, projection checks, positive controls, tests, memory tracing and decomposition runs are outside timed pairs. The `direct` mode calls the original angular solver with compression off while retaining compressed operators. `memory` records additional boundaries around the relative-residual function. `memory-norm` also profiles the original NumPy norm calls inside that function. `--profile memory` includes both. The first column in `runs.csv` joins the manifest to results.

The last 21 entries in the main manifest add six earlier screen and sensitivity modes to the 8–10 GHz all-row checks. The three `audit-mapped-coverage-` jobs each depend on the preceding six captures of that frequency. They use the same owned storage and continue to observe Windows thread scheduling. They are outside timed blocks. The four lock controls originally ran between the first 612 and subsequent main entries. The seven fixed-vector checks ran after entry 791 and before this last extension. Replaying the separate controls after the main manifest preserves their dependencies.

For the six high-band and partition cases, `capture-…-twice-refine` also needs the other six captures. [hh_metric.py](scripts/hh_metric.py) records denominators and row selections on the final HH columns. The matching dense job applies the sample measure across all rows. The main manifest already lists these jobs in dependency order.

The [seven metric comparisons](metric-checks.json) depend on all eight captures of each listed geometry and its `audit-rows-` reference. The latter writes a temporary complex residual per polarization. The metric run launches a new direct-compressed process, checks that the fixed vectors, excitations, retained residuals and final fields are numerically identical, and computes both maxima and row-subset measurements on the original dense residual. Replaying these draws does not change any solver decision. A platform on which the direct results differ requires a new matched diagnostic. The script refuses to compare unlike vectors.

Five [trial recorder tests](scripts/test_trials.py) exercise differing reference partitions, full-retry disposition, changed RHS, stale operator detection and separation of an internal sheet recheck from angular correction. Five [sample-metric tests](scripts/test_metrics.py) check draws on a nonidentity permutation, mismatched indices, changed vectors, operator changes and different dense batch boundaries. These run together with `--fixtures`. The final native test suite includes an additional recovery mode and additional fault injections. The initial suite and its IDs are historical snapshots supplied for comparison. Reproduce the final suite with the commands above. The two-step capture also retains failed columns temporarily for independent dense products. The records that can be shared are in [the trial table](results/trial_errors.csv).

The raw measurement module digests appear in [harness.json](results/harness.json). Initial diagnostic probes preceded the consolidated replay scripts. They were followed by independent confirmation runs with the integrated instrumentation. The paired checks require identical measurement digests within each timed pair. Audit the published source with the LF-normalized manifest. The raw harness digests can also reflect line endings and the early additions to the recorder.

The native CPU model, BLAS dispatch, natural validation seeds, memory pressure and Windows background load can affect replication. No benchmark result is injected into the numerical code. Recompute all gates and compare magnitudes and failure mechanisms before drawing conclusions about other machines. Keep diagnostic files, absolute paths, process IDs and large fields out of Git.

## Investigate a wait

Each positive control deliberately sleeps for 4.5 seconds. `wait-monitor` tests the original triggered snapshot. `wait-ready` also starts [a continuous state sampler](scripts/thread-state.ps1) before the delay. The latter needs Windows PowerShell and permission to inspect the job's own process. The raw scheduling trace stays in the private run folder. Check the private stage trace and Windows wait-state snapshots. They should show a sleeping main thread. Each real run retains the same counters. Use `--profile monitor` to run both sleeping controls alone. The event query below is optional, read-only and limited to VSS initiation, Volsnap 25 and NTFS shadow-volume dismounts. It does not initiate a snapshot or change logging policy.

```powershell
& "$scripts/event-window.ps1" -From $startTime -Until $endTime |
    Set-Content -LiteralPath "$tables/phase2-events.csv" -Encoding utf8NoBOM
# Match only this host's own filtered timestamps to its own measurements.
if (Test-Path -LiteralPath "$tables/phase2-events.csv") {
    & $py -B "$scripts/event_match.py" $tables $tables
}

# Optional comparison on the original Windows host only.
& "$scripts/event-review.ps1" -TraceDirectory $originalB2Folder -Until $endTime
```

The [four extra delay controls](lock-controls.json) are intentionally separate from the main manifest and all natural events. They require the 8 GHz control and use only the solver process and its observers. The commands in the campaign block reproduce them. Check `delay.json` in each private folder for the actual trigger. The [script](scripts/lock_control.py) requires a live cross-approximation memory probe on an assembly worker after the chosen CPU progress marker. If none occurs on a different CPU or configuration, do not manufacture a trigger time. Compare the independently timed natural runs separately.

To instrument successful and failed native opens in separate fresh solver processes use `--profile admission`. The wrappers time the actual operations and rethrow any exception to the original code. No diagnostic changes or excludes a memory bound. `blocking.py` depends on the exact PR revision and its line numbers. It counts construction sites even if the 0.65 s slow-progress trigger did not fire.

Supply the local interval as two DateTimeOffset values. The second script needs the original B2 directory on its original volume and the retained historical events. It checks a small set of storage and scheduling channels and reports only event IDs, aggregate counts and whether the timeout was on that volume. Event log access and retention depend on the host. The historical defaults describe the four earlier sweeps **on the original host only**. If the original private Phase 1 B2 directory is available, `historic.py <B2-folder> <output.csv>` extracts the pause, using the process end stamp and measured duration to align counters. [The historical slice](results/historic-b2.csv) and [sanitized event times](results/historic-events.csv) let reviewers verify this correlation without those logs. They cannot recover the missing historical thread stacks.
