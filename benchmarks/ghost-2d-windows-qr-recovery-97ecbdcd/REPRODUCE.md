# Reproducing the Windows review

## Offline verification

Open [REVIEW.html](REVIEW.html) locally to examine the full angle curves. Use the physical, equilibrated or complex-field column specified by each Phase 4 group. The [request table](results/failure_groups.csv) includes reduced cases. The standard-library verifier rechecks file hashes, snapshot identities, individual quotients, real and imaginary field differences, acceptance masks, totals, clean complex-field digests, actual execution order and paired percentages.

```powershell
python -B .\scripts\offline.py
node .\scripts\viewer_test.cjs
```

The second command is an optional interaction test with a simulated document. The first uses only Python. A browser reads the chart data locally. Keep the evidence folder intact. Do numerical reruns in a new lab.

### Verifying the original private files

The optional [raw file index](raw-sha256.csv.gz) links the compact package to the private Windows records. Use these commands only with the original local raw directory, or an exact copy. The first command checks two jobs. The second reads all indexed files, about 164 GiB. A new experiment has its own timings, process identifiers and log bytes, so compare numerical results separately.

```powershell
$OriginalRaw = 'D:\lab\path-to-original-raw'
python -B .\scripts\raw_index.py "$OriginalRaw" --jobs version4w27a0-Rw vv200n64t4-Rs
python -B .\scripts\raw_index.py "$OriginalRaw"
```

## New detached lab

Use 64-bit native Windows, Git for Windows, PowerShell 7, CPython 3.13.18 with development headers and libraries, a local SSD and the pinned packages. For the largest dense audits use Visual Studio Build Tools x64 with the Windows SDK. The helper is private to the audit process. It uses the repository's mapped allocation and checks the admission amount without lowering it. Verify the actual host and libraries against [host.json](results/host.json). Allow ample RAM, process commit and temporary space. The original job folders used about 164 GiB on disk in addition to code, evidence inputs, setup copies and transient storage. The largest dense step used a mapped temporary matrix of about 14,000 MiB. Plan for more than 200 GiB of free space. The original six clean airfoil blocks occupied about 10 h 38 min and the single-case timing blocks about 3 h 31 min. Captures, dense audits, setup, follow-up measurements and reductions require additional time. A budget refusal must remain a refusal. Record and investigate the attempt before a retry.

