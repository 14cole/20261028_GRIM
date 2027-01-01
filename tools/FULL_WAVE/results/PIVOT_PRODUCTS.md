# Inspect the last polarization product

Continue the [volume response experiment](IMAGES.md). The geometries, analytic references and angles are unchanged. Scalar strings in the field archive refer to bit-identical arrays in the same file. Test these choices.

* Transfer is the public direction predictor at e54d1f9. The final operator application in the iteration and the independent residual evaluation can both require the same FFT.
* Tighten divides the relative tolerance of each pivot by twice the larger of one and the maximum column sum of absolute mixing coefficients. Apply this to frequency-predicted pivots as well.
* Terminal retains one copy of the full input and output of the most recent physical convolution within a GMRES call. Check for exact component equality with the final current. Reuse the response only on a match and discard both copies. Recompute the full residual with the actual contrast and right side.
* Joint combines tighter pivot solves and terminal reuse. Require each of the terminal trials to agree with its uncached counterpart within 1e−11 of peak, including both automatic grids.
* Adaptive reuses the terminal response and tightens future pivot solves only after needing at least one further GMRES call per independent direction in a batch on this frequency sweep. The grid shape, cell width and number of components have to agree.
* Ending uses the public version e7acce3. It stores the complete operator response including the material blocks. Require this version to match Adaptive within 1e−11 of peak on each grid. The workspace estimate covers the entire grid including empty cells and all six components. The pilot reported active storage only.

Linux x64, AMD EPYC 9V74 80-Core Processor, one low-priority CPU worker with single-threaded BLAS per row. Shared four-core quota, concurrent solver runs. Fresh process for each row. Proposals are installed direction predictions, eligible responses and predictions needing another iteration. Iteration counts are tightened and total GMRES calls where instrumented. Hits count repeated terminal products over checks. Extra is the largest pair of stored cell vectors in MiB. Products and product CPU seconds measure actual FFT convolutions. Residual gives the worst relative residual. Alerts count frequencies with a warning. Wall and CPU times cover each solve and peak memory is process RSS.

