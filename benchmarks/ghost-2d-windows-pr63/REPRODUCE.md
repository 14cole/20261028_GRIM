# Reproducing the Windows comparison

[Engineering report](README.md) · [Workflow at the baseline](../../.github/workflows/ghost-2d-windows.yml) · [Stock runner](../../tools/GHOST/ghost_backend/run_local_monostatic_exploratory.py)

## Read back the evidence anywhere

From the root of the evidence checkout, use Python 3.11 or later. No third-party packages are needed for this step.

```sh
python -B benchmarks/ghost-2d-windows-pr63/scripts/review.py
```

The checker recomputes means, pair differences, spread and stage totals and checks the recorded peak counters, workload invariants, field comparisons, retries and dense audit limits. It fails on inconsistent or missing records. Full raw archives stay local. Regenerating complex fields requires the native run below.

## Set up a fresh native run

Start PowerShell 7 on Windows x64 in the repository containing this evidence. Use a full Git clone, access to the PR objects and a short writable path **outside** all checkouts for the experiment. The example creates a unique directory under the system temporary folder. Select a persistent parent directory instead for long-term preservation. Use native CPython 3.13.18 x64 and the pinned packages. The measurement used uv 0.13.15 to obtain managed CPython and provision the environment.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true  # PowerShell 7.3+
$repo = git rev-parse --show-toplevel
$scripts = Join-Path $repo 'benchmarks/ghost-2d-windows-pr63/scripts'
$a = '1e208f417a5cfd4f0b3f2d295d0ca1ebbe81eee5'
$b = 'cbc136f06309194a1c2d9ae699460232b82f7b63'
$work = Join-Path $env:TEMP ("ghost63-" + [guid]::NewGuid().ToString('N').Substring(0,8))
$env:BENCH_TREE_A = Join-Path $work 'A'
$env:BENCH_TREE_B = Join-Path $work 'B'
$env:BENCH_OUTPUT = Join-Path $work 'out'
New-Item -ItemType Directory -Path $env:BENCH_OUTPUT | Out-Null

# Fetch the exact objects. Never substitute a later PR head.
git -C $repo fetch --no-tags origin $a $b
if ((git -C $repo show -s --format=%P $b) -ne $a) { throw 'Unexpected parent' }
git -C $repo worktree add --detach $env:BENCH_TREE_A $a
git -C $repo worktree add --detach $env:BENCH_TREE_B $b