From a copy of this evidence package, substitute your Git object store and **two new directories**. A local bare clone also works. Obtain any absent objects from the repository using ordinary read access. The setup never checks out an existing branch.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$Repo = 'D:\repo\20261028_GRIM'
$Lab = 'D:\lab\recovery-run-01'
$Venv = 'D:\lab\recovery-python-01'
$Pkg = (Get-Location).Path
foreach ($rev in @(
 '9031e3af37857db4cd78c330b57722d0f03885a4',
 '97ecbdcd7ed5645ebf5cfc1ac2c1e7b9e7678c12',
 '8124e8c999a16dcb70fcfab50e171e84a5d6abce',
 '62c42d35bae5956856ecae67f4eb566c18cd4758'
)) {
    git -C "$Repo" fetch --no-write-fetch-head --no-tags origin "$rev"
}
py -3.13 -m venv "$Venv"
$P = Join-Path $Venv 'Scripts\python.exe'
& $P -B -m pip install --requirement "$Pkg\requirements.txt"
& $P -B "$Pkg\scripts\setup_local.py" "$Repo" "$Lab"
. "$Lab\environment.ps1"
Set-Location -LiteralPath "$Lab\review"
& $P -B .\scripts\cases.py
& $P -B .\scripts\design.py
& $P -B .\scripts\extend.py
& $P -B .\scripts\extra_design.py
& $P -B .\scripts\draws.py
& $P -B .\scripts\edge_design.py
& $P -B .\scripts\precision_design.py
& $P -B .\scripts\priority_timing.py
& $P -B .\scripts\edge_replay.py
& $P -B .\scripts\version_design.py
& $P -B .\scripts\nested_reduction.py
& $P -B .\scripts\version_small.py
```

Skip the fetch loop if the four exact objects are present. The setup verifies original files before applying the single R patch. It applies the earlier patch separately to Q. It re-extracts the Linux comparison data from the pinned Git objects and creates a fresh `review` directory without old results. The study retained its already isolated Q and read-only evidence trees. The comparison uses the same verified inputs with the new lab layout. No DLL or compiled allocator is distributed here.

The original native tests were run independently of the timed processes. Use a clean shell without inherited `GHOST_*` overrides.

```powershell
foreach ($arm in @('B','Q','R')) {
    Push-Location -LiteralPath "$Lab\$arm\tools\GHOST"
    try {
        & $P -B -m unittest discover -s tests -v 2>&1 |
            Tee-Object -FilePath "$env:RF_RAW\tests-$arm.txt"
    } finally {
        Pop-Location
    }
}
```

## Two short reproductions

Use this sequence immediately after setting up the new lab. It runs the two main review cases in eight processes, with a new LU reference for each geometry. It does not require the mapped storage helper, the airfoil sweep or the complete experiment. Work only inside the new `$Lab\review`. The tables written by `records.py` there describe the jobs completed so far. The audit writes a subset under `$env:RF_RAW\partial`. Neither command needs to write into the original evidence directory.

```powershell
& $P -B .\scripts\runner.py .\plans\25-small.json --jobs version4w27a0-Rw version4w27a0-Qw version4w27a0-Bw version4w27a0-lu
& $P -B .\scripts\runner.py .\plans\24-nested.json --jobs vv200n64t4-Bs vv200n64t4-Qs vv200n64t4-Rs vv200n64t4-lu
& $P -B .\scripts\records.py
& $P -B .\scripts\audit.py --only version4w27a0 vv200n64t4
Import-Csv -LiteralPath .\results\batches.csv |
    Where-Object { $_.run -eq 'version4w27a0-Rw' -and $_.pol -eq 'HH' } |
    Select-Object -First 3 start_angle,before,after,failed_count,fallback_columns
Import-Csv -LiteralPath "$env:RF_RAW\partial\accuracy.csv" |
    Where-Object { $_.key -eq 'vv200n64t4' -and $_.pol -eq 'VV' } |
    Format-Table run,field_miss,field_mask
