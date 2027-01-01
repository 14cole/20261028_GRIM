# Reusing a checked volume response

Continue [the independent-direction experiment](MOMENTS.md) on the same five physical tests. Without turns off just the direction basis and keeps the frequency prediction. Release checks each proposed current with a fresh FFT. These two controls use the same boundary reconstruction and symmetry rules.

For each selected direction retain both the solved current uᵢ and its final, independently evaluated left side A uᵢ. For the same polar component, combine each array using the direction weights cᵢ. The residual of the combined current in exact arithmetic is

```text
r = Σ cᵢ (A uᵢ) − b(actual direction).
```

Compare to the actual sampled right side, including contrast, translation and cell averages. Add an allowance for roundoff. The zero-padding and restriction have norm one and the normalized Fourier axes are unitary. For q components each multiplier block has norm at most q times the largest absolute entry in the symbol. The material blocks have norm at most three times their largest entry. The mean update C over n active cells contributes at most n ‖C‖F. With padded point count N, pivot count p and double machine epsilon ε, test

```text
L = 1 + 3 max|χ| (q max|symbol| + n ‖C‖F)
g = 256 ε (16 + p + log₂ N) L Σ |cᵢ| ‖uᵢ‖₂
(‖r‖₂ + g) / ‖b‖₂ < 0.95 tolerance.
```

The scale L bounds the operator in exact arithmetic. The multiplier in g is a tested margin, with no formal roundoff guarantee for every BLAS and FFT implementation. Allcheck compares **every** proposal to a fresh product. Images checks the first eligible proposal of each polarization in each batch and every sixteenth thereafter. Both pilots also check every proposal outside the threshold. Compare the largest discrepancy of an explicit and combined image divided by the corresponding g. The script rejects a ratio above one, a failed explicit residual among accepted proposals or a peak-normalized complex change above 1e−11 relative to release.

Stride and transfer use the newer [strided scheduler](RAYS.md). Stride disables the cached images. Transfer uses the public defaults, with a separate allowance in the memory plan and an automatic retry if a check fails. Require agreement between these two within 1e−11 of peak. In the production variant, retain the first direct product on a failed guess for GMRES, so the same seed never needs a duplicate FFT.

Linux x64, AMD EPYC 9V74 80-Core Processor, shared four-core quota with competing jobs. One low-priority worker and one BLAS thread. Fresh process per row. Image MiB is the largest additional pivot array. Peak MiB is process RSS. Product count and its CPU seconds cover FFT convolutions. Total wall and CPU seconds cover the solve. Give the largest reported residual and the number of frequencies with alerts.

