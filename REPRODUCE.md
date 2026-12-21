# Reproduce G2D-0043

The evidence directory holds three stages of the same exploratory harness. Raw results are here for independent review. Read the code before running. Use a fresh scratch directory on a Linux x86-64 machine with the existing dependencies. Keep the original evidence checkout intact.

## Verify without solving

From the evidence root, verify checksums first, then recompute scores in a new directory. Use the same Python version for exact text comparison. The report tests use only the standard library. The math and driver-stub tests require NumPy and SciPy.

```bash
set -eu
sha256sum -c --quiet SHA256SUMS
here=$PWD
scratch=$(mktemp -d)
cp -R trial.json first second large "$scratch"
cd "$scratch"
python3 -B "$here/summarize.py"
for f in results.csv timed.csv summary.json; do cmp "$f" "$here/$f"; done
python3 -B "$here/test_report.py" -v
python3 -B "$here/test_local.py" -v
```

## Run the study

Use local git objects that include the pinned main tree and orchestration panel. REPO can be a different checkout from the evidence branch. Run single-file exports outside of any live product checkout. The Linux study used the library shipped in the pinned tree. No product patches. Ensure settings inherited from earlier experiments are absent. The research runner sets Linux BLAS and assembly to one thread. Each case runs in a fresh child process, sequentially. Expect minutes of CPU time and substantial scratch and memory use. The 5.5 GiB per-call admission allowance does not track the external research harness. Avoid running on a constrained or actively benchmarked machine.

```bash
set -eo pipefail
# Set REPO to a local path before this block. Reuse here and scratch above.
export G="$scratch/ghost" U="$scratch/panel"
mkdir "$G" "$U"
git -C "$REPO" archive 9031e3af37857db4cd78c330b57722d0f03885a4:tools/GHOST | tar xf - -C "$G"
git -C "$REPO" archive c0cee53da8b379a958a57bd0451ef3f9142f2ddd:orchestration/tools/portfolio | tar xf - -C "$U"
python3 -B "$here/replay.py" "$scratch/fresh"
cd "$scratch/fresh"
python3 -B "$here/test_report.py" -v
```

The exact sizes and order are in [summarize.py](summarize.py). The initial notch control is trial.json. The seven remaining first-stage cases are in first/. Stage two in second/ adds inverse block maps. The three larger cases in large/ also replay the two batches on the same factors with a fresh angular basis. Outputs are exclusive-create. If a run fails, keep its output directory, inspect the reason and resume individual missing cases with the appropriate script in a separate directory. For example, reproduce just the mixed sheet/body scale test using the same exports.

```bash
PYTHONPATH="$G:$U:$here" GHOST_2D_MIRROR_LU=0 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
python3 -B "$here/scale.py" bridge 3.7 "$scratch/one.json"
```

GHOST uses its pinned defaults including validation row selection. The study did not override its random validation stream. Random complex product probes use explicit fixed seeds. Compare field and residual metrics, timings, backend and ranks. New runs can vary in timing, acceptance and last digits. The scale script checks literal solution hashes between repeated and independently audited arms within one run. The scorer stops on mismatch. Preserve mismatches for diagnosis.

## Field guide

- [scene.py](scene.py) specifies geometry, panel-count multiplier, conventions and quality gate. [experiment.py](experiment.py), [both.py](both.py) and [scale.py](scale.py) are the actual runners as used. The Git revision of this evidence holds the proposed algorithms, independent of the assignment's earlier architecture-brief pin.
- `arms` reports measurements from one instrumented process per case. `bench` is additional probe work included in `seconds`. Stage counters can overlap and include repeated probes. `peak_to_date` includes all earlier work and retained audit arrays. Never use it for a paired process-memory comparison.
- `operators` and `maps` record the two channels in execution order. Timing units are seconds, sizes are bytes, and `calls` records transpose code and width. `times` holds six samples per width. `random` holds relative Frobenius differences on normal, transpose and adjoint products. `paired` holds the setup-inclusive runs with the solver's angular compression. The two channels are summed within each round before computing metrics.
- `batches` records maximum physical and row-scaled backward errors per batch and number exceeding either screen. `density` compares the entire solution block with the direct reference. Dense comparisons are `before`, `after` and `versus_dense` for main, nested and maps. Comparisons to main are `change` and `versus_standard`. `low` counts fields weaker than −80 dB relative to their channel peak.
- [nvidia_check.py](nvidia_check.py) is a separate, optional local inventory tool. It is never run by the benchmark. Only the mock and non-Windows paths were tested. Driver availability, device suitability and double-precision performance remain unknown.