```

1. For F005, look at the HH row starting at 27°. The recorded `before` is `[1e-12,0]` and `after` is `[1e-13,1]`. Despite zero failed proposal columns, all 27 angles retried. The first row stayed on the original operator. This test uses both archived validation draws. No refit is forced.
2. The reduced standard-fit nested request returns VV field counts of 27 on B, 27 on Q and 30 on R. With the 64-angle local peak, the B and Q masks cover 200–222° and 260–263°. R covers 200–226° and 261–263°. Angles 223° and 224° are added failures using both that peak and the original full-grid peak. The complete grid and the shorter examples are compared in [the analysis](FINDINGS.md#reproducing-the-new-standard-fit-vv-regression).

The following loop compares the four compressed per-column files with the original files. In the second Windows lab all four hashes matched. Different hardware or math libraries may change the final bits. Use the actual numerical masks before drawing a conclusion about such a difference.

```powershell
foreach ($folder in @('dense','columns')) {
    foreach ($key in @('version4w27a0','vv200n64t4')) {
        $name = "$folder\$key-lu.csv.gz"
        $actual = (Get-FileHash -LiteralPath "$env:RF_RAW\partial\$name" -Algorithm SHA256).Hash
        $recorded = (Get-FileHash -LiteralPath "$Pkg\results\$name" -Algorithm SHA256).Hash
        [pscustomobject]@{ File = $name; Match = ($actual -eq $recorded) }
    }
}
```

## Priority failure replay

The group script draws directly from [requests.json](requests.json) and the immutable plan files. It solves both polarizations and includes the dense controls of the selected requests. The first example is the 32-angle F032 case at 198–229°, batch width 31. A specific single-angle request can be reproduced by selecting `--request shortest` for F005 or F013. Full groups may share inputs.

```powershell
& $P -B .\scripts\replay_group.py F032 --request active
& $P -B .\scripts\replay_group.py F005 F013 F019 F032 F053 F054 F055 F093 F094 F095 F096 F097 F098 F020 F021 F022 F023
```

Each group has a matching fresh B, Q and R solve at the same fitting policy and thread budget. Output is under `review\replayed`. The ordinary serial runner recognizes completed jobs if the saved job and frozen inputs match exactly. It refuses to overwrite an unfinished job. To repeat from scratch, create another lab. No helper clears previous results.

## Full study

Current directory for these commands is the new `review` folder. Use one serial runner at a time. Keep both the accuracy captures and the dense references. Instrumented costs are excluded from timing medians. The MSVC build below is needed before the 7–10 GHz LU checks. It is unnecessary for the smaller group reproductions.

```powershell
$Allocator = Join-Path $env:RF_INPUTS 'benchmarks\ghost-2d-windows-reconstruction\scripts'
& $P -B "$Allocator\build_storage.py"
function Invoke-GhostReviewPlans {
    param([string[]]$PlanNames)
    $files = foreach ($n in $PlanNames) { ".\plans\$n.json" }
    & $P -B .\scripts\runner.py @files
}
Invoke-GhostReviewPlans @('00-check','01-primary4','02-linux1','03-strict1','04-diag1',
    '01-primary1','02-linux4','03-strict4','04-diag4')
& $P -B .\scripts\host_check.py
& $P -B .\scripts\checks.py stress_qr --threads 1 4
& $P -B .\scripts\checks.py stress_tile --threads 1 4
Invoke-GhostReviewPlans @('05-hard','06-large2','06-large3','08-small','08-big',
    '07-checks4','07-checks1')