| case | run | proposed | eligible | direct | ratio | image MiB | products | product CPU s | residual | alerts | wall s | CPU s | peak MiB |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| coarse | without | 0 | 0 | 0 | 0 | 0.00 | 3,038 | 8.257 | 7.65e-09 | 24 | 70.790 | 13.302 | 91.5 |
| coarse | release | 0 | 0 | 0 | 0 | 0.00 | 2,100 | 9.753 | 1.01e-08 | 24 | 98.024 | 15.443 | 92.3 |
| coarse | allcheck | 1,728 | 1,728 | 1,728 | 4.53e-06 | 0.46 | 2,100 | 8.471 | 1.01e-08 | 24 | 61.773 | 14.337 | 95.2 |
| coarse | images | 1,728 | 1,728 | 144 | 3.13e-06 | 0.46 | 516 | 2.102 | 1.01e-08 | 24 | 45.242 | 6.186 | 96.1 |
| coarse | stride | 1,728 | 0 | 0 | 0 | 0.00 | 2,100 | 7.118 | 1.01e-08 | 24 | 42.482 | 12.218 | 92.2 |
| coarse | transfer | 1,728 | 1,728 | 144 | 3.13e-06 | 0.46 | 516 | 1.726 | 1.01e-08 | 24 | 24.003 | 5.169 | 93.1 |
| auto | without | 0 | 0 | 0 | 0 | 0.00 | 6,186 | 306.486 | 2e-08 | 24 | 1298.211 | 346.251 | 257.8 |
| auto | release | 0 | 0 | 0 | 0 | 0.00 | 4,726 | 281.059 | 2e-08 | 24 | 1177.289 | 317.483 | 267.6 |
| auto | allcheck | 3,456 | 3,184 | 3,456 | 4.15e-06 | 6.20 | 4,899 | 284.977 | 2e-08 | 24 | 1333.425 | 326.633 | 303.6 |
| auto | images | 3,456 | 3,184 | 513 | 3.98e-06 | 6.20 | 1,956 | 136.688 | 2e-08 | 24 | 721.081 | 170.549 | 301.1 |
| auto | stride | 3,456 | 0 | 0 | 0 | 0.00 | 4,726 | 257.289 | 2e-08 | 24 | 1171.003 | 292.844 | 265.1 |
| auto | transfer | 3,456 | 3,184 | 513 | 3.98e-06 | 6.20 | 1,783 | 120.266 | 2e-08 | 24 | 487.857 | 153.267 | 273.9 |
| turn | without | 0 | 0 | 0 | 0 | 0.00 | 18,970 | 44.293 | 1.62e-08 | 6 | 318.619 | 65.525 | 91.7 |
| turn | release | 0 | 0 | 0 | 0 | 0.00 | 15,266 | 26.863 | 1.62e-08 | 6 | 107.391 | 39.966 | 91.9 |
| turn | allcheck | 380 | 380 | 380 | 2.22e-06 | 1.42 | 15,266 | 25.346 | 1.62e-08 | 6 | 94.077 | 38.042 | 94.4 |
| turn | images | 380 | 380 | 26 | 1.64e-06 | 1.42 | 14,912 | 32.029 | 1.64e-08 | 6 | 215.276 | 48.693 | 94.2 |
| turn | stride | 1,288 | 0 | 0 | 0 | 0.00 | 3,462 | 7.462 | 1.62e-08 | 6 | 127.363 | 13.085 | 92.9 |
| turn | transfer | 1,288 | 1,288 | 98 | 3.19e-06 | 1.42 | 2,272 | 5.010 | 1.64e-08 | 6 | 59.536 | 9.696 | 93.6 |
| small | without | 0 | 0 | 0 | 0 | 0.00 | 2,784 | 4.462 | 1.93e-08 | 6 | 26.870 | 8.055 | 75.5 |
| small | release | 0 | 0 | 0 | 0 | 0.00 | 2,240 | 2.113 | 1.93e-08 | 6 | 10.919 | 4.447 | 75.9 |
| small | allcheck | 48 | 48 | 48 | 5.54e-06 | 0.56 | 2,240 | 2.595 | 1.93e-08 | 6 | 20.697 | 4.564 | 76.2 |
| small | images | 48 | 48 | 6 | 4.61e-06 | 0.56 | 2,198 | 1.786 | 1.93e-08 | 6 | 6.627 | 3.320 | 76.2 |
| small | stride | 48 | 0 | 0 | 0 | 0.00 | 2,240 | 3.213 | 1.93e-08 | 6 | 17.013 | 5.935 | 75.9 |
| small | transfer | 48 | 48 | 6 | 4.61e-06 | 0.56 | 2,198 | 1.404 | 1.93e-08 | 6 | 3.863 | 2.687 | 75.7 |
| outer | without | 0 | 0 | 0 | 0 | 0.00 | 4,506 | 6.321 | 1.75e-08 | 6 | 57.811 | 11.694 | 75.4 |
| outer | release | 0 | 0 | 0 | 0 | 0.00 | 4,506 | 4.263 | 1.75e-08 | 6 | 33.790 | 8.449 | 75.4 |
| outer | allcheck | 0 | 0 | 0 | 0 | 0.00 | 4,506 | 3.966 | 1.75e-08 | 6 | 27.960 | 7.373 | 75.4 |
| outer | images | 0 | 0 | 0 | 0 | 0.00 | 4,506 | 5.720 | 1.75e-08 | 6 | 68.688 | 10.335 | 75.6 |
| outer | stride | 0 | 0 | 0 | 0 | 0.00 | 4,506 | 6.116 | 1.75e-08 | 6 | 22.804 | 11.260 | 75.6 |
| outer | transfer | 0 | 0 | 0 | 0 | 0.00 | 4,506 | 6.795 | 1.75e-08 | 6 | 49.617 | 12.836 | 75.7 |

## Accuracy

For the automatic case include direct coarse and fine grids and the returned field. Use a separate peak at each frequency across all four channels. Report absolute dB maxima and counts above 3 dB through −40 dB and on weaker finite controls. Below 1e−12 of peak show leakage in meters. ΔF is largest complex error relative to peak. The change columns compare to without. Keep [the complex fields](projected_responses.npz) and [the misses](response_misses.csv) above 1 dB or with a change over 0.05 dB. A scalar string in the NPZ points to a bit-identical array in the same file. Across the paired tests 21 of 21 complex grids are byte-identical.

