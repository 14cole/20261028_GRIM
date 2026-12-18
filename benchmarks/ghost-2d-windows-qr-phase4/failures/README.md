# Reproducing a failure group

[Phase 4 overview](../README.md) · [All 136 groups](INDEX.md) · [27 geometries](GEOMETRIES.md) · [Original witness rows](../windows-qr-9031e3af/results/witnesses.csv) · [Original replay script](../windows-qr-9031e3af/scripts/replay.py)

## Inspect one case without a solver

Open [F005](groups/F005.json) for a physical residual failure, [F013](groups/F013.json) for a field-only failure or [F032](groups/F032.json) for a newly failing angle with support QR. Each JSON file includes the geometry snapshot, materials, exact degree, frequency, thread budgets, both polarizations, failing channel, solver options, experiment variables, accepted batch, measured errors, labels and data paths. Paths inside each request are relative to [the original extracted study](../windows-qr-9031e3af). ID numbers follow the data rows of the original witness CSV beginning at 1.

From the **publication directory** containing `failures` and `windows-qr-9031e3af`, use these commands on Windows or Linux. Previewing a selection never launches a solver.

```sh
python -B failures/review.py --check
python -B failures/review.py --list
python -B failures/review.py F005 F013 F032 --mode all
python -B failures/review.py all --mode active --list
```

The [jobs table](jobs.csv) joins each run label to its manifest, settings ID, actual backend and snapshot and field digests. [Settings](settings.json) includes 127 distinct options and environment records for the candidate, controls and dense references. Use the `settings` column as a key. The complete original tables also contain [all full-sweep inputs](../windows-qr-9031e3af/results/inputs.json), [full sweeps](../windows-qr-9031e3af/results/accuracy.csv) and [short sweeps](../windows-qr-9031e3af/results/subsets/accuracy.csv).

## What each mode means

| Mode | Purpose | Unique requests across all IDs | Solver captures | Dense LU |
|---|---|---:|---:|---:|
| `shortest` | Reproduce a specific failing direction with the fewest tested angles | 94 | 162 | 94 |
| `active` | Require an accepted reduced support QR proposal on the failing batch | 86 | 161 | 86 |
| `full` | Reproduce the original 361-angle distribution and dense peak | 51 | 326 | 51 |
| `all` | Full, shortest and active for each selected group, with duplicates removed | 200 | 587 | 200 |

The original replay program runs **every sibling capture for a selected dense request** before its LU comparison. A single ID can therefore launch several processes when explicitly executed. The 136 groups represent 76 original solver outputs. Several angles, channels and criteria can refer to one output. The 34 new-versus-ordinary groups reuse the same fit for their control. A comparison can appear both as a limit failure and as a regression. Requests are deduplicated by the actual dense reference label, never by a similar geometry.

The shortest example is one incidence for 102 groups and 32 angles for 34. Every active example uses 32 angles. Preserve both the angle count and the configured batch width. F032 spans 198°–229° inclusive, **31 + 1**. A one-column test exercises direct solving and cannot isolate the angular proposal. A 32-column input does not imply a single batch.

## Replay a selection on native Windows

Use the [original environment requirements and commit preparation](../windows-qr-9031e3af/REPRODUCE.md#native-environment). The targeted procedure below needs commits `9031e3af37857db4cd78c330b57722d0f03885a4` and `62c42d35bae5956856ecae67f4eb566c18cd4758` in a local clone. It uses the original supplied patch in this package. No previous evidence ZIP is needed for these 136 groups.

Run from the publication directory in a single PowerShell 7 session with a prepared 64-bit CPython 3.13 environment. Set the clone, interpreter, unused destination and unique worktree tag for your machine. The example uses a new isolated study. The unmodified and patched worktrees stay separate.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$Repo = 'D:\repo\20261028_GRIM'
$Python = 'D:\lab\venv\Scripts\python.exe'
$Study = 'D:\lab\phase4-review-01'
$Script = '.\windows-qr-9031e3af\scripts'
& $Python -B .\failures\review.py --check
& "$Script\new-study.ps1" -Repository $Repo -Python $Python -Destination $Study -Tag phase4-review-01
& "$env:QR_ROOT\scripts\enable-candidate.ps1"
& $Python -B .\failures\review.py F005 --mode active --run
```

`new-study.ps1` checks the original archive inventory and numerical records before creating detached worktrees. `enable-candidate.ps1` checks the exact patch, applies it only to the disposable candidate and prepares the input adapters. For a complete historical control-first run follow the [full campaign guide](../windows-qr-9031e3af/REPRODUCE.md#run-the-preset-sequence) instead. A full campaign is unnecessary to inspect these cases.

Use one of the following forms **after** setup. The final line prints a plan for all groups without executing them. The command that executes a request always requires `--run`.

```powershell
& $Python -B .\failures\review.py F013 --mode shortest --run
& $Python -B .\failures\review.py F032 --mode all --run
& $Python -B .\failures\review.py all --mode all --list
```

`review.py` checks the publication, resolves the IDs and delegates to the original study copy of `scripts/replay.py`. The solver regenerates the inputs from the pinned definitions. The included path-free snapshots are comparison records that can also be read independently. Records go to `QR_RAW/replay/<key>` under the new study. Matching completed jobs are reused there. Start a new study for a fresh independent repeat.

## Validate what ran

1. Match the exact snapshot SHA-256, mesh fingerprint, material values, angle sequence, degree, threads and configuration. The snapshot uses sorted compact JSON without `source_path`. All 27 snapshots were reconstructed from the pinned definitions and compared with the recorded SHA-256 values. The matching options and selected variables were checked against all 787 original job records. See [the geometry adapter](../windows-qr-9031e3af/scripts/cases.py) and [the high-contrast refinement adapter](../windows-qr-9031e3af/results/adapters/tile_ladder/cases.py). The observer name `tile_ladder` does not specify the solver backend. These 587 measured captures used CPU H-matrices.
2. Check both polarizations and all rows and columns. P and E use 1e−12 and F uses 1e−10. For short field cases check both the short and original dense peaks. Use `--mode all` to obtain a fresh full reference first. The short result alone uses its own dense peak. Separate the reported full-channel gate misses from the number newly failing relative to ordinary QR.
3. For the active case, check the actual batch, rank, retained rows, native check and affected direction. Batch and position indices are zero-based. The original [witness verifier](../windows-qr-9031e3af/scripts/verify_short.py) enforces the individual direction and both field normalizations. The [archived proposal records](../windows-qr-9031e3af/results/subsets/proposals.csv) and [batch records](../windows-qr-9031e3af/results/subsets/batches.csv) establish the Windows path.
4. Retain any difference. Seeded validation can trigger an [operator rebuild](../windows-qr-9031e3af/REBUILD.md), and QR and fit decisions can differ across platforms. An original numerical violation is an observation rather than a promised outcome on another machine. Recheck the delivered solution against the new reference without transferring an old residual or mixing operator versions.

The publication step resolved all requests through the archived replay catalog and checked every route against the stored manifests, with no new solves. The original Windows investigation includes a separate [89-process live replay](../windows-qr-9031e3af/README.md#fresh-replay-of-the-documented-commands).
