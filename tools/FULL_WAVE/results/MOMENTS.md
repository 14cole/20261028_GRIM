# Independent volume illuminations on an angular cut

The explicitly coarse tilted case in [the frequency tests](VOLUME_CUTS.md) missed the 3 dB target. Repeat with the ordinary automatic grids, retaining both direct fields before any extrapolation. Also test the two sphere materials over several ranges of electrical size. All azimuths span a full turn. Compare each output to the continuous series or static dipoles used in the frequency tests.

| test | material | k₀a start | end | frequencies | azimuths | elevation |
|---|---|---:|---:|---:|---:|---:|
| coarse | tilted | 2e-08 | 4e-08 | 24 | 360 | 19° |
| auto | tilted | 2e-08 | 4e-08 | 24 | 360 | 19° |
| turn | mapped | 0.2 | 0.025 | 6 | 720 | 27° |
| small | sphere | 0.026 | 0.145 | 6 | 1,440 | 14° |
| outer | sphere | 1.1 | 1.61 | 6 | 360 | 14° |

## Direction selection

The ordinary solver already predicts a current from earlier frequencies, uses eligible angular symmetry and checks the Fourier fit. Keep these for plain, seed and basis. For the latter two, form a small matrix whose columns represent the Taylor coefficients of the plane waves for the actual sampled directions, after symmetry. Include both polarizations and the magnetic field when required. At degree n use all symmetric tensor powers of the direction through n. Stop at the first degree for which B^(n+1)/(n+1)! is below 0.005 times the relative solver tolerance. B is the wavenumber times half the diagonal of the active point box. The remainder bound follows from the unit modulus of the exponential on a real phase interval.

Use pivoted QR to select whole pairs of sources, then restore the phase of the box center and the cell average of each source. Omit batches above degree 9, with less than a quarter savings in direction count, or with interpolation weight sum above 16. The pilot uses the same stopping rule on the actual operator for every reconstructed column. Seed solves pivots at ordinary tolerance. It gives the remaining columns to GMRES with the predicted initial iterate and retains the independent residual test. Basis repeats this with the pivot tolerance divided by twice the maximum weight gain or two, whichever is larger.

Once repeats seed but saves the convolution of the initial guess for the residual check only if the iteration returned the same vector and applied the convolution exactly once. A change to any entry forces a fresh product. This also tests frequency predictions on the pivot directions. Count these saved products separately.

## Realized work

Linux x64, AMD EPYC 9V74 80-Core Processor, shared four-core quota, NumPy 2.3.5, SciPy 1.17.0. One low-priority worker and single-threaded BLAS. Fresh process per row. Time the full solve including both grids when used. Peak process RSS in MiB. Directions count both grids and validation rays, before multiplying by two polarizations. Report degrees and ranks of accepted batches, proposed columns and how many of these took at least one further iteration. Product count includes residual checks. Ratio compares to plain. Report worst relative residual, and frequency count with alerts.

