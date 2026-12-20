# Reproducing the experiment

[Overview](README.md) · [Methods](METHODS.md) · [Review notes](REVIEW.md)

## Offline verification

Use a clean checkout of this evidence branch. No solver is required to check the inventory and arithmetic.

```bash
sha256sum -c --quiet SHA256SUMS.txt
python3 -IB src/check.py
```

The verifier recomputes summary arithmetic, per-frequency coverage, scheduled core and memory accounting, and numerical counts from compact records. It cannot independently regenerate fields, timings or physical references. For that, run the experiments below.

## Fresh Linux replay

Use an existing repository containing commit `9031e3af37857db4cd78c330b57722d0f03885a4`, a four-core Linux machine with 16 GiB of available memory, Git, Bash, a C99 compiler and the GHOST Python dependencies. This run used CPython 3.13.5, NumPy 2.4.6, SciPy 1.17.1, GCC 14.2.0 and an Intel Xeon Platinum 8573C. The Linux harness reads the process tree from procfs. Allow several GiB of scratch space for the dense checks and temporary solution captures. Start with a fresh shell without experimental GHOST environment settings. The interpreter path, source repository and disposable build directory must be absolute paths. Keep the build directory on an executable filesystem outside a Git working tree.

Set `REPO` to the local product repository and `P` to the full path of the Python executable. Run these commands from the evidence checkout. Only source and fixtures are copied into the fresh run. The source exports are independent and do not switch the product checkout. The native builds replace libraries **in scratch only**.

```bash
set -euo pipefail
export REPO P
: "${REPO:?}" "${P:?}"
export R=$(mktemp -d)
mkdir "$R/replay"
cp -R src fixtures native-p1.patch "$R/replay/"
cd "$R/replay"
source src/prepare.sh

# First pair, four arms on the material geometries, reverse pair, integrated native alone
bash src/air.sh both main
bash src/materials.sh
bash src/air.sh native  # Repeats the 13.68 GiB magnetic controls before the final three airfoil runs

# Untimed verification
"$P" -IB src/smoke.py "$BASE" "$L" >bench/smoke.jsonl
bash src/qualification.sh
"$P" -B src/challenge.py
"$P" -B src/coat10.py
G="$L" PYTHONPATH="$L:$PWD/src" "$P" -B src/paired.py

# Summaries
"$P" -B src/report.py
"$P" -IB src/diagnostics.py
"$P" -IB src/timeline.py
"$P" -IB src/check.py | tee tables/checks.txt
```

During the original run the smoke test and the high-contrast controls overlapped the untimed qualification. The commands above separate them to simplify diagnosis. Each timed sweep uses a new interpreter. Run them one at a time. Do not run with Python assertions disabled. The comparison includes retries, changes in backend, planner time and worker startup inside `run_fresh`. Fresh interpreter import time, input reading, result file exports and UI activity are excluded.

### Recovery

Each finished cell produces `raw/CASE-ARM.json`, a complex field array and a sample trace. The launchers refuse to replace a JSON record. A failed process may leave a partial record. Keep it with its log in a separate directory before retrying the missing cell. Examples follow.

```bash
bash src/air.sh single main2
bash src/air.sh single both2
bash src/materials.sh pair native2
CANDIDATE="$B" "$P" -B src/replay.py pair
"$P" -B src/air_reference.py 3
```

Run qualification after completing every timed cell. The suite log is intentionally protected against replacement. Review the per-case logs under the disposable build directory on failure. The published compact records do not contain generated field arrays or dense matrices. Per-host grants, random validation samples, allocator history, compiler behavior and parallel timings may differ. Investigate differences rather than tuning gates to force a match.

## Candidate isolation

The native patch changes four source files. It carries neither a binary nor a release manifest. Apply to a **fresh disposable product export** at the pinned revision. From a repository root use `git -c core.autocrlf=false apply --check` with the absolute patch path, then the same command without `--check`. The path strip count in [patch_check.py](src/patch_check.py) is only for a standalone copy of the contents of `tools/GHOST`. The scheduler is a separate experiment. Apply [build.py](src/build.py), [reserve.py](src/reserve.py) and [floor.py](src/floor.py), in that order, to another disposable copy as shown in [prepare.sh](src/prepare.sh).

| Scratch variable | Source |
|---|---|
| BASE | Original main |
| F | Early separate library, used as a source control |
| Q | Early separate library plus scheduler |
| Y | Scheduler alone |
| L | Integrated near library |
| B | Integrated near library plus scheduler |

[Source and library hashes](bench/source-hashes.json) identify the tested copies. The comparison checks scheduler source equality between Y, Q and B, original scheduling in F and L, and equality of the four integrated source files between the distributed patch, L and B.

## Native Windows cross-check for a future isolated run

This is a proposed procedure. No Windows runs are claimed. Use an existing compatible compiler and the standard GHOST dependencies, with two disposable exports at the pinned revision. Apply only the native patch to the second export. From the kit, set `BASE` and `G` to the absolute original and candidate `tools/GHOST` paths respectively. Use PowerShell.

```powershell
python -IB src/compile.py $env:G
if ($LASTEXITCODE -ne 0) { throw "Native build failed" }
foreach ($mode in 'compiled','older','missing','disabled') {
    python -IB src/parity.py $mode
    if ($LASTEXITCODE -ne 0) { throw "Parity failed for $mode" }
}
python -IB src/smoke.py $env:BASE $env:G
if ($LASTEXITCODE -ne 0) { throw "Solve comparison failed" }
```

Verify that both candidate counters are positive and that the candidate DLL differs from the baseline. Do not accept a Python fallback as native validation. The Linux profilers depend on procfs. Windows sweep timing needs native working-set and committed-memory telemetry, the same simultaneous worker accounting, and a quiet desktop. No installed solver or desktop service should be changed.
