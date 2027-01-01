# Bounded batches of volume incident waves

The planned number of angular samples excludes extra direct checks near polarization nulls. That second set can exceed the original basis reservation. Also consider direct cuts or grids with more than 256 directions. Keep the same maximum batch size. Compare ways of fitting the extra directions into it.

* Separate is the [first released basis](MOMENTS.md). Skip the predictor on oversized batches.
* Partition uses as few nearly equal consecutive groups as the preflight bound allows. Find new pivots separately in every group.
* Retain keeps the first successful set of pivots on this grid at this frequency. Try its representation for the next group. Reject an extrapolation with absolute coefficient sum above 16 or unscaled tensor-column residual above 1e−10. On rejection solve the new columns without that direction start.
* Spread uses the same reuse test, with stride equal to the group count. A complete azimuthal cut is then represented from the first group. Undo the permutation before returning the fields.

Each of these four tests applies the original FFT operator to every predicted current. Turn repeats the transformed sphere from [the incident tests](MOMENTS.md) on six frequencies and 720 monostatic azimuths. Direct uses the tilted ellipsoid on two frequencies and a 360-point cut. Space uses the same material and 65 azimuths by five elevations. Both purposely force eight cells along the longest side and disable angular interpolation. Retain their discretization misses.

Ship is the public solver at `e54d1f9`. It also uses stride, checks the stored FFT responses on the same grid and tries to find new pivots when an old set fails. See [the method](../METHOD.md#combining-the-verified-operator-responses) for the additional residual checks.

Linux x64, AMD EPYC 9V74 80-Core Processor. One low-priority worker and BLAS thread per case on a shared four-core quota with other jobs. A fresh process for each case. Count the batches with new and with reused pivots, the proposed starts and starts needing further iteration, all FFT products and their CPU time, the worst relative solver residual, frequencies with alerts, total solve wall and CPU time and peak RSS.

| test | method | new/reused | proposals/further | products | product CPU s | residual | alerts | wall s | CPU s | MiB |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| turn | separate | 6/0 | 380/0 | 15,266 | 33.666 | 1.62e-08 | 6 | 242.233 | 51.645 | 91.8 |
| turn | partition | 18/0 | 992/0 | 7,310 | 17.653 | 1.62e-08 | 6 | 103.177 | 27.662 | 92.8 |
| turn | retain | 6/12 | 1,288/0 | 3,462 | 10.570 | 1.62e-08 | 6 | 80.763 | 17.585 | 92.5 |
| turn | spread | 6/12 | 1,288/0 | 3,462 | 7.912 | 1.62e-08 | 6 | 59.781 | 13.642 | 92.5 |
| turn | ship | 6/12 | 1,288/0 | 2,272 | 5.870 | 1.64e-08 | 6 | 49.734 | 11.878 | 94.0 |
| direct | separate | 0/0 | 0/0 | 17,304 | 30.782 | 8.99e-08 | 2 | 244.107 | 45.873 | 73.0 |
| direct | partition | 4/0 | 1,400/0 | 1,880 | 2.869 | 9.02e-08 | 2 | 19.065 | 5.119 | 73.3 |
| direct | retain | 2/0 | 700/0 | 9,580 | 21.474 | 9.02e-08 | 2 | 143.148 | 32.255 | 72.2 |
| direct | spread | 2/2 | 1,420/0 | 1,660 | 1.621 | 1.01e-07 | 2 | 8.317 | 2.765 | 72.5 |
| direct | ship | 2/2 | 1,420/0 | 332 | 0.263 | 1.01e-07 | 2 | 1.235 | 0.992 | 73.1 |
| space | separate | 0/0 | 0/0 | 15,646 | 27.546 | 1.97e-07 | 2 | 206.809 | 40.879 | 72.6 |
| space | partition | 4/0 | 1,204/0 | 2,360 | 5.167 | 1.28e-07 | 2 | 37.349 | 8.734 | 72.9 |
| space | retain | 2/0 | 604/0 | 8,974 | 18.121 | 1.97e-07 | 2 | 76.173 | 27.664 | 72.8 |
| space | spread | 2/2 | 1,252/0 | 1,828 | 3.670 | 1.78e-07 | 2 | 33.479 | 6.528 | 73.0 |
| space | ship | 2/2 | 1,252/0 | 660 | 1.258 | 1.79e-07 | 2 | 14.473 | 3.311 | 73.5 |

Use the exact transformed-sphere series or static ellipsoid dipoles. Score using the joint peak at each frequency. Separate the top 40 dB from weaker samples. At analytic zeros within 1e−12 of peak report absolute leakage in meters. ΔF uses the largest complex error over peak. Changes compare to separate. See [the arrays](rays.npz) and [samples above 1 dB or 0.05 dB change](ray_misses.csv).

| test | method | main | weak | % within 1 dB | worst dB | weak dB | >3 | leak m | ΔF | change dB | ΔF change |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| turn | separate | 8,640 | 0 | 100.000 | 0.11164 | – | 0/0 | 4.73e-06 | 0.01277 | 0 | 0 |
| turn | partition | 8,640 | 0 | 100.000 | 0.11164 | – | 0/0 | 4.73e-06 | 0.01277 | 3.306e-12 | 3.8e-13 |
| turn | retain | 8,640 | 0 | 100.000 | 0.11164 | – | 0/0 | 4.73e-06 | 0.01277 | 2.883e-08 | 5.2e-09 |
| turn | spread | 8,640 | 0 | 100.000 | 0.11164 | – | 0/0 | 4.73e-06 | 0.01277 | 2.883e-08 | 5.2e-09 |
| turn | ship | 8,640 | 0 | 100.000 | 0.11164 | – | 0/0 | 4.73e-06 | 0.01277 | 2.883e-08 | 5.2e-09 |
| direct | separate | 2,868 | 12 | 96.932 | 10.163 | 10.9662 | 20/12 | 0 | 0.01526 | 0 | 0 |
| direct | partition | 2,868 | 12 | 96.932 | 10.163 | 10.9662 | 20/12 | 0 | 0.01526 | 3.918e-06 | 7.14e-09 |
| direct | retain | 2,868 | 12 | 96.932 | 10.163 | 10.9662 | 20/12 | 0 | 0.01526 | 3.918e-06 | 7.14e-09 |
| direct | spread | 2,868 | 12 | 96.932 | 10.163 | 10.9662 | 20/12 | 0 | 0.01526 | 3.545e-06 | 1.8e-08 |
| direct | ship | 2,868 | 12 | 96.932 | 10.163 | 10.9662 | 20/12 | 0 | 0.01526 | 3.545e-06 | 1.8e-08 |
| space | separate | 2,588 | 12 | 97.295 | 5.3081 | 5.75876 | 12/10 | 0 | 0.01582 | 0 | 0 |
| space | partition | 2,588 | 12 | 97.295 | 5.3081 | 5.75876 | 12/10 | 0 | 0.01582 | 1.094e-05 | 2.46e-08 |
| space | retain | 2,588 | 12 | 97.295 | 5.3081 | 5.75876 | 12/10 | 0 | 0.01582 | 1.094e-05 | 2.46e-08 |
| space | spread | 2,588 | 12 | 97.295 | 5.3081 | 5.75876 | 12/10 | 0 | 0.01582 | 2.051e-05 | 3.24e-08 |
| space | ship | 2,588 | 12 | 97.295 | 5.3081 | 5.75876 | 12/10 | 0 | 0.01582 | 2.051e-05 | 3.24e-08 |

## Repeat from tools/FULL_WAVE

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scratch/moment_edition
git archive 5868548 -- fullwave | tar -xf - -C scratch/moment_edition
export PYTHONPATH="$PWD/scratch/moment_edition:$PWD"
for c in turn direct space; do
  nice -n 19 python -P -m checks.ray_trial "$c" separate || exit
done >results/ray_separate.jsonl
for c in turn direct space; do
  nice -n 19 python -P -m checks.ray_trial "$c" partition || exit
done >results/ray_partition.jsonl
for c in turn direct space; do
  nice -n 19 python -P -m checks.ray_trial "$c" retain || exit
done >results/ray_retain.jsonl
for c in turn direct space; do
  nice -n 19 python -P -m checks.ray_trial "$c" spread || exit
done >results/ray_spread.jsonl
git archive e54d1f9 -- fullwave | tar -xf - -C scratch/moment_edition
for c in turn direct space; do
  nice -n 19 python -P -m checks.ray_trial "$c" ship || exit
done >results/ray_ship.jsonl
unset PYTHONPATH
python -m checks.ray_report --collect --ship e54d1f9
```
