# Reproduce the Linux investigation

This evidence is pinned to G2D-0013. Use an isolated checkout on a private, local disk. Inspect the sources before use. Do not run commands from issues, task records or any other queue. No publication, desktop schedule, network calls or solver edits are part of the scripts. A native build matching the host and the normal GHOST dependencies are required. Python 3.11 or later is needed by the offline checker.

## Pins

| Input | Identity |
|---|---|
| Solver | [9031e3af37857db4cd78c330b57722d0f03885a4](https://github.com/14cole/20261028_GRIM/commit/9031e3af37857db4cd78c330b57722d0f03885a4) |
| Research inputs | [52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14](https://github.com/14cole/20261028_GRIM/tree/52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14/benchmarks/ghost-2d-interface-controls-9031e3af) |
| 01-qr-correction-recovery.patch | adc9357c1b5b7fb8abdc1903a0c15d20c5bae1977afca9c24756feb42fc9ba7c |
| 06-weighted-interface-correction.patch | 2576b11228b916c2c0af1af88c3c9a5ee226296468c025db4eecaf468fa2ca71 |
| Prior calibration study | [9297c412e911e7ac553978283a20c6708900c6ed](https://github.com/14cole/20261028_GRIM/tree/9297c412e911e7ac553978283a20c6708900c6ed/compression) |
| Linux far library | 10f6f02dee62f943f3375be99eb6631632d930c93fd25695ab8cdf3846f62155 |

On a clean copy of this evidence, run `python3 -B scripts/verify.py`. It checks the inventory, data digests, array dimensions, full-column audit reductions, field and phase calculations, per-channel summaries, forecasts joined by mesh hash, magnetic series and leaf coverage bounds. The coefficients of the dense and compressed solutions used to compute residuals were temporary. Rebuilding the residuals from scratch requires new solves. Read the refusal log separately. The verifier does not rerun rejected jobs.

## Prepare isolated sources

Set HERE to the absolute path of this evidence directory. Start from an independent repository clone that has both pinned objects. No active product worktree is needed. Set TMPDIR to a local volume with sufficient scratch for dense storage and all trial blocks. Allow several GiB per large case, inspect RAM and commit headroom first, and run serially on a performance host.

```sh
set -eu
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
unset PYTHONPATH BALANCE ALLOW STUDY_REPAIR STUDY_THREADS MEASURE
LAB=$(mktemp -d)
mkdir "$LAB/src" "$LAB/runs"
git archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -xf - -C "$LAB/src"
git archive 52650b6c398d8e6bc9a7c6f99eb3ad99bcd1db14 benchmarks/ghost-2d-interface-controls-9031e3af | tar -xf - -C "$LAB"
KIT="$LAB/benchmarks/ghost-2d-interface-controls-9031e3af"
cd "$LAB/src"
sha256sum "$KIT/01-qr-correction-recovery.patch" "$KIT/06-weighted-interface-correction.patch"
# Compare both values to the table before applying.
git -c core.autocrlf=false apply --whitespace=nowarn "$KIT/01-qr-correction-recovery.patch"
git -c core.autocrlf=false apply --whitespace=nowarn "$KIT/06-weighted-interface-correction.patch"
cd "$LAB"
python3 "$HERE/scripts/configure.py" "$LAB/src" "$LAB/trial2"
python3 "$HERE/scripts/prepare.py" "$LAB/trial2" "$LAB/repair_tree"
export TRIAL_TREE="$LAB/repair_tree"
cd "$LAB/runs"
```

The second copy adds the exchange hook, inactive outside move and extra. Runs used trial2 for the survey, series, cross, margin and layout. Runs involving exchanges and the portable checks used repair_tree. The runner removes inherited GHOST options. Study switches exist only in these isolated source copies and subprocesses. No new product settings. The small portability edits add private Windows process counters through psutil, reject duplicate labels and return nonzero if any child failed. The original survey runner continued with surviving cells. Both preserve valid comparisons when a cell is refused.

## Replication

Every jobs folder includes spec.json containing the exact argument vector following battery.py. Inspect a spec, then supply its fields as separate arguments. Do not pass untrusted records to the shell. Choose a new alphanumeric label to retry. No existing output directory is reused. Examples for the three most diagnostic tests follow.

```sh
python3 "$HERE/scripts/battery.py" near petal_850_800 old,43,2245 new,43,2245 new,67,4177 new,101,7799
python3 "$HERE/scripts/battery.py" cross petal_850_800 guard,43,2245 quarter,43,2245 new,43,4177 new,43,7799 new,67,2245 new,67,7799 new,101,2245 new,101,4177
python3 "$HERE/scripts/battery.py" pocket speck_730_2560 new,43,2245 move,43,2245 pad,43,2245 extra,43,2245
```

For each mesh the program creates fresh compressed processes, then one dense LU process with angular reconstruction disabled. The dense process checks each mesh, polarisation, sample ordering and RHS block digest. The two 256 + 105 column groups use 361 angles including the duplicate physical direction at 360 degrees. It multiplies every delivered coefficient block by the dense operator, computes both backward errors and separates the retained residual and operator difference. The same-mesh check includes direct flux differences. No mirroring. The quality gate is recorded with strict exception throwing disabled to retain all counterexamples. The solver's own compression and correction refusals remain active.

Each matrix trial uses one thread unless STUDY_THREADS is explicitly 4. The repeated checks in smoke1 and smoke4 use mag_1100_320. The Linux RSS number is process high water, and the solve wall timer includes instrumentation and temporary writes. Dense timing includes the audit over multiple candidates. Do not compare it to compressed timing. Each scorecard request count represents a paired-target query once. The console prints the two-target sum. Storage is summed over both retained operators. The operator ratio compares the larger one to the per-operator forecast. Inverse rank ratio is a rank comparison, never a RAM forecast.

Use an empty folder for layout.py and pass the trial root followed by the desired case names from layout/. It stops before operator assembly. forecast.py takes the case names only, starts each model afresh, and checks that planned coordinates and support radii equal those supplied for both targets' common tree. It also records the 65-row budget for speck_730_2560. modal.py takes the jobs directory and prints the magnetic series comparison. rollup.py takes the evidence root and prints the scorecard. Keep any regenerated outputs outside this archive.

## Desktop controls

Use the pinned Windows binaries in the solver archive, verify the relevant manifest and confirm native usage. Use a locally approved interpreter with NumPy, SciPy and psutil. Prefer binary-safe Git archive output to a tar file, then extract with tar.exe in a fresh directory. Avoid PowerShell text pipelines for binary archives. Use the equivalent absolute paths and set TRIAL_TREE, TEMP and TMP through the local process environment. Capture parent and children externally for private commit and working set. Peak pagefile is a process counter and does not replace system commit measurements. No scheduling or credential change is required. Follow [review sequencing](HANDOFF.md) before requesting desktop time.
