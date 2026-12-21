# Reproduce G2D-0051 on Linux

This is an isolated research kit. The branch contains no solver checkout, native binary, raw solutions or credentials. Use an empty working copy of this branch. Set REPO to a read-only clone of this repository that has both the pinned solver and the G2D-0050 evidence commit. Local hooks run only inside the child process.

## Check the archived results

Run `python3 -I -B verify.py` in the published tree before regenerating. This checks the inventory, digests, recorded numerical and physical comparisons, timings and reductions. It does not recompute a field from raw arrays. Use another clean copy to regenerate.

## Reference environment

Linux x86-64, Xeon Platinum 8573C virtualized, quota four CPU cores, 16 GiB memory limit, Python 3.13.5, NumPy 2.4.6, SciPy 1.17.1, GCC 14.2.0. Use the same preinstalled GHOST runtime with the Linux native libraries from the pinned source. No global installation or service is needed. Set P to the absolute path to the Python interpreter. Commands below use Bash, repository root as working directory, and logical CPUs 0 through 4 available for affinity. On other machines adjust the CPU ids while keeping separate cores. Budget at least 8 GiB scratch. Do not run on a host performing someone else's benchmarks.

```bash
set -euo pipefail
: "${P:?Set P to the Python interpreter}" "${REPO:?Set REPO to the pinned solver clone}"
export P PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
export GHOST_2D_MIRROR_LU=0
mkdir main local work
git -C "$REPO" archive 9031e3af37857db4cd78c330b57722d0f03885a4 tools/GHOST | tar -x -C main
git -C "$REPO" show 5f406a44b8b16bad78a5a83b045d41fa5391a842:results/rows.csv >work/rows.csv
bash build.sh
"$P" -B integrals.py
"$P" -B rescue.py work/rows.csv
for arm in base radial; do
    "$P" -B suite.py "$arm" >"tests-$arm.log" 2>&1
done
```

## Numerical runs

The solver and driver are trusted local source, independent of the task ledger. No command is obtained from a progress record. Run each group to completion. The lane loops below can also be executed concurrently within a group on a machine with the capacity. Run references before timed probes. The original study overlapped some independent validation jobs. Their durations are excluded from performance scoring.

```bash
for lane in 0 1 2; do bash base.sh "$lane"; done
for lane in 0 1 2 3; do bash panel.sh "$lane"; done
for lane in 0 1; do bash extra.sh "$lane"; done
bash weight.sh contrast40 contrast100 cyl384 cyl768
"$P" -B audit.py
for grid in 0 1; do "$P" -B physical.py "$grid"; done
"$P" -B smooth.py
"$P" -B bistatic.py
```

Each reference loads four solver batches and checks exact mesh, excitation and solution identities before multiplying the uncompressed matrix by each candidate solution. Forced compression here uses the pinned solver's usual fit. Only weight.py requests the existing weighted fit. No change to Automatic selection. Names in plan and extras are input identifiers for the benchmark only.

## Time and scale

```bash
bash bench.sh
bash supplement.sh
"$P" -B score.py
bash scale.sh
bash repeat.sh
"$P" -B archive.py
```

Each timing process reuses the exact audited input configuration and must match the corresponding audited field digest, backend, quality, RHS count, seeds and operator evidence. Subprocess wall includes launch, imports, solve, compact metadata and process shutdown. Solver time excludes the benchmark reader, output, JSON and comparison work. After the scale checks repeat.sh revisits the four replacement cases with two additional alternating pairs each. These sensitivity trials are tabulated separately. The four lanes are pinned. Each measures one process at a time, with a shared host and changing overlap as lanes finish. These are pair comparisons on the same CPU. Do not interpret sums as parallel makespan. Blocks of each mode finish before the next. For the original study the second smooth-boundary calculation ended 6.7 s after the first four Automatic pairs started. We retained those pairs with include=0 and repeated them in the same order after the other runs. The replacement indices are fixed in score.py. No other exclusions. Extra validation on otherwise idle CPUs near the end of the Automatic pass used separate cores within the machine quota. Larger cases run once per method, with solution capture, outside the timing score.

The suite and fresh-process check files use exclusive creation. For an interruption resume only missing whole groups in a new scratch directory with validated prerequisites. Inspect the corresponding .log for any failed process. Never mix results from different solver or candidate revisions. A changed host can change floating-point digests and timing, so re-audit locally. The outer compressed assembly timer is missing on some paths. Use the common hmatrix_assembly measurement throughout, as in score.py. Keep local solutions out of Git. To regenerate a comparable data set, compare the new results to the original by case, mode, family and metric. The published checksum inventory applies to the original files only.