| test | method | grid | directions | degrees | ranks | proposals/further | saved | products | ratio | residual | alerts | wall s | CPU s | MiB |
|---|---|---|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| coarse | plain | 10 | 984 | – | – | 0/0 | 0 | 4,924 | 1.000 | 7.65e-09 | 24 | 93.153 | 34.225 | 93.1 |
| coarse | seed | 10 | 984 | 1 | 5 | 1,728/0 | 0 | 4,058 | 0.824 | 1.01e-08 | 24 | 84.187 | 27.394 | 93.7 |
| coarse | basis | 10 | 984 | 1 | 5 | 1,728/0 | 0 | 4,068 | 0.826 | 3.22e-09 | 24 | 119.403 | 29.312 | 93.6 |
| coarse | once | 10 | 984 | 1 | 5 | 1,728/0 | 1,958 | 2,100 | 0.426 | 1.01e-08 | 24 | 27.552 | 16.366 | 93.8 |
| auto | plain | 16+26 | 1,968 | – | – | 0/0 | 0 | 9,940 | 1.000 | 2e-08 | 24 | 2334.714 | 652.999 | 256.0 |
| auto | seed | 16+26 | 1,968 | 1 | 5 | 3,456/173 | 0 | 8,468 | 0.852 | 2e-08 | 24 | 2139.467 | 557.763 | 265.2 |
| auto | basis | 16+26 | 1,968 | 1 | 5 | 3,456/0 | 0 | 8,165 | 0.821 | 3.24e-09 | 24 | 1936.056 | 496.817 | 263.4 |
| auto | once | 16+26 | 1,968 | 1 | 5 | 3,456/173 | 3,742 | 4,726 | 0.475 | 2e-08 | 24 | 1375.052 | 341.657 | 262.9 |
| turn | plain | 8 | 661 | – | – | 0/0 | 0 | 16,646 | 1.000 | 1.62e-08 | 6 | 263.591 | 78.601 | 91.8 |
| turn | seed | 8 | 661 | 5,6,7,8 | 13,15,16,17,19 | 940/0 | 0 | 6,602 | 0.397 | 1.62e-08 | 6 | 85.307 | 28.652 | 92.8 |
| turn | basis | 8 | 661 | 5,6,7,8 | 13,15,16,17,19 | 940/0 | 0 | 7,128 | 0.428 | 1.45e-09 | 6 | 103.892 | 29.029 | 92.8 |
| turn | once | 8 | 661 | 5,6,7,8 | 13,15,16,17,19 | 940/0 | 940 | 5,662 | 0.340 | 1.62e-08 | 6 | 14.854 | 14.466 | 92.9 |
| small | plain | 8 | 130 | – | – | 0/0 | 0 | 2,784 | 1.000 | 1.93e-08 | 6 | 56.054 | 8.598 | 75.5 |
| small | seed | 8 | 130 | 5,6 | 13,15 | 48/0 | 0 | 2,288 | 0.822 | 1.93e-08 | 6 | 7.019 | 5.454 | 75.9 |
| small | basis | 8 | 130 | 5,6 | 13,15 | 48/0 | 0 | 2,400 | 0.862 | 1.93e-08 | 6 | 13.691 | 4.695 | 75.6 |
| small | once | 8 | 130 | 5,6 | 13,15 | 48/0 | 48 | 2,240 | 0.805 | 1.93e-08 | 6 | 26.770 | 5.223 | 75.8 |
| outer | plain | 8 | 441 | – | – | 0/0 | 0 | 13,456 | 1.000 | 1.76e-08 | 6 | 131.307 | 31.113 | 81.4 |
| outer | seed | 8 | 441 | – | – | 0/0 | 0 | 13,456 | 1.000 | 1.76e-08 | 6 | 80.402 | 36.946 | 81.7 |
| outer | basis | 8 | 441 | – | – | 0/0 | 0 | 13,456 | 1.000 | 1.76e-08 | 6 | 148.872 | 32.554 | 81.6 |
| outer | once | 8 | 441 | – | – | 0/0 | 0 | 13,456 | 1.000 | 1.76e-08 | 6 | 209.357 | 41.152 | 81.5 |

## Per-sample checks

For each frequency take one peak across VV, HH, VH and HV. Give absolute dB maxima through −40 dB and then on weaker finite samples. Treat control values below 1e−12 of peak as zeros and show the maximum field there in meters. ΔF measures complex error relative to peak across all samples. Compare each grid against its plain counterpart using the analytic masks. See the [stored fields](moments.npz) and [changes over 0.05 dB or errors over 1 dB](moment_misses.csv).

