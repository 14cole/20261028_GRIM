# Separating the dynamic curl from ordinary assembly

The [low-frequency transmission](../METHOD.md#low-frequency-transmission) algorithm needs the radial derivative of a Green function with its static part removed. A first implementation switched functions inside the same compilation unit. The second compiles two versions of the shared integrands and calls a separate scalar entry point only for the new operation. Compare both with the ordinary kernel from `1a37856`. All three use Zig 0.13.0.

Linux x64, AMD EPYC 9V74 80-Core Processor, one worker, one BLAS thread, other jobs running. NumPy 2.3.5, SciPy 1.17.0. Use 128 uniformly selected rows from the first axial group on the finned body at 3 GHz, survey quality. Use metal or an opaque load with two currents. Warm each kernel once, then measure both in alternating order for four pairs per process. Wall and CPU columns are medians in seconds for the entire submatrix. Peak RSS includes both libraries and both complex double results. Give the worst matrix error over the four trials relative to the previous kernel in Frobenius norm. These comparisons use no factorization.

| candidate | body | currents | previous wall | new wall | previous CPU | new CPU | CPU ratio | peak MiB | error |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| branch | pec | 24744 | 7.128 | 8.547 | 2.579 | 3.327 | 1.290 | 264.6 | 0 |
| branch | loaded | 49488 | 24.238 | 29.488 | 6.239 | 6.082 | 0.975 | 446.6 | 0 |
| separate | pec | 24744 | 11.575 | 3.438 | 2.562 | 2.509 | 0.979 | 264.8 | 0 |
| separate | loaded | 49488 | 20.665 | 34.603 | 4.930 | 4.928 | 0.999 | 446.6 | 0 |

The shared branch slowed the PEC pilot. Scheduling and clocks can move a short trial in either direction. The stronger check compares the raw `.text` section of the ordinary Linux object on either side of the split. All 107,126 bytes match. This excludes link addresses and does not imply a cycle count. Keep the separate version.

Ordinary object code SHA-256 `e06864c1a3c10bb9123df924609e4dc493c45e1c8aab0efeeadffc710ae416d5`. See [the prototype records](remainder_panels.jsonl) and [the second run](remainder_retest.jsonl) for all individual samples and the linked shared library hashes.

## Repeat in the tool directory

Use a checkout containing `1a37856`, Zig on PATH and GNU objcopy. The earlier C implementation for comparison is reconstructed in a temporary directory.

```sh
mkdir -p scratch/gradient_control
git archive 1059fb6 -- fullwave | tar -xf - -C scratch/gradient_control
export PYTHONPATH="$PWD/scratch/gradient_control:$PWD"
git show 1a37856:tools/FULL_WAVE/fullwave/lib/wave.so >scratch/wave-prior.so
python -m checks.remainder_build --combined
python -m checks.remainder_build >results/remainder_object.jsonl
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
for k in pec loaded; do
  nice -n 19 python -P -m checks.remainder_panels "$k" --combined || exit
done >results/remainder_panels.jsonl
for k in pec loaded; do
  nice -n 19 python -P -m checks.remainder_panels "$k" || exit
done >results/remainder_retest.jsonl
unset PYTHONPATH
python -m checks.remainder_report
```