| case | run | proposals | iterations | hits | extra | products | product CPU s | residual | alerts | wall s | CPU s | MiB |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| coarse | transfer | 1728/1728/0 | – | – | 0.000 | 516 | 1.726 | 1.01e-08 | 24 | 24.003 | 5.169 | 93.1 |
| coarse | tighten | 1728/1728/0 | 11/11 | – | 0.000 | 527 | 1.364 | 3.34e-09 | 24 | 9.330 | 3.939 | 94.4 |
| coarse | terminal | 1728/1728/0 | 0/10 | 10/10 | 0.092 | 506 | 1.256 | 1.01e-08 | 24 | 11.503 | 3.920 | 92.8 |
| coarse | joint | 1728/1728/0 | 11/11 | 11/11 | 0.092 | 516 | 1.396 | 3.34e-09 | 24 | 19.230 | 4.595 | 94.4 |
| coarse | adaptive | 1728/1728/0 | 0/10 | 10/10 | 0.092 | 506 | 2.221 | 1.01e-08 | 24 | 22.459 | 7.255 | 92.5 |
| coarse | ending | 1728/1728/0 | 0/10 | 10/10 | 0.146 | 506 | 1.642 | 1.01e-08 | 24 | 5.793 | 4.726 | 93.1 |
| auto | transfer | 3456/3184/173 | – | – | 0.000 | 1,783 | 120.266 | 2e-08 | 24 | 487.857 | 153.267 | 273.9 |
| auto | tighten | 3456/3456/0 | 26/26 | – | 0.000 | 1,087 | 60.011 | 3.37e-09 | 24 | 340.884 | 90.631 | 268.6 |
| auto | terminal | 3456/3184/173 | 0/194 | 194/194 | 1.240 | 1,589 | 101.569 | 2e-08 | 24 | 463.709 | 132.454 | 272.6 |
| auto | joint | 3456/3456/0 | 26/26 | 26/26 | 1.240 | 1,061 | 54.892 | 3.37e-09 | 24 | 279.441 | 83.016 | 271.8 |
| auto | adaptive | 3456/3445/7 | 115/142 | 142/142 | 1.240 | 1,279 | 65.879 | 1.99e-08 | 24 | 316.790 | 94.491 | 272.4 |
| auto | ending | 3456/3445/7 | 115/142 | 142/142 | 2.352 | 1,279 | 58.600 | 1.99e-08 | 24 | 103.577 | 83.761 | 276.5 |
| turn | transfer | 1288/1288/0 | – | – | 0.000 | 2,272 | 5.010 | 1.64e-08 | 6 | 59.536 | 9.696 | 93.6 |
| turn | tighten | 1288/1288/0 | 200/200 | – | 0.000 | 2,616 | 5.400 | 1.79e-09 | 6 | 44.193 | 10.826 | 93.8 |
| turn | terminal | 1288/1288/0 | 0/200 | 200/200 | 0.075 | 2,072 | 5.168 | 1.64e-08 | 6 | 55.502 | 11.328 | 93.9 |
| turn | joint | 1288/1288/0 | 200/200 | 200/200 | 0.075 | 2,416 | 5.831 | 1.79e-09 | 6 | 37.877 | 11.543 | 93.8 |
| turn | adaptive | 1288/1288/0 | 0/200 | 200/200 | 0.075 | 2,072 | 5.583 | 1.64e-08 | 6 | 29.933 | 10.818 | 93.8 |
| turn | ending | 1288/1288/0 | 0/200 | 200/200 | 0.094 | 2,072 | 3.298 | 1.64e-08 | 6 | 8.452 | 6.348 | 94.0 |
| small | transfer | 48/48/0 | – | – | 0.000 | 2,198 | 1.404 | 1.93e-08 | 6 | 3.863 | 2.687 | 75.7 |
| small | tighten | 48/48/0 | 86/212 | – | 0.000 | 2,310 | 3.385 | 1.93e-08 | 6 | 37.912 | 7.047 | 75.5 |
| small | terminal | 48/48/0 | 0/212 | 212/212 | 0.037 | 1,986 | 2.154 | 1.93e-08 | 6 | 13.053 | 4.600 | 75.6 |
| small | joint | 48/48/0 | 86/212 | 212/212 | 0.037 | 2,098 | 3.854 | 1.93e-08 | 6 | 48.703 | 8.038 | 75.8 |
| small | adaptive | 48/48/0 | 0/212 | 212/212 | 0.037 | 1,986 | 2.075 | 1.93e-08 | 6 | 22.717 | 4.364 | 75.8 |
| small | ending | 48/48/0 | 0/212 | 212/212 | 0.094 | 1,986 | 2.245 | 1.93e-08 | 6 | 6.040 | 4.633 | 76.0 |
| outer | transfer | 0/0/0 | – | – | 0.000 | 4,506 | 6.795 | 1.75e-08 | 6 | 49.617 | 12.836 | 75.7 |
| outer | tighten | 0/0/0 | 0/298 | – | 0.000 | 4,506 | 3.865 | 1.75e-08 | 6 | 23.167 | 6.954 | 75.7 |
| outer | terminal | 0/0/0 | 0/298 | 298/298 | 0.037 | 4,208 | 4.837 | 1.75e-08 | 6 | 50.231 | 9.035 | 75.4 |
| outer | joint | 0/0/0 | 0/298 | 298/298 | 0.037 | 4,208 | 3.184 | 1.75e-08 | 6 | 17.453 | 5.798 | 75.8 |
| outer | adaptive | 0/0/0 | 0/298 | 298/298 | 0.037 | 4,208 | 3.448 | 1.75e-08 | 6 | 24.112 | 6.289 | 75.4 |
| outer | ending | 0/0/0 | 0/298 | 298/298 | 0.094 | 4,208 | 3.560 | 1.75e-08 | 6 | 8.299 | 6.396 | 75.7 |

## Every channel

Separate samples through −40 dB relative to the joint peak from weaker samples. Below 1e−12 of peak give absolute leakage. ΔF is largest complex error over peak. Changes use transfer at each resolution. Keep [all fields](pivot_fields.npz) and [every error above 1 dB or change above 0.05 dB](pivot_misses.csv).