| test | method | grid | main | weak | main % in 1 dB | worst dB | >3 | leak m | ΔF | vs plain dB | ΔF vs plain |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| coarse | plain | result | 34,416 | 144 | 97.768 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 0/0 | 0 |
| coarse | seed | result | 34,416 | 144 | 97.768 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 1.3256e-06/6.677e-07 | 1.118e-09 |
| coarse | basis | result | 34,416 | 144 | 97.768 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 2.8643e-06/1.4905e-06 | 1.872e-09 |
| coarse | once | result | 34,416 | 144 | 97.768 | 6.6872/9.1623 | 192/144 | 0 | 0.008842 | 1.3256e-06/6.677e-07 | 1.118e-09 |
| auto | plain | base | 34,416 | 144 | 98.884 | 3.1217/5.6845 | 48/96 | 0 | 0.006635 | 0/0 | 0 |
| auto | plain | fine | 34,416 | 144 | 99.582 | 1.7048/3.3548 | 0/48 | 0 | 0.007404 | 0/0 | 0 |
| auto | plain | result | 34,416 | 144 | 100.000 | 0.28516/0.50998 | 0/0 | 0 | 0.008849 | 0/0 | 0 |
| auto | seed | base | 34,416 | 144 | 98.884 | 3.1217/5.6845 | 48/96 | 0 | 0.006635 | 6.8471e-07/6.9277e-07 | 1.759e-09 |
| auto | seed | fine | 34,416 | 144 | 99.582 | 1.7048/3.3548 | 0/48 | 0 | 0.007404 | 2.3949e-06/2.7482e-06 | 4.417e-09 |
| auto | seed | result | 34,416 | 144 | 100.000 | 0.28516/0.50998 | 0/0 | 0 | 0.008849 | 4.2296e-06/4.8713e-06 | 1.302e-08 |
| auto | basis | base | 34,416 | 144 | 98.884 | 3.1217/5.6845 | 48/96 | 0 | 0.006635 | 4.051e-06/4.0277e-06 | 5.111e-09 |
| auto | basis | fine | 34,416 | 144 | 99.582 | 1.7048/3.3548 | 0/48 | 0 | 0.007404 | 2.9305e-06/3.3392e-06 | 5.591e-09 |
| auto | basis | result | 34,416 | 144 | 100.000 | 0.28516/0.50998 | 0/0 | 0 | 0.008849 | 3.891e-06/3.7302e-06 | 1.287e-08 |
| auto | once | base | 34,416 | 144 | 98.884 | 3.1217/5.6845 | 48/96 | 0 | 0.006635 | 6.8471e-07/6.9277e-07 | 1.759e-09 |
| auto | once | fine | 34,416 | 144 | 99.582 | 1.7048/3.3548 | 0/48 | 0 | 0.007404 | 2.3949e-06/2.7482e-06 | 4.417e-09 |
| auto | once | result | 34,416 | 144 | 100.000 | 0.28516/0.50998 | 0/0 | 0 | 0.008849 | 4.2296e-06/4.8713e-06 | 1.302e-08 |
| turn | plain | result | 8,640 | 0 | 100.000 | 0.11184/– | 0/0 | 4.775e-06 | 0.01279 | 0/– | 0 |
| turn | seed | result | 8,640 | 0 | 100.000 | 0.11184/– | 0/0 | 4.775e-06 | 0.01279 | 1.1599e-09/– | 1.888e-10 |
| turn | basis | result | 8,640 | 0 | 100.000 | 0.11184/– | 0/0 | 4.775e-06 | 0.01279 | 2.5865e-08/– | 4.947e-09 |
| turn | once | result | 8,640 | 0 | 100.000 | 0.11184/– | 0/0 | 4.775e-06 | 0.01279 | 1.1599e-09/– | 1.888e-10 |
| small | plain | result | 17,280 | 0 | 100.000 | 0.057069/– | 0/0 | 3.969e-09 | 0.006552 | 0/– | 0 |
| small | seed | result | 17,280 | 0 | 100.000 | 0.057069/– | 0/0 | 3.969e-09 | 0.006552 | 3.7311e-10/– | 4.699e-11 |
| small | basis | result | 17,280 | 0 | 100.000 | 0.057069/– | 0/0 | 3.969e-09 | 0.006552 | 1.0781e-08/– | 1.398e-09 |
| small | once | result | 17,280 | 0 | 100.000 | 0.057069/– | 0/0 | 3.969e-09 | 0.006552 | 3.7311e-10/– | 4.699e-11 |
| outer | plain | result | 4,320 | 0 | 99.375 | 1.0026/– | 0/0 | 7.123e-05 | 0.2623 | 0/– | 0 |
| outer | seed | result | 4,320 | 0 | 99.375 | 1.0026/– | 0/0 | 7.123e-05 | 0.2623 | 0/– | 0 |
| outer | basis | result | 4,320 | 0 | 99.375 | 1.0026/– | 0/0 | 7.123e-05 | 0.2623 | 0/– | 0 |
| outer | once | result | 4,320 | 0 | 99.375 | 1.0026/– | 0/0 | 7.123e-05 | 0.2623 | 0/– | 0 |

## Repeat from the tool directory

```bash
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p scratch/moment_control
git archive bbf9f6a -- fullwave | tar -xf - -C scratch/moment_control
export PYTHONPATH="$PWD/scratch/moment_control:$PWD"
for c in coarse auto turn small outer; do
  nice -n 19 python -P -m checks.moment_cuts "$c" plain || exit
done >results/moment_plain.jsonl
for c in coarse auto turn small outer; do
  nice -n 19 python -P -m checks.moment_cuts "$c" seed || exit
done >results/moment_seed.jsonl
for c in coarse auto turn small outer; do
  nice -n 19 python -P -m checks.moment_cuts "$c" basis || exit
done >results/moment_basis.jsonl
for c in coarse auto turn small outer; do
  nice -n 19 python -P -m checks.moment_cuts "$c" once || exit
done >results/moment_once.jsonl
unset PYTHONPATH
python -m checks.moment_report --collect
```