```

The `03` jobs reproduce the original strict εᵣ 400 condition failure. The `04` jobs retain diagnostic solutions after recording strict rejection. A diagnostic row remains unaccepted. The exact per-process order is in [processes.csv](results/processes.csv), including UTC start and end times. The dedicated rejection table records nonzero exits separately.

### Public recovery, row and field checks

Run after the source captures and LU checks. Shell variables, executable and working directory carry over from the preceding section. The injected failures are confined to the child process. The successful recovery tests solve a new dense reference within the probe. The field and reference diagnostics use B and read the recorded delivered solutions. The control logic is explained in [METHOD.md](METHOD.md).

```powershell
& $P -B .\scripts\checks.py stress_recovery tile --tag pricedTile
& $P -B .\scripts\checks.py stress_recovery denied
& $P -B .\scripts\checks.py field_split full032-Bw full032-Qw full032-Rw full032-RwD full032-Rt --threads 4 --tag ff32
& $P -B .\scripts\checks.py stress_recovery dense --threads 4
& $P -B .\scripts\checks.py stress_recovery fail
& $P -B .\scripts\checks.py stress_recovery densefail --threads 4
& $P -B .\scripts\checks.py stress_recovery explicit
& $P -B .\scripts\checks.py stress_recovery cancel
& $P -B .\scripts\checks.py stress_recovery integrity
& $P -B .\scripts\checks.py stress_recovery multi
& $P -B .\scripts\checks.py field_split full013-Bw full013-Rw full013-RwD full053-Bt full053-Rt full053-Rw full093-Rw full093-Rt full093-Bw --threads 4 --tag ffGroups
& $P -B .\scripts\checks.py field_split nested100t4-Bs nested100t4-Qs nested100t4-Rs nested100t4-Bw nested100t4-Rw nested200t4-Bw nested200t4-Rw --threads 4 --tag ffNested
& $P -B .\scripts\checks.py field_split full020-Rw full020-RwD --threads 4 --tag ffLarge
& $P -B .\scripts\checks.py tile_equations tiled1-Rs tilescoatSkewt1-Rs tilescoatMixedt1-Rs tilescoatHighN55t1-Rs --threads 1 --tag tile1
& $P -B .\scripts\checks.py tile_equations tiled4-Rs tilescoatSkewt4-Rs tilescoatMixedt4-Rs tilescoatHighN55t4-Rs --threads 4 --tag tile4
& $P -B .\scripts\checks.py row_diagnostics full005-Rw full013-Rw full032-Rw full053-Rw full053-Rt full093-Rw full093-Rt --threads 4 --tag rows4
& $P -B .\scripts\checks.py row_diagnostics full019-Rw full020-Rw full020-Rt --threads 4 --tag rowsbig4
& $P -B .\scripts\checks.py reference_probe full032 --threads 4 --tag precise32
& $P -B .\scripts\checks.py reference_probe nested200t1 --threads 1 --tag precise200t1
& $P -B .\scripts\checks.py reference_probe nested200t4 nested100t4 --threads 4 --tag preciseNested
```

The pricing tests record the ranking returned on the current host. A refusal, a different admission decision or a failure to find the intended control is evidence of an environmental difference. Retain the failure record. The helpers do not deflate a memory plan to force an outcome.

### Airfoil accuracy and performance

```powershell
Invoke-GhostReviewPlans (1..10 | ForEach-Object { "11-air$_" })
```

This produces twelve capture runs for each frequency and a four-thread reference in B. Admission is checked again at each dense request. Each step uses a new public solve in the clean band process. Only the **entire band** is a fresh process in the timing series. A clean timing must follow the associated numerical captures. Stopping and restarting the runner is safe at a completed child boundary. A partially written folder is never reused. A new lab is the simplest option after an interruption.

```powershell
Invoke-GhostReviewPlans (1..6 | ForEach-Object { "12-band$_" })
```

The first complete timing block used BQR, then RQB, QBR, RBQ, BRQ and QRB. Each band block contains four triplets. All six permutations contribute to the paired percentages. See [variation](results/timing/VARIATION.md) for a change in four-thread elapsed and CPU time during the study. The paired result was checked separately on either side of that change.

### Remaining archived cases and targeted controls

```powershell
Invoke-GhostReviewPlans @('09-plus','09-one','10-single','10-mini',
    '14-direct1','14-direct4','15-widetile','16-near','17-seeds',
    '18-vv1','18-vv4','19-draw4','19-draw1','20-repeat')
