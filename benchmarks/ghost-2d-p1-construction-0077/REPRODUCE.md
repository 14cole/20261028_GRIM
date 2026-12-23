# Reproduce G2D-0077

Use an isolated Linux checkout of this evidence directory with the solver test dependencies. Run from the directory containing this file. The published verification only needs standard Python. Do full reruns in a fresh copy because raw trials are write-once. Keep the published inventory separate. No overlay or solver installation is needed.

## Offline check

```bash
python3 -I verify.py
```

## Fresh study

Test environment on Linux x86-64 used Python 3.13, NumPy 2.4.6, SciPy 1.17.1, GCC 14.2, GNU binutils and four logical CPUs. For CPU sets other than 0–3, adjust the local taskset lists while keeping each comparison on the same CPU. Use an otherwise idle machine. Clear solver experiment overrides before running.

```bash
set -eu
export P=$(command -v python3)
export OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 OMP_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
export PYTHONDONTWRITEBYTECODE=1
R=bd2e6563600aaa0f3db27dfc3a260e74fa3f165f
A=474bf99d6d0fefec72d5488ce3093065fc3bed34
B=79a20e3cfe59d23d53ec8cabf4fad66f2d7fe26d
git fetch origin "$R" "$A" "$B"
t=$(mktemp -d)
git worktree add --detach "$t/control" "$R"
git worktree add --detach "$t/prior" "$A"
git worktree add --detach "$t/candidate" "$B"
ln -s "$t/control/tools/GHOST" rc1
ln -s "$t/prior/tools/GHOST" stock
ln -s "$t/candidate/tools/GHOST" rc
mkdir logs data
mv q/results q/published
mkdir q/results
"$P" q/manifest.py
bash launch audit 3
bash q/batch.sh
for lane in 0 3; do taskset -c "$lane" "$P" q/repeat.py "$lane" >"logs/repeat$lane" & done
wait
bash q/checks.sh
bash q/variants.sh
bash q/compat.sh >logs/compat 2>&1
bash q/safety.sh >logs/safety 2>&1
bash q/safety.sh -DGHOST_NO_AVX >>logs/safety 2>&1
"$P" q/differential.py >logs/diff
bash q/subset.sh
taskset -c 0-3 "$P" q/threads.py >logs/multi
"$P" q/report77.py
"$P" q/auxiliary.py
```

Inspect logs for failures and verify the unit test summary in logs/suite. The benchmark driver stores a cost record only on success. The collector asserts the number of successful records and matching inputs. q/checks.sh runs independent accuracy jobs in parallel. On smaller hosts run its four groups sequentially, or reduce concurrency. Numerical checks are separate from speed trials. The two additional scale pairs ran as each of the first two lanes became free in the original campaign. They can be run at the end instead. The sanitizer checks require the compiler's ASan and UBSan runtimes. The no-AVX build disables the AVX strips. FMA multiplication is still feature checked in the product. The ablation directory wave is a throwaway copy with only the seven-point vector path disabled in the translation unit. Its manifest intentionally belongs to the unmodified candidate. Verify the official binaries only in rc. No change is necessary in the source repository.

## Labels and methods

* rc1 is the original RC1. stock and the internal audit label main both refer to G2D-0074. rc is G2D-0077. The branch named main is outside the comparison. Each trial records its arm explicitly. A filename such as rc1.json in a trial folder means arm rc, repetition 1.
* challenge/shapes.py and challenge/portfolio.py define the family, frequency, panel overrides and polynomial degree. Fixtures use metre and inch units as declared. Use exactly these definitions on both arms. The panel names beginning with big1 use the same shape and material at increased specified segmentation. The bridge example comes from the product geometry tree.
* 361 angles from 0 through 360 degrees, both co-polarizations. The main audit checks both compressed solutions against an independently assembled same-mesh dense solve with angular compression off. It hashes scene, mesh, excitation, solution and exported complex field arrays. It recomputes physical and equilibrated errors using the dense operator and all rows. See challenge/run.py. Reference fields use the prior revision to avoid validating a changed kernel against itself.
* q/drive.py performs fresh compressed solves under the strict gate. Fixed seed streams isolate implementation differences. Trials record field digests and memory including process high-water RSS. These are single-frequency jobs. Costs include child startup, solver imports, solving and serialization. The solver timer includes its own execution context. Do not add nested profile stages together. Medians are taken within each case and arm, then summed. Timings in audit.csv include instrumentation and have no performance interpretation.
* Rebuild the Linux far library with gcc -O3 -std=c99 -ffp-contract=off -fPIC -shared far.c -o libghost_far.so -lm in a disposable native source directory. Rebuild the Windows DLL with Zig 0.13.0 cc -target x86_64-windows-gnu -march=x86_64 -O3 -ffp-contract=off -std=c99 -shared -s far.c -o ghost_far.dll -lm and normalize the COFF timestamp to zero as in the repository recipe. Use the exact committed files for cross-platform work. Run native Windows tests separately.

## Compatibility checks and compact tables

The fallback trials activate diagnostic paths in disposable processes.

The four-thread audits can run in parallel with the other accuracy jobs. Keep the timed jobs separate. q/auxiliary.py records the numerical compatibility comparisons and the paired deltas. The two numerical arms use identical global mesh settings with specified panel counts, so frequencies do not determine all panel counts by themselves. For the four dark-field cases, challenge/points contains fixed search centers with perturbation scales. The fields are independently recomputed at every probe. Only aggregate results, inputs and fingerprints are published. The raw complex matrices, solution blocks, compiled controls and scratch worktrees are excluded.

An exit code from a launcher alone does not certify success. Check for failures in logs and data, validate row counts in the collector and inspect any limit violation. The published offline verifier checks the original inventory. On reruns use a fresh copy of that verifier with the inventory rebuilt for your own results.