| case | run | grid | main | weak | main % in 1 dB | worst dB | >3 | leak m | ΔF | change dB | ΔF change |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| coarse | transfer | result | 34,416 | 144 | 97.768 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 0/0 | 0 |
| coarse | tighten | result | 34,416 | 144 | 97.768 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 2.575e-06/1.3736e-06 | 2.082e-09 |
| coarse | terminal | result | 34,416 | 144 | 97.768 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 0/0 | 0 |
| coarse | joint | result | 34,416 | 144 | 97.768 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 2.575e-06/1.3736e-06 | 2.082e-09 |
| coarse | adaptive | result | 34,416 | 144 | 97.768 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 0/0 | 0 |
| coarse | ending | result | 34,416 | 144 | 97.768 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 0/0 | 0 |
| auto | transfer | base | 34,416 | 144 | 98.884 | 3.1217/5.6845 | 48/96 | 0 | 0.006635 | 0/0 | 0 |
| auto | transfer | fine | 34,416 | 144 | 99.582 | 1.7048/3.3548 | 0/48 | 0 | 0.007404 | 0/0 | 0 |
| auto | transfer | result | 34,416 | 144 | 100.000 | 0.28516/0.50998 | 0/0 | 0 | 0.008849 | 0/0 | 0 |
| auto | tighten | base | 34,416 | 144 | 98.884 | 3.1217/5.6845 | 48/96 | 0 | 0.006635 | 3.672e-06/3.5897e-06 | 5.159e-09 |
| auto | tighten | fine | 34,416 | 144 | 99.582 | 1.7048/3.3548 | 0/48 | 0 | 0.007404 | 1.1057e-06/2.3257e-06 | 5.362e-09 |
| auto | tighten | result | 34,416 | 144 | 100.000 | 0.28516/0.50998 | 0/0 | 0 | 0.008849 | 1.9731e-06/2.5422e-06 | 7.278e-09 |
| auto | terminal | base | 34,416 | 144 | 98.884 | 3.1217/5.6845 | 48/96 | 0 | 0.006635 | 0/0 | 0 |
| auto | terminal | fine | 34,416 | 144 | 99.582 | 1.7048/3.3548 | 0/48 | 0 | 0.007404 | 0/0 | 0 |
| auto | terminal | result | 34,416 | 144 | 100.000 | 0.28516/0.50998 | 0/0 | 0 | 0.008849 | 0/0 | 0 |
| auto | joint | base | 34,416 | 144 | 98.884 | 3.1217/5.6845 | 48/96 | 0 | 0.006635 | 3.672e-06/3.5897e-06 | 5.159e-09 |
| auto | joint | fine | 34,416 | 144 | 99.582 | 1.7048/3.3548 | 0/48 | 0 | 0.007404 | 1.1057e-06/2.3257e-06 | 5.362e-09 |
| auto | joint | result | 34,416 | 144 | 100.000 | 0.28516/0.50998 | 0/0 | 0 | 0.008849 | 1.9731e-06/2.5422e-06 | 7.278e-09 |
| auto | adaptive | base | 34,416 | 144 | 98.884 | 3.1217/5.6845 | 48/96 | 0 | 0.006635 | 3.8573e-15/1.9287e-15 | 3.644e-17 |
| auto | adaptive | fine | 34,416 | 144 | 99.582 | 1.7048/3.3548 | 0/48 | 0 | 0.007404 | 1.3436e-06/2.4294e-06 | 5.679e-09 |
| auto | adaptive | result | 34,416 | 144 | 100.000 | 0.28516/0.50998 | 0/0 | 0 | 0.008849 | 2.7915e-06/5.1391e-06 | 1.483e-08 |
| auto | ending | base | 34,416 | 144 | 98.884 | 3.1217/5.6845 | 48/96 | 0 | 0.006635 | 3.8573e-15/1.9287e-15 | 3.644e-17 |
| auto | ending | fine | 34,416 | 144 | 99.582 | 1.7048/3.3548 | 0/48 | 0 | 0.007404 | 1.3436e-06/2.4294e-06 | 5.679e-09 |
| auto | ending | result | 34,416 | 144 | 100.000 | 0.28516/0.50998 | 0/0 | 0 | 0.008849 | 2.7915e-06/5.1391e-06 | 1.483e-08 |
| turn | transfer | result | 8,640 | 0 | 100.000 | 0.11164/– | 0/0 | 4.734e-06 | 0.01277 | 0/– | 0 |
| turn | tighten | result | 8,640 | 0 | 100.000 | 0.11164/– | 0/0 | 4.734e-06 | 0.01277 | 2.5876e-08/– | 4.97e-09 |
| turn | terminal | result | 8,640 | 0 | 100.000 | 0.11164/– | 0/0 | 4.734e-06 | 0.01277 | 0/– | 0 |
| turn | joint | result | 8,640 | 0 | 100.000 | 0.11164/– | 0/0 | 4.734e-06 | 0.01277 | 2.5876e-08/– | 4.97e-09 |
| turn | adaptive | result | 8,640 | 0 | 100.000 | 0.11164/– | 0/0 | 4.734e-06 | 0.01277 | 0/– | 0 |
| turn | ending | result | 8,640 | 0 | 100.000 | 0.11164/– | 0/0 | 4.734e-06 | 0.01277 | 0/– | 0 |
| small | transfer | result | 17,280 | 0 | 100.000 | 0.057069/– | 0/0 | 3.969e-09 | 0.006552 | 0/– | 0 |
| small | tighten | result | 17,280 | 0 | 100.000 | 0.057069/– | 0/0 | 3.969e-09 | 0.006552 | 1.0781e-08/– | 1.398e-09 |
| small | terminal | result | 17,280 | 0 | 100.000 | 0.057069/– | 0/0 | 3.969e-09 | 0.006552 | 0/– | 0 |
| small | joint | result | 17,280 | 0 | 100.000 | 0.057069/– | 0/0 | 3.969e-09 | 0.006552 | 1.0781e-08/– | 1.398e-09 |
| small | adaptive | result | 17,280 | 0 | 100.000 | 0.057069/– | 0/0 | 3.969e-09 | 0.006552 | 0/– | 0 |
| small | ending | result | 17,280 | 0 | 100.000 | 0.057069/– | 0/0 | 3.969e-09 | 0.006552 | 0/– | 0 |
| outer | transfer | result | 4,320 | 0 | 100.000 | 0.99492/– | 0/0 | 6.566e-05 | 0.2614 | 0/– | 0 |
| outer | tighten | result | 4,320 | 0 | 100.000 | 0.99492/– | 0/0 | 6.566e-05 | 0.2614 | 0/– | 0 |
| outer | terminal | result | 4,320 | 0 | 100.000 | 0.99492/– | 0/0 | 6.566e-05 | 0.2614 | 0/– | 0 |
| outer | joint | result | 4,320 | 0 | 100.000 | 0.99492/– | 0/0 | 6.566e-05 | 0.2614 | 0/– | 0 |
| outer | adaptive | result | 4,320 | 0 | 100.000 | 0.99492/– | 0/0 | 6.566e-05 | 0.2614 | 0/– | 0 |
| outer | ending | result | 4,320 | 0 | 100.000 | 0.99492/– | 0/0 | 6.566e-05 | 0.2614 | 0/– | 0 |