| case | run | grid | main | weak | main % in 1 dB | worst dB | >3 | leak m | ΔF | change dB | ΔF change |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| coarse | without | result | 34,416 | 144 | 97.768 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 0/0 | 0 |
| coarse | release | result | 34,416 | 144 | 97.768 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 1.3256e-06/6.677e-07 | 1.118e-09 |
| coarse | allcheck | result | 34,416 | 144 | 97.768 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 1.3256e-06/6.677e-07 | 1.118e-09 |
| coarse | images | result | 34,416 | 144 | 97.768 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 1.3256e-06/6.677e-07 | 1.118e-09 |
| coarse | stride | result | 34,416 | 144 | 97.768 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 1.3256e-06/6.677e-07 | 1.118e-09 |
| coarse | transfer | result | 34,416 | 144 | 97.768 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 1.3256e-06/6.677e-07 | 1.118e-09 |
| auto | without | base | 34,416 | 144 | 98.884 | 3.1217/5.6845 | 48/96 | 0 | 0.006635 | 0/0 | 0 |
| auto | without | fine | 34,416 | 144 | 99.582 | 1.7048/3.3548 | 0/48 | 0 | 0.007404 | 0/0 | 0 |
| auto | without | result | 34,416 | 144 | 100.000 | 0.28516/0.50998 | 0/0 | 0 | 0.008849 | 0/0 | 0 |
| auto | release | base | 34,416 | 144 | 98.884 | 3.1217/5.6845 | 48/96 | 0 | 0.006635 | 6.8471e-07/6.9277e-07 | 1.759e-09 |
| auto | release | fine | 34,416 | 144 | 99.582 | 1.7048/3.3548 | 0/48 | 0 | 0.007404 | 2.3949e-06/2.7482e-06 | 4.417e-09 |
| auto | release | result | 34,416 | 144 | 100.000 | 0.28516/0.50998 | 0/0 | 0 | 0.008849 | 4.2296e-06/4.8713e-06 | 1.302e-08 |
| auto | allcheck | base | 34,416 | 144 | 98.884 | 3.1217/5.6845 | 48/96 | 0 | 0.006635 | 6.8471e-07/6.9277e-07 | 1.759e-09 |
| auto | allcheck | fine | 34,416 | 144 | 99.582 | 1.7048/3.3548 | 0/48 | 0 | 0.007404 | 2.3949e-06/2.7482e-06 | 4.417e-09 |
| auto | allcheck | result | 34,416 | 144 | 100.000 | 0.28516/0.50998 | 0/0 | 0 | 0.008849 | 4.2296e-06/4.8713e-06 | 1.302e-08 |
| auto | images | base | 34,416 | 144 | 98.884 | 3.1217/5.6845 | 48/96 | 0 | 0.006635 | 6.8471e-07/6.9277e-07 | 1.759e-09 |
| auto | images | fine | 34,416 | 144 | 99.582 | 1.7048/3.3548 | 0/48 | 0 | 0.007404 | 2.3949e-06/2.7482e-06 | 4.417e-09 |
| auto | images | result | 34,416 | 144 | 100.000 | 0.28516/0.50998 | 0/0 | 0 | 0.008849 | 4.2296e-06/4.8713e-06 | 1.302e-08 |
| auto | stride | base | 34,416 | 144 | 98.884 | 3.1217/5.6845 | 48/96 | 0 | 0.006635 | 6.8471e-07/6.9277e-07 | 1.759e-09 |
| auto | stride | fine | 34,416 | 144 | 99.582 | 1.7048/3.3548 | 0/48 | 0 | 0.007404 | 2.3949e-06/2.7482e-06 | 4.417e-09 |
| auto | stride | result | 34,416 | 144 | 100.000 | 0.28516/0.50998 | 0/0 | 0 | 0.008849 | 4.2296e-06/4.8713e-06 | 1.302e-08 |
| auto | transfer | base | 34,416 | 144 | 98.884 | 3.1217/5.6845 | 48/96 | 0 | 0.006635 | 6.8471e-07/6.9277e-07 | 1.759e-09 |
| auto | transfer | fine | 34,416 | 144 | 99.582 | 1.7048/3.3548 | 0/48 | 0 | 0.007404 | 2.3949e-06/2.7482e-06 | 4.417e-09 |
| auto | transfer | result | 34,416 | 144 | 100.000 | 0.28516/0.50998 | 0/0 | 0 | 0.008849 | 4.2296e-06/4.8713e-06 | 1.302e-08 |
| turn | without | result | 8,640 | 0 | 100.000 | 0.11164/– | 0/0 | 4.734e-06 | 0.01277 | 0/– | 0 |
| turn | release | result | 8,640 | 0 | 100.000 | 0.11164/– | 0/0 | 4.734e-06 | 0.01277 | 1.1584e-09/– | 1.886e-10 |
| turn | allcheck | result | 8,640 | 0 | 100.000 | 0.11164/– | 0/0 | 4.734e-06 | 0.01277 | 1.1584e-09/– | 1.886e-10 |
| turn | images | result | 8,640 | 0 | 100.000 | 0.11164/– | 0/0 | 4.734e-06 | 0.01277 | 1.1584e-09/– | 1.886e-10 |
| turn | stride | result | 8,640 | 0 | 100.000 | 0.11164/– | 0/0 | 4.734e-06 | 0.01277 | 2.8835e-08/– | 5.203e-09 |
| turn | transfer | result | 8,640 | 0 | 100.000 | 0.11164/– | 0/0 | 4.734e-06 | 0.01277 | 2.8835e-08/– | 5.203e-09 |
| small | without | result | 17,280 | 0 | 100.000 | 0.057069/– | 0/0 | 3.969e-09 | 0.006552 | 0/– | 0 |
| small | release | result | 17,280 | 0 | 100.000 | 0.057069/– | 0/0 | 3.969e-09 | 0.006552 | 3.7311e-10/– | 4.699e-11 |
| small | allcheck | result | 17,280 | 0 | 100.000 | 0.057069/– | 0/0 | 3.969e-09 | 0.006552 | 3.7311e-10/– | 4.699e-11 |
| small | images | result | 17,280 | 0 | 100.000 | 0.057069/– | 0/0 | 3.969e-09 | 0.006552 | 3.7311e-10/– | 4.699e-11 |
| small | stride | result | 17,280 | 0 | 100.000 | 0.057069/– | 0/0 | 3.969e-09 | 0.006552 | 3.7311e-10/– | 4.699e-11 |
| small | transfer | result | 17,280 | 0 | 100.000 | 0.057069/– | 0/0 | 3.969e-09 | 0.006552 | 3.7311e-10/– | 4.699e-11 |
| outer | without | result | 4,320 | 0 | 100.000 | 0.99492/– | 0/0 | 6.566e-05 | 0.2614 | 0/– | 0 |
| outer | release | result | 4,320 | 0 | 100.000 | 0.99492/– | 0/0 | 6.566e-05 | 0.2614 | 0/– | 0 |
| outer | allcheck | result | 4,320 | 0 | 100.000 | 0.99492/– | 0/0 | 6.566e-05 | 0.2614 | 0/– | 0 |
| outer | images | result | 4,320 | 0 | 100.000 | 0.99492/– | 0/0 | 6.566e-05 | 0.2614 | 0/– | 0 |
| outer | stride | result | 4,320 | 0 | 100.000 | 0.99492/– | 0/0 | 6.566e-05 | 0.2614 | 0/– | 0 |
| outer | transfer | result | 4,320 | 0 | 100.000 | 0.99492/– | 0/0 | 6.566e-05 | 0.2614 | 0/– | 0 |

