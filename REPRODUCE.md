# Reproduce G2D-0044 and G2D-0045

[Far integration](README.md) · [Numerical investigation](ACCURACY.md)

Use disposable Linux directories on a volume that supports loading shared libraries. Inspect the scripts and code first. No network is needed once the pinned Git objects and normal GHOST dependencies are available. Do not use optimized Python, which disables assertions. No solver binary, fresh credentials, remote execution service or installation is part of this kit.

## Check the measurements offline

Set REPO to a local Git checkout containing the commits below, E to this evidence root, and P to an existing absolute Python executable. Use an LF checkout. L is the immutable earlier experiment with the workloads, controls and matching code. SHA256SUMS covers the published artifacts other than itself.

```bash
set -euo pipefail
: "${REPO:?}" "${E:?}" "${P:?}"
cd "$E"
sha256sum -c --quiet SHA256SUMS
export S=$(mktemp -d)
export L="$S/prior" R="$S/solver" PANEL="$S/panel" TMPDIR="$S/tmp"
mkdir "$L" "$S/check" "$S/new" "$R" "$PANEL" "$TMPDIR"
git -C "$REPO" archive bce895a53b194a1de9f9cabfd733fa3157fd2eb2 | tar xf - -C "$L"
(cd "$L" && sha256sum -c --quiet SHA256SUMS)
cp *.py *.gz *.json "$S/check"
cd "$S/check"
"$P" -B results.py
"$P" -B verify.py
"$P" -B test_results.py
for f in timing rejected fits split micro challenge; do cmp "$f.csv" "$E/$f.csv"; done
```

These steps use the standard library. They verify the recorded observations, identities and summaries. The dense residuals and per-column exceedances are computed in the measurement processes. To repeat the contractions, regenerate the solutions below. The compact files retain digests, aggregates and batch counts in place of large arrays. Each gzip member is one JSON line. Read all members.

## Solver and hardware

Linux x86-64, Xeon Platinum 8573C, 16 GiB cgroup, four available CPUs, GCC 14.2, Python 3.13.5, NumPy 2.4.6 and SciPy 1.17.1. Use clean shell settings without inherited GHOST overrides. Allow enough space for temporary dense arrays and scratch. Run one lane at a time on smaller hosts and note the change. Use AVX-512F and DQ hardware for speed claims. Builds on other hosts may produce different binary hashes. The offline checks pin the actual measured binaries and exact prior work. Compare fresh builds separately whenever those identities differ. Keep the original results intact.

```bash
cd "$S/new"
cp "$E"/*.py "$E"/*.inc .
export PYTHONPATH="$PWD:$L:$PANEL" PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 GHOST_2D_MIRROR_LU=0
export G="$R/base" B0="$R/base/ghost_backend/twod/assembly/native"
mkdir "$G"
git -C "$REPO" archive 9031e3af37857db4cd78c330b57722d0f03885a4:tools/GHOST | tar xf - -C "$G"
git -C "$REPO" archive c0cee53da8b379a958a57bd0451ef3f9142f2ddd:orchestration/tools/portfolio | tar xf - -C "$PANEL"
sha256sum "$B0/libghost_far.so"
"$P" -B build.py "$B0" original wide fold unroll guard safe count
gcc -std=c99 -ffp-contract=off -O3 -DGHOST_NO_AVX -fPIC -shared "$B0/safe.c" -o "$B0/portable.so" -lm
"$P" -B native_check.py safe count portable
"$P" -B micro.py micro1.gz original wide
"$P" -B micro.py micro2.gz wide fold unroll
"$P" -B micro.py micro3.gz original fold guard
"$P" -B micro.py micro4.gz safe
```

The scratch builder only writes generated source and libraries beside the exported source. Safe is the corrected research binary. Count adds local instrumentation for a single-thread probe. Portable disables the existing AVX strip as well as this experiment. The first four prototypes are superseded. To reproduce the rejected timing control only, create a separate copy of base at R/trial, copy guard.so there over ghost_backend/twod/assembly/native/libghost_far.so and execute measure.py with lane numbers 0, 1 and 2, one process each. The original guard fails the lower table regression. Keep its files separate. The published rejected.csv is for diagnosis.

## Corrected candidate

Use a fresh R/trial here. Keep R/base as shipped. Run the standard suite from this disposable export with the test library loaded.

```bash
cp -R "$G" "$R/trial"
cp "$B0/safe.so" "$R/trial/ghost_backend/twod/assembly/native/libghost_far.so"
(cd "$R/trial" && "$P" -B scripts/check_twod_far_quadrature.py && "$P" -B -m unittest discover -s tests)
"$P" -B "$L/physical.py" "$R/trial" "$PWD/safe-series.json"
cmp safe-series.json "$L/base-series.json"
# Each lane alternates base and trial.

pids=()
for i in 0 1 2 3; do
    taskset -c "$i" "$P" -B fixed.py "$i" &
    pids+=("$!")
done
for pid in "${pids[@]}"; do wait "$pid"; done
taskset -c 0 "$P" -B repeat.py
CONFIRM=insert taskset -c 0 "$P" -B repeat.py
CONFIRM=ramp taskset -c 2 "$P" -B repeat.py
for c in notch10 magnet10 prism loose p2 insert backed ramp islands; do
    "$P" -B trace.py "$c" > "probe-$c.json"
done
"$P" -B -c 'import results, verify; results.timing(); verify.verify_blocks(); verify.confirm()'
```

Remap CPU IDs if needed. Each timed pair stays on its lane. This study started a lane once its earlier work finished. At most four single-core lanes shared the host. Initial guard trials, independent accuracy work and trace replays sometimes occupied other lanes. Absolute timings are host-dependent. Do not add microbenchmark percentages or compare absolute times across separate campaigns. The trace counts every unmasked panel pair entering the original native block loop. Points are q² per pair. A second call with counters compares all returned arrays, including fallback status, with main. This is a separate untimed check.

## Compression

Use the unmodified export G with its shipped library. The additional fit experiments are scoped to each child process. The commands below are sequential for clarity. In the experiment up to four single-thread workers ran concurrently, each on its own CPU. Each geometry kept all its modes and seeds in order on one CPU per file. Do not compare wall time between the extra and initial groups.

```bash
unset MORE SPLIT_CASE
for c in backed insert notch lip ramp prism islands loose shift contrast40 contrast; do
    "$P" -B fits.py "$c"
done
for c in contrast40 contrast; do MORE=1 "$P" -B fits.py "$c"; done
for c in backed insert contrast40 contrast; do SPLIT_CASE="$c" "$P" -B decompose.py; done
"$P" -B direct.py
"$P" -B correction.py
"$P" -B -c 'import results,verify; results.fits(True); verify.split(); verify.challenge()'
```

The 0041 solver driver fixes validation draws by repeat and checks the full monostatic angle and channel order. The compression experiment additionally varies fit seeds. Every dense reference has direct right-hand sides and a 4 GiB allowance. The decomposition measures the two residual contributions on independent replays using the same dense scaling. It verifies every right-hand side and solution digest against the original fit run before reporting. Rerunning a case requires a fresh output directory. Output capture uses exclusive creation for compressed logs.
