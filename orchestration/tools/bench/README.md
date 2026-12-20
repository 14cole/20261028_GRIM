# Resumable Windows benchmarks

[Dashboard](../../../README.md) · [Protocol](../../PROTOCOL.md) · [Scorecard](../../validation/SCORECARD.md) · [Native assignment](../../assignments/G2D-0006-v001.json)

Run one local command to work through a fixed comparison, stop between jobs and resume without repeating committed work. The first adapter compares [main 9031e3af](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) with [PR 79 at 8c343ea7](https://github.com/14cole/20261028_GRIM/commit/8c343ea738e8a641ecd64e946611808c2e3b58e6). Each side uses its own solver from a fresh private export. The catalog, source pins, tree IDs, thresholds and worker are part of the reviewed code. A queue item cannot select a script or supply arguments.

**Do not interrupt an existing experiment.** First finish Windows enrollment G2D-0002 and coverage inventory G2D-0005. Only the Windows owner can start G2D-0006 at a safe idle checkpoint. Select missing cases after comparing existing results. Do not duplicate a campaign in another directory. No enrollment, GitHub writes, push notifications, service installation, scheduled wake-up or remote execution happens here.

## Local preparation

Use a quiet x64 Windows desktop with a normal local working volume and enough free temporary space. Avoid network and sync folders. Keep the system awake during a measurement. Use the existing trusted Python environment. Tested dependency target is Python 3.13 with NumPy 2.4.6, SciPy 1.17.1 and psutil 7.2.2. Git with the `--no-lazy-fetch` option and local copies of the pinned objects are required. No environment changes are performed. If prerequisites are missing, report the gap first.

Keep a trusted, reviewed LF copy of the tools separate from the changing board data. Review all Python files including the parent board.py. Use a fresh read-only mirror of the board for task checks. Substitute actual local paths and a verified tools revision. PowerShell examples start in an empty work folder outside all repositories.

```powershell
$url = 'https://github.com/14cole/20261028_GRIM.git'
git -c core.autocrlf=false clone --single-branch --branch ghost-2d/orchestration $url board
git -C board config core.autocrlf false
git -C board rev-parse HEAD
git -C board worktree add --detach ../trusted-tools REVIEWED_TOOLS_SHA
$tools = 'trusted-tools/orchestration/tools'
$bench = "$tools/bench/run.py"
python -I -B "$tools/board.py" check --root board
python -I -B "$tools/board.py" status --root board
git ls-remote $url refs/heads/ghost-2d/orchestration refs/heads/main refs/pull/79/head
```

Compare all three refs to the planned pins. Stop on drift. Use existing offline Git objects where possible. To populate an independent local store from scratch, fetch only the reviewed commits. Use one repository holding both, or supply separate repositories with `--repo` and `--candidate-repo`. Inspect the pinned sources and native manifests before executing them. Use trusted Git configuration. The harness reads raw objects with replacements disabled. It never checks out or updates a product branch. Avoid partial clones that would need to fetch missing blobs.

```powershell
git init --bare sources.git
git -C sources.git fetch --depth=1 --no-tags $url 9031e3af37857db4cd78c330b57722d0f03885a4 8c343ea738e8a641ecd64e946611808c2e3b58e6
python -I -B "$tools/bench/test_bench.py"
python -I -B "$tools/bench/test_exchange.py"
```

## Rehearsal

Optional only at a quiet checkpoint. Small fixed cases are marked rehearsal and cannot become desktop evidence. The integration test uses a disposable directory and intentionally interrupts a child. For a persistent practice directory use the second command, then repeat it without `--limit 1`.

```powershell
python -I -B "$tools/bench/test_bench.py" --integration --repo sources.git --pairs 2
python -I -B $bench run --rehearsal --repo sources.git --out practice --cases smoke spawn compressed --pairs 2 --limit 1
```

## Native study

Only after compatibility and coverage review, record the running event via the [board protocol](../../PROTOCOL.md) in the Windows role. Refresh the dedicated board checkout and copy its latest G2D-0006 token. Sample one workload before launching long comparisons. Recheck the process exit code after each command.

```powershell
$token = 'CURRENT_RUNNING_TOKEN'
$study = @('run','--board','board','--expect',$token,'--repo','sources.git','--out','study-01','--cases','control','trap-tail','--pairs','3','--threads','auto')
python -I -B $bench @study --limit 1
Get-Content study-01/status.json | ConvertFrom-Json
python -I -B $bench @study
python -I -B $bench verify --out study-01
```

- Use one campaign directory per configuration. Cases are executed in the listed order. The original schedules are `pair`, `trap`, `blob`, `foil` and adaptive `control`. The four shorter schedules add `-tail` to the first four names. `pair32` isolates the 32 GHz rotated pair. See [catalog](catalog.py) and [original measurements](https://github.com/14cole/20261028_GRIM/blob/3db3a91064e6b43c9718f8504f25b54b462a2c75/benchmarks/ghost-2d-recovery-scheduling-9031e3af/WINDOWS.md). Use `--workers 1` or `--workers 2` for explicit overrides and `--threads 1`, `2`, `4` or `auto` for the requested CPU limit. Effective grants can be smaller.
- Use `--budget` in GiB only for an intentional, separately identified sensitivity run. The independently admitted dense reference uses 6 GiB for regular workloads. A 1 GiB free RAM and Windows commit reserve above the arm's budget is required before launch. Below 512 MiB free during sampling, on private commit over budget, or at timeout, the worker is stopped. Default timeout is 3,600 seconds per process. Short spikes can be missed. These guards do not reserve memory or replace solver admission.
- Native comparisons need 3–10 pairs. Original solver settings are automatic with strict quality and condition checks on, double precision, 361 angles, mirror LU off, no inherited GHOST overrides. Do not infer a change in dispatch from the fixture name. Check plans, grants, deferred frequencies and actual timings. The 36 GHz expected refusal, large mixed-backend coverage, power settings, independent physics and other gaps in G2D-0006 need separate evidence. No automatic task completion is implied.

## Stop, recover and verify

- Read `status.json` during a run. `--limit N` ends after N **new** checkpoints. Creating an empty file named `STOP` in the campaign directory requests a clean pause after the current job. Move that marker aside and repeat the same invocation to continue. The process can run without an open AI conversation while the desktop and shell remain available.
- One checkpoint spans one audit arm including its dense reference, or one timed sweep. Completed checkpoints are never replayed on a normal resume. A partial sweep is retried as a whole so that wall time remains comparable. The output lock is local to the directory. On Windows a Job Object contains the worker and its descendants before computation begins. Closing the parent terminates that job. A hard termination can leave private temporary files. Check for surviving processes and disk usage before resuming.
- Investigate an unfinished `pending-*` directory first. Inspect its logs privately. Stop on numerical, resource, integrity or deployment problems and report the evidence. For a resolved interruption repeat with `--recover` once. It preserves the failed directory as `abandoned-*`. Never discard a slow run or retry a numerical miss to obtain a pass. Disclose interruptions and timing gaps between the two arms of a pair.
- Changed code, configuration, machine fingerprint, source pin, missing acknowledged result or damaged field data stops reuse. Preserve the old directory for diagnosis. Restore from an independently verified copy or start a new campaign with explicit disposition. The chain detects accidental changes. Keep the published head independently for provenance. Hashes do not authenticate the operator or prevent malicious rewriting of an entire archive.
- Each new job validates the pinned task and current token on the **local** board. No network polling occurs. A changed or stale event stops new launches when visible locally. Refresh via a clean fast-forward at safe checkpoints, compare live refs, and recheck at least daily. After a Windows progress update use the new running token, retaining all other study arguments. Verify is offline and requires a complete campaign. An empty queue, changed token or stale board never starts a new task.

## Measurements and handoff

Audit A and B separately before measuring alternating AB, BA pairs. In audit passes only, capture both solver channels in the parent and spawned workers. Compare actual node and element digests, admission, incident batches and dimensions. Use fresh single-thread dense LU on A with direct right-hand sides. Recompute physical and equilibrated errors for every column against the dense operator. Stop above 1e−12 for either metric. Compare every timed field to its arm's reference at 1e−10 of the corresponding frequency and polarization peak. Report the 1e−5 dB and degree criteria separately through −80 dB and the absolute error below the floor. No phase claim at zero. All-row audits apply to the separate audited runs. A changed field hash in timing needs investigation even if the field threshold passes.

Raw `done-*/result.json` records include job pins through the campaign hash, UTC, plans, grants, solve stages, observed CPU, wall time, sampled aggregate working set and Windows private commit. Process timing includes interpreter startup and sample polling. Stage totals may overlap. RSS can double-count shared pages. Sampling is approximately every 100 ms and is a lower bound for transient peaks. Linux private commit is unavailable. Timing medians use complete pairs only. Record external load, power mode and timing anomalies separately. Keep raw fields, logs and private paths off GitHub.

A completed native run can prepare a compact report without granting the harness GitHub write access.

```powershell
python -I -B $bench verify --out study-01 --draft --board board --expect $token
```

Inspect the local G2D-0006 JSON draft and compare its head to the campaign. Review every missing workload, memory warning, timing outlier and hash change. Windows can add the sanitized draft to its own evidence folder with the [guarded publication procedure](../../PROTOCOL.md). Include a separate human-readable disposition, job scope and limitations. Never publish a whole campaign folder. Use role-owned progress events and a pinned evidence link to request review. No other role can submit the Windows task here. For a future investigation, review and version its exact pins, cases and gates in a new adapter before enabling it.