## Repeat from tools/FULL_WAVE

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scratch/moment_edition
git archive 5868548 -- fullwave | tar -xf - -C scratch/moment_edition
export PYTHONPATH="$PWD/scratch/moment_edition:$PWD"
for c in coarse turn small outer auto; do
  nice -n 19 python -P -m checks.moment_cuts "$c" without || exit
done >results/moment_without.jsonl
for c in coarse turn small outer auto; do
  nice -n 19 python -P -m checks.moment_cuts "$c" release || exit
done >results/moment_release.jsonl
for c in coarse turn small outer auto; do
  nice -n 19 python -P -m checks.image_cuts "$c" allcheck || exit
done >results/moment_allcheck.jsonl
for c in coarse turn small outer auto; do
  nice -n 19 python -P -m checks.image_cuts "$c" images || exit
done >results/moment_images.jsonl
unset PYTHONPATH
mkdir -p scratch/moment_edition
git archive e54d1f9 -- fullwave | tar -xf - -C scratch/moment_edition
export PYTHONPATH="$PWD/scratch/moment_edition:$PWD"
for c in coarse turn small outer auto; do
  nice -n 19 python -P -m checks.moment_cuts "$c" stride || exit
done >results/moment_stride.jsonl
for c in coarse turn small outer auto; do
  nice -n 19 python -P -m checks.moment_cuts "$c" transfer || exit
done >results/moment_transfer.jsonl
unset PYTHONPATH
python -m checks.image_report --collect --version 5868548 --production e54d1f9
```