& $P -B .\scripts\checks.py tile_equations wideasymP3-Rs wideinner100-Rs widebig640-Rs --threads 4 --tag tileWide
& $P -B .\scripts\checks.py reference_probe boundary1w256 --threads 1 --tag precise32t1
```

Plan 14 holds the fit fixed and uses direct angle solves. Plan 15 forces tiles on the larger controls. Plan 16 changes the batch boundary. Plan 17 changes validation seeds. Plan 18 reduces the nested standard-fit VV changes. Plan 19 replays already recorded sample draws, including the late retry. Plan 20 repeats the F053 seed with different process orders. No new solver switch is needed.

The supplemental F046 work reproduces 295° with the original and repeated draws. The sensitivity script first repeats the F032 calibration at the corresponding thread budget and then checks other edge cases using the identical technique. Run it after `precise32` and `precise32t1` above. The additional comparisons cover every net addition to the union of the three error masks on the 63 distinct full archive settings.

```powershell
Invoke-GhostReviewPlans @('22-edge')
& $P -B .\scripts\checks.py reference_edges full032 --threads 4 --tag preciseEdges
& $P -B .\scripts\checks.py field_split full046-Bw full046-Qw full046-Rw full040-Rt full089-Rw full091-Rt --threads 4 --tag ffEdges
& $P -B .\scripts\checks.py reference_edges boundary1w256 --threads 1 --tag preciseEdges1
& $P -B .\scripts\checks.py field_split full032-Bt full040-Bt full089-Bw full091-Bt --threads 4 --tag ffEdgesB
& $P -B .\scripts\checks.py field_split full079-Bw full079-Rw full079-Bt full079-Rt full103-Bw full103-Rw full107-Bt full107-Rt full115-Bw full115-Rw --threads 1 --tag ffEdges1
Invoke-GhostReviewPlans @('23-version','24-nested','25-small')
```

Plan 23 follows the late F005 refit through 18 automatic requests at one and four threads. The jobs preserve the initial and independent replacement draws of the width-36 example. Do not substitute its final operator seed for the original draw. Plan 24 retests a VV regression with and without retaining the original dense peak angle. It uses the standard fitting policy on the nested relative-permittivity 100 input. Plan 25 extends the automatic F005 check below width 32 to test the direct-solve routing boundary.

### Clean single-case comparisons

```powershell
foreach ($i in 1..6) {
    Invoke-GhostReviewPlans @("13-primary$i","13-tile$i","13-extra$i","21-priority$i")
}
```

Plan 21 completes the main priority fit timings and includes the larger tile cases. Each plan pairs equal settings at the same thread budget. All automated tests, correction probes, capture runs and the LU references are excluded from the clean timing summaries.

### Separate process-tree checks

The follow-up measures the three four-thread controls that spawned a tile assembly pool. The first command takes Python stack samples on nine such jobs and two controls. The second repeats all six orders for those three tiled settings with an external process-tree observer and no stack sampling. Both commands reuse the validated job settings. Each child is a new process. Raw files live below `$env:RF_RAW\tree`, separate from the original timing records. An initial check used `stacks --job timetiled4r1-Rs`. The full command recognizes that completed case. Windows process handles must be readable for the caller's own child and descendant processes.

```powershell
& $P -B .\scripts\tree_watch.py stacks
& $P -B .\scripts\tree_watch.py time
```

### Reduction and independent verification

Run after the last process exits. This rebuilds the portable tables and the interactive viewer from the numerical records and checked-in reference evidence. It uses the original Windows arrays in `$env:RF_RAW`. A fresh lab must produce those records first. The full reduction is unnecessary for a selective `replay_group.py` run.

```powershell
foreach ($script in @('records','audit','linux_checks','mechanism','budgets','scopes',
    'air_audit','details','convergence','viewer','robustness','timing',
    'cost_report','drift','host_check','numerics','crossings','versions','tree_results')) {
    & $P -B ".\scripts\$script.py"
}
& $P -B .\scripts\offline.py --no-manifest
node .\scripts\viewer_test.cjs
& $P -B .\scripts\archive.py
```

`offline.py` recomputes the auditable arithmetic independently from the portable CSV files. The full check requires a complete set of planned requests, including the expected strict refusals. A machine-dependent difference is a reason to inspect the relevant recorded case. Do not change a limit to make a check pass. The optional Node check exercises the local chart. `archive.py` with no arguments checks package contents and paths. The final optional commands index the new raw files and seal a **new** output path. The archive writer checks all members before writing a companion SHA-256 file.

```powershell
& $P -B .\scripts\raw_index.py "$env:RF_RAW" --create
$Out = Join-Path $Lab 'review-rerun.zip'
& $P -B .\scripts\archive.py $Out
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $Out).Hash
if ($hash -ne (Get-Content -LiteralPath "$Out.sha256").Split(' ')[0]) {
    throw 'ZIP checksum mismatch'
}
```

A rerun contains new host and timing evidence. It will have a different archive digest. The setup copies the plans, snapshots, candidate patch and reconstruction scripts. It deliberately leaves the original written conclusions in the source package. The new package should describe the observations on its own host. Preserve any failed or interrupted jobs outside a portable archive.