uv venv (Join-Path $work 'venv') --managed-python --python 3.13.18
$py = Join-Path $work 'venv/Scripts/python.exe'
uv pip install --python $py numpy==2.4.6 scipy==1.17.1 psutil==7.2.2
& (Join-Path $scripts 'host.ps1')
```

Skip the fetch if both commits are present. The example assumes the remote is named `origin` and points to 14cole/20261028_GRIM. An existing native 3.13 x64 virtual environment with the same pins can be supplied through `$py`. Use 3.13.18 for an exact interpreter match. The host recorder reads Windows CIM, registry build data and the active power plan. Ensure these details are recorded before interpreting another host’s result.

## Run in order

Keep other CPU and memory activity low, use the same power plan for the whole block, run only one job at a time and stop on any nonzero exit. Leave Python assertions enabled. The following calls use the variables defined above.

```powershell
function Invoke-GhostEvidenceStep {
    param([string]$ScriptName, [string[]]$Parameters = @())
    & $py -B (Join-Path $scripts $ScriptName) @Parameters
    if ($LASTEXITCODE -ne 0) { throw "Failed step $ScriptName" }
}
Invoke-GhostEvidenceStep 'verification.py'
Invoke-GhostEvidenceStep 'audit_summary.py'
Invoke-GhostEvidenceStep 'measure.py' @('smoke')
Invoke-GhostEvidenceStep 'validate.py' @('A-smoke','B-smoke')
```

Review `smoke_checks.csv`, both `native.json` records, actual thread counts, warnings, process peaks and 722 fields per smoke run. For a quick installation test only, use `verification.py --native-only` instead of the first two steps. That option leaves the full test matrix outstanding.

```powershell
Invoke-GhostEvidenceStep 'measure.py' @('full')
Invoke-GhostEvidenceStep 'analyze.py'
Invoke-GhostEvidenceStep 'crosscheck.py'
Invoke-GhostEvidenceStep 'compact.py'
Invoke-GhostEvidenceStep 'review.py' @((Join-Path $env:BENCH_OUTPUT 'compact'))
```

The scripts were adapted to take checkout and output directories from the environment. The original measurement used fixed local locations. The portable native probes and both 1 GHz smokes were exercised separately. The analysis and compact export were checked against private copies of the original 40 archives plus the two smoke exports. No extra timing block was substituted.

- [verification.py](scripts/verification.py) creates separate child processes in each tree’s `tools/GHOST`. For each `GHOST_HMATRIX_PROJECTION_CHECK` value 0 and 1 it runs the commands below. OMP, MKL and OpenBLAS are capped at one thread. [audit_summary.py](scripts/audit_summary.py) validates counts, case identity, finiteness, 144 right-hand sides per audit and the original limits.
- [common.py](scripts/common.py) checks both detached HEADs, B’s sole parent, Git cleanliness, geometry, software versions, the loaded Windows module handle and path, manifest digest and required DLL exports. The scripts remove inherited GHOST, Python, OpenMP, MKL and OpenBLAS environment overrides for the child. Private output includes local paths and must stay outside Git.
- [measure.py](scripts/measure.py) launches the isolated children, captures logs, tracks the solver PID through the venv launcher, polls working set and CPU and reads the Windows peak counter after process exit. [sweep.py](scripts/sweep.py) calls the original exploratory driver from its own directory. A wrapper passes assembly and BLAS thread caps through the existing mesh selector, redirects the output and timestamps the driver’s frequency messages. Only the smoke truncates the frequency list. The unmodified driver creates a unique export directory.
- [validate.py](scripts/validate.py) checks all axes, diagnostic rows, settings, channel order and finite raw fields. [analyze.py](scripts/analyze.py) compares all six combinations using original complex128 values and produces unrounded timing and stage data. The same-revision checks are A1/A2 and B1/B2. The two principal pairs are A1/B1 and A2/B2.
- [crosscheck.py](scripts/crosscheck.py) independently reads the ZIP CRCs and NumPy payload bytes using the standard library. It checks this investigation’s observed outcomes, including the HH retry pattern, workload equality and bitwise repeatability. [review.py](scripts/review.py) checks the resulting compact tables. A different backend, warning, validation outcome, retry pattern or numerical difference needs investigation. Such a mismatch can stop the reproduction even if the solver itself exited successfully. Keep the evidence, including any failure. Do not alter thresholds to make another host match.
- [compact.py](scripts/compact.py) produces selected CSV and JSON records in `BENCH_OUTPUT/compact`. Review those files before sharing. The full private output, logs and host state are unnecessary for reading the published tables.

The scripts skip completed jobs with matching revisions and refuse to overwrite a partial job. If interrupted, confirm the child has exited and preserve all incomplete evidence. Use a fresh output directory and repeat the complete A/B/B/A block if timing conditions changed. Never combine fragments into a sweep.

### Underlying regression and audit commands

Run from `tools/GHOST` on each revision with the environment specified above. The driver already performs these commands.

```powershell
python -m unittest discover -s tests -v
python scripts/benchmark_twod_asymmetric.py foil2 audit
python scripts/benchmark_twod_asymmetric.py bridge60 audit
python scripts/benchmark_twod_asymmetric.py sheet40 audit --degree 3
```

The original audit asserts right-hand side agreement at relative tolerance 1e−13 and absolute tolerance zero. Physical and equilibrated backward errors must be at most 1e−12. VV and HH complex errors must each be at most 1e−10 of the corresponding dense channel peak. Solution L2 is diagnostic. The audit requests condition estimation, unlike the exploratory sweep.

## Input identity

All paths below are relative to [tools/GHOST](../../tools/GHOST/). Digests are SHA-256 of the bytes read on Windows.

| File | SHA-256 |
|---|---|
| [ghost_backend/airfoil.geo](../../tools/GHOST/ghost_backend/airfoil.geo) | `b167517986a9d549b024b16f37c692e0ece3382bdcaaf35fe1a036a3c5a82d70` |
| [ghost_backend/run_local_monostatic_exploratory.py](../../tools/GHOST/ghost_backend/run_local_monostatic_exploratory.py) | `e07ea5241490de848eb9c6e0d69d4a40084b8c58b6ce1215d8ef5930176d4685` |
| [ghost_backend/twod/assembly/native/ghost_far.dll](../../tools/GHOST/ghost_backend/twod/assembly/native/ghost_far.dll) | `dff10d91843515c931428fb31a358cadf1d99eea41210cb98fde0b29e2f8a241` |
| [scripts/benchmark_geometries/bridge60.geo](../../tools/GHOST/scripts/benchmark_geometries/bridge60.geo) | `902ca60b54633ac599d79bb6a8afeafd60fe9f531435d543e7780da864d16edd` |
| [scripts/benchmark_geometries/sheet40.geo](../../tools/GHOST/scripts/benchmark_geometries/sheet40.geo) | `20ab3f1d2f0450dbd6850ecc6138e1f6e2cc7b44258fc8045b584b1f2d2c02cb` |

The foil2 audit uses the airfoil’s materials and transforms every endpoint with `y ← y + 0.006 x (x + 11.75)` in inches. The timed sweep uses the original coordinates. Both bridge and sheet audits use meters, sheet entry `10 constant 120 -35 0 0` and material 2 with εᵣ = 2.2 − 0.18j and μᵣ = 1.1 − 0.015j. Material 1 has μᵣ = 1 and εᵣ = 3.4 − 0.08j for bridge60 or 40 for sheet40.

## Data guide

| Record | Interpretation |
|---|---|
| [summary.json](results/summary.json) | Host, commits, BLAS, settings, test counts, diagnostics and smoke results |
| [runs.csv](results/runs.csv), [paired.csv](results/paired.csv), [stages.csv](results/stages.csv) | Process wall and CPU seconds, peak MiB, per-stage totals and repeats. `other_s` is wall time minus assembly. Timestamps include UTC offset |
| [timings.csv](results/timings.csv) | All four runs by frequency. `solve_s` is the solver’s internal wall interval. `seconds` includes mesh selection and export. Stage measurements are inclusive |
| [telemetry.csv](results/telemetry.csv) | Observed current working-set maxima, cumulative OS peak and longest run of unchanged CPU counters per interval. `offset_s` is relative to frequency start |
| [work.csv](results/work.csv) | Operator and inverse bytes, ranks, sample counts and validation draws per channel. Treat the 63-bit seeds as integers or strings. No seed was forced |
| [field_checks.csv](results/field_checks.csv), [smoke_checks.csv](results/smoke_checks.csv) | Bitwise and numerical equality, absolute errors, reference peaks and normalized errors. A blank angle means all differences were zero |
| [retries.csv](results/retries.csv) | Rejected reconstruction and accepted solve errors for each affected batch |
| [audit.csv](results/audit.csv), [all_rows.csv](results/all_rows.csv) | Same-mesh case maxima and the four solve batches per case. Each batch covers all matrix rows. Raw hashes cover the audit’s standard output |

Machine-specific paths, runtime environments, raw solution arrays, large traces and scratch files are intentionally omitted.
