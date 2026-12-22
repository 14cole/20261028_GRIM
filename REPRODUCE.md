# Reproducing G2D-0065 on Windows

Use an empty scratch directory, a separate local clone with the three pinned commits and an installed 64-bit Windows Python environment. Review the referenced drivers before running them. The evidence branch contains data and Markdown only. The source links below identify the executable research drivers. Windows process containment, additional return-value observations and offline reductions were local. Their hashes are recorded in [observers](results/observers.json). These commands reproduce the solver inputs and numerical comparisons. They do not recreate the private recording environment byte for byte.

## Source and build

| Input | Commit | Tree |
|---|---|---|
| [GHOST](https://github.com/14cole/20261028_GRIM/tree/9031e3af37857db4cd78c330b57722d0f03885a4/tools/GHOST) | `9031e3af37857db4cd78c330b57722d0f03885a4` | `dd7d372d3ad4619c20c3316508ff661fc354b56c` |
| [Frozen kit](https://github.com/14cole/20261028_GRIM/tree/2285e103038fd2445e56b25652d153ebfe453f50/research/g2d-0061) | `2285e103038fd2445e56b25652d153ebfe453f50` | `d37a533f7a63da5b95e3ef19bd19d8a3b846d4fc` |
| [Candidate kit](https://github.com/14cole/20261028_GRIM/tree/53fc0fd3f09dfef2336a00cf64a771f64c072363/research/g2d-0063) | `53fc0fd3f09dfef2336a00cf64a771f64c072363` | `a382c1a02dff9216920c76ccc8a649393e0c41b0` |

Export the GHOST tree as `tools/GHOST`, the contents of the frozen kit as `base` and the candidate kit as `q`. Use exact Git blobs, binary-safe file writes and LF text. An archive export from Git is suitable when its bytes match. Keep all three under one empty working directory. Check 27 entries in `base/SOURCE.sha256` and 48 entries in `q/EVIDENCE.sha256` relative to their own folders. The SHA-256 of those manifests must be `39f0203f64915c6d9b40ca897a5f6a89530d6279cbb483f874b6cece3e7ceea7` and `d739c92a0b729d78de2fe785dc1fdfc4ba1340199fae5ff80d0f0956a6cf7dc6`. Verify all shipped DLLs against `tools/GHOST/NATIVE_LIBRARIES.json`. Use only trusted local dependencies.

Start a fresh PowerShell 7 process with a clean environment. Set `$P` to the full path of the Windows interpreter and `$CC` to the installed UCRT64 GCC. Avoid inherited GHOST, X_, BLAS and Python path overrides. Use a separate local temporary directory per child. Set the child budgets in this shell alone. Do not apply machine-wide environment changes.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:GHOST_2D_MIRROR_LU = '0'
$env:OMP_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$flags = @('-O3','-std=c11','-shared','-fno-fast-math','-ffp-contract=off','-fexcess-precision=standard','-static-libgcc','-Wl,--export-all-symbols','-Wl,--no-insert-timestamp','-Wall','-Wextra')
Push-Location -LiteralPath base
try {
    foreach ($name in 'moments','panels') {
        $dll = "native/lib$name.dll"
        if (Test-Path -LiteralPath $dll) { throw 'Build output already exists' }
        & $CC @flags "native/$name.c" -o $dll -lm
        Get-FileHash -LiteralPath $dll -Algorithm SHA256
    }
} finally { Pop-Location }
& $P -I -B base/build.py tools/GHOST frozen
& $P -I -B q/build.py frozen final
& $P -I -B q/extra.py
& $P -B q/tiles.py build
```

Inspect the two PE files with `objdump -p`. Match [library hashes](results/libraries.json) on a matching toolchain. The reported build used local MSYS2 UCRT64 GCC 16.2.0, x86_64-w64-mingw32. No shims or newly downloaded binaries were used. The study invoked the two build functions in `tiles.py` directly with the same destinations. The kit also writes separate accuracy and memory trees, which were never used as timing or accuracy arms here.

## Process admission

Read [the run order](results/runs.csv) and [resource log](results/resources.csv) together by sequence. Each row represents a fresh child. Use a single serial launcher, no concurrent computational session and no warm interpreter. Both OpenBLAS libraries must report the requested thread count. Validate loaded full paths and SHA-256 values, and verify solver imports under the chosen root. The desktop controller sent a one-byte start signal after Windows job attachment with kill-on-close. It started the venv base interpreter with isolated imports, bytecode off and the local venv launcher path. The direct driver commands below use the trusted script directory for sibling imports. Allow the direct driver to finish before starting another job.

Set all three thread variables above to `1` or `4` to match the row. Leave existing solver resource admission active. Begin only with at least the request plus 1 GiB of both available RAM and available system commit. Keep over 24 GiB disk free and allow space for all retained records. Sample headroom and process-tree private memory at about 100 ms. Stop on less than 512 MiB free RAM or commit, a tree exceeding the row budget, an unexpected worker, a 3,600 second timeout or any integrity or numerical issue. Preserve denials. Do not reduce forecasts or relax quality checks. Initial budgets were 2 GiB for ordinary compressed, forced recovery and the small physics checks, 5 GiB for ordinary dense and large automatic trials, 6 GiB for separate large reference channels. A refused reference ends that request. A separately admitted disk-backed residual option can be evaluated on the same requested system with the same reservation.


## Reproduce a numerical cell

For the smallest ordinary transfer that exposes frozen misses, use `xfer_skew` with 1,510 unknowns. For the failed recovery use `extreme` with 3,072. Use the full excitation sequence, since reducing the angle set can change compression. Rows are indexed by polarization and degrees. Case frequencies, units, orders and identities are in [meshes](results/meshes.csv). The JSON for each [scene](results/scenes) contains the path-free snapshot, units, frequency and order exactly as hashed by the driver. Do not edit or reserialize it before checking the digest.

In a new results folder run the four commands below in order, starting one new process for each. The example is at one thread. For a transfer set `$driver` to `extra/run.py` for **all** arms. For four threads set the three environment variables to `4`, pass `4` for the thread argument, and change the destination parent from `audits` to `repeat`. Use a new, empty folder for every case and budget. The separate diagnostic and reference stages depend on their matching outputs.

```powershell
$key = 'extreme'
$driver = 'base/run.py'
$dest = "audits/$key"
New-Item -ItemType Directory -Path $dest
& $P -B $driver tools/GHOST $key stock 0 $dest stock 1 compressed
& $P -B $driver frozen $key both 0 $dest old 1 compressed
& $P -B $driver final/candidate $key both 0 $dest new 1 compressed
& $P -B $driver tools/GHOST $key dense 0 $dest ref 1 compressed
```

The final positional argument applies to compressed arms. The dense driver forces dense factorization, in-memory residual storage and direct RHS solves. Automatic RHS compression is used for the compressed arms. Use global meshes, strict quality and condition estimation, auto execution options, 0 through 360 degrees inclusive, VV then HH, and batches of 256 and 105. Preserve standard fitting, the stock 1,024 cluster cutoff and mirror LU off. The research variant has its own internal row weighting. The seed offset is always zero. The driver records consecutive validation draws starting at 4,100,500. It stores the mesh and RHS identities, solution blocks, complex fields and scalar comparisons. Do not mix files from different operators in a solve. Only compare completed, identified outputs.

For the deliberate fit refusal, use the pinned [force driver](https://github.com/14cole/20261028_GRIM/blob/53fc0fd3f09dfef2336a00cf64a771f64c072363/research/g2d-0063/force/run.py) in the same style. This replaces only the nested fit call for the lifetime of the compressed child. The Windows observer applied the same exception before invoking the original entry point.

```powershell
$key = 'extreme'
$dest = "tile1/$key"
New-Item -ItemType Directory -Path $dest
& $P -B q/force/run.py final/candidate $key both 0 $dest bare 1 compressed
& $P -B q/force/run.py solve $key both 0 $dest solve 1 compressed
& $P -B q/force/run.py checked $key both 0 $dest checked 1 compressed
& $P -B base/run.py tools/GHOST $key dense 0 $dest ref 1 compressed
```

Use the same sequence without the solve-only row on `insert`, `shield` and `stack`. At four threads use `tile4`. The forced test is diagnostic. Keep the deliberate negative controls visible. A checked delivery still has to meet all three limits.

## Recovery and physics

Run the [recovery driver](https://github.com/14cole/20261028_GRIM/blob/53fc0fd3f09dfef2336a00cf64a771f64c072363/research/g2d-0063/recovery.py) after the matching 1-thread dense cases exist under `audits`. Use one fresh process with one thread per [injection row](results/injections.csv), creating the output parent beforehand. Start with `final/candidate`, then use `checked`. In each root the ordered modes are `plan cancel tear auto_dual bad nan auto_dense auto_bad projection clean fix fit reserve auto_tear`. Use `insert` except for `clean`, which uses `extreme`. Keep the driver's built-in choices of seed, RHS mode, automatic retries and memory budget. Example below assumes an empty destination.

```powershell
New-Item -ItemType Directory -Path fault-new/insert
& $P -B q/recovery.py final/candidate cancel insert fault-new/insert/cancel.json
```

A successful launcher exit can represent a correctly caught injected exception. Check the recorded error, cause, damage, admission, correction, reservation, projection, backend, warnings, quality and pass fields. For returned answers, retain all four RHS and solution pairs for independent replay. The kit itself checks fields against the existing dense file.

The supplementary bistatic check uses the frozen [physics driver](https://github.com/14cole/20261028_GRIM/blob/2285e103038fd2445e56b25652d153ebfe453f50/research/g2d-0061/physics.py). Use a separate directory for each compressed arm since the driver labels both as `both`. Run the dense arm first and supply a byte-identical copy of the corresponding dense grid to the other arm. Use `ref` with the GHOST root and `both` with frozen or final/candidate. Windows ran one case per fresh child through `evaluate`, saving the grid and RHS pairs for each arm. It used 24 incidences every 15 degrees and 360 observation angles. All were direct RHS solves with one thread, the global mesh and the same fixed validation seed sequence. See [physical checks](PHYSICS.md) for the separate series and reciprocity definitions.


## Timed runs and the two large checks

Timing begins only after ordinary and checked accuracy, the injection outcomes and physical checks are verified. Keep all intended negative controls and stop on a new missed target or unsafe resources. Run the exact `timing` rows in [sequence order](results/runs.csv), three adjacent pairs per case and thread count. Repeat the corresponding compressed commands above with the recorded tag instead of `old` or `new`. Keep the fourth driver argument at zero even on the second and third pairs. A tag starting with `time` disables numerical capture in the driver. Use a fresh process, separate output tree, empty temporary directory and unchanged thread settings. For example, the first two commands at one thread are

```powershell
$dest = 'timing1/extreme'
New-Item -ItemType Directory -Path $dest
& $P -B base/run.py frozen extreme both 0 $dest time0old 1 compressed
& $P -B base/run.py final/candidate extreme both 0 $dest time0new 1 compressed
```

A timing run must return the same scene, seed sequence, dimensions, factor-column count, backend and field digest as its matching instrumented run. Keep clean timing separate from direct dense comparison. Use [pairs](results/pairs.csv) to reconstruct each adjacent comparison and [timing identity](results/timing-identity.csv) to check those links.

Use `automatic` as the last argument for each large arm. Make a single timing pair at one thread using `timenew` then `timeold` for `wideinsert_16_2.5` and the reverse order for `wideember_8.2_2`. Use `auto/$key` for timing and `wide/$key` for separate instrumented rows tagged `new` or `old` in the same order. Confirm automatic selection in the output. Keep the 5 GiB budget.

For the large offline dense reference, adapt only the research driver pattern in [single.py](https://github.com/14cole/20261028_GRIM/blob/53fc0fd3f09dfef2336a00cf64a771f64c072363/research/g2d-0063/single.py) to a fresh Windows process per polarization and geometry. That Linux driver hardcodes one case, file layout and tags. Do not execute its Linux launcher on Windows.

1. Verify at least 7 GiB free for both physical RAM and system commit, then create a fresh four-thread child for VV. Re-evaluate admission independently for HH once VV has exited. Keep the normal 6 GiB dense budget and the same `automatic_options` as the source. Do not combine two resident reference operators.
2. Read the same generated specimen by key. Use the pinned stock `solve_monostatic_rcs_2d_single_polarization` with TE for VV and TM for HH. Set global P1, 256 batch width, strict quality, condition estimation, explicit dense factorization and RHS off. Use in-memory dense residuals for `wideinsert`. The original `wideember` VV memory request stopped before assembly with a 6.02 GiB forecast for the 6.00 GiB reservation. Preserve it as a refusal. For both `wideember` reference channels use the public `dense_residual_storage=disk` policy at the same 6 GiB. The Windows scratch directory must be on writable disk. Keep all of the solver’s spool capacity, buffer and memory checks live. No need to repeat the known in-memory refusal. Use the public execution scope with BLAS limits and compact samples.
3. Validate each mesh, original RHS and stored solution hash before comparing. Use the two matching `old` and `new` solution blocks from that polarization. The VV indices are 0 and 1, the HH indices are 2 and 3. In addition to the checks in the original driver, capture full errors per column and retain the original dense matrix, scaling and solution for independent block replay. Check all fields against that channel's own dense peak.
4. For a disk residual reference, verify the `ResidualSpool` object and direct LU. Capture the original matrix as consecutive little-endian complex128 rows in bounded 8 MiB chunks. Verify the byte count, digest it while copying, restore the original file offset and check the read-only mapping against that digest. Leave the stock spool lifecycle intact. The unmodified spool matrix product supplies the in-process residual.
5. Replay the original matrix by row bands, using a read-only mapped file and bounded temporary arrays. Recheck norms and block coverage. The change in multiplication order can affect final bits. Compare every threshold decision with the in-process dense check. Keep refusals, errors and partial coverage explicit.

## Rechecking or resuming

Verify the SHA-256 of every file listed in `SHA256SUMS`, relative to the evidence root. For numerics, group the [angle files](results/angles) by sequence and channel and use strict greater-than tests against the three stated limits. For CPU and memory match the sequence in [resources](results/resources.csv). See [data definitions](DATA.md) for reductions and what the evidence cannot reconstruct.

The private logs carry per-child input and output hashes and a previous-seal chain. When resuming on the original desktop verify the current assignment, matching source hashes, chain, complete output set and resource conditions before advancing to the first uncompleted row. Retain any stopped attempt separately. Never append a retry over a partial file. On a second machine start a new directory. Reproduce only the relevant complete groups, preserving the source and dense dependencies, before drawing local conclusions. The portable evidence contains identities and measurements. Rebuilding the dense operators, solution arrays and trial-specific temporary files requires running the trusted drivers again.