## Repeat from the tool directory

Run the [transfer command](IMAGES.md#repeat-from-toolsfull_wave) for its five outputs first.

~~~bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scratch/pivot_version
git archive e54d1f9 -- fullwave | tar -xf - -C scratch/pivot_version
export PYTHONPATH="$PWD/scratch/pivot_version:$PWD"
for c in coarse turn small outer auto; do
  nice -n 19 python -P -m checks.pivot_products "$c" tighten || exit
done >results/moment_tighten.jsonl
for c in coarse turn small outer auto; do
  nice -n 19 python -P -m checks.pivot_products "$c" terminal || exit
done >results/moment_terminal.jsonl
for c in coarse turn small outer auto; do
  nice -n 19 python -P -m checks.pivot_products "$c" joint || exit
done >results/moment_joint.jsonl
for c in coarse turn small outer auto; do
  nice -n 19 python -P -m checks.pivot_products "$c" adaptive || exit
done >results/moment_adaptive.jsonl
unset PYTHONPATH
mkdir -p scratch/pivot_version
git archive e7acce3 -- fullwave | tar -xf - -C scratch/pivot_version
export PYTHONPATH="$PWD/scratch/pivot_version:$PWD"
for c in coarse turn small outer auto; do
  nice -n 19 python -P -m checks.moment_cuts "$c" ending || exit
done >results/moment_ending.jsonl
unset PYTHONPATH
python -m checks.pivot_report --collect --ship e7acce3
~~~
